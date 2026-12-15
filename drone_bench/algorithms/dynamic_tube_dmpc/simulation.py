"""Synchronous distributed loop of Algorithm 1 with complete diagnostics.

Every agent plans from the APTs broadcast in the previous step, then all first
inputs are applied together on the double-integrator plant. Failed QPs fall back
to the agent's previous plan and are always counted, never hidden.
"""
import itertools
import time
import numpy as np
from .dmpc import AgentPlanner
from .prediction import system
from .scenario import build, assign
from .tube import inside_polygon, halfspaces


def _quantiles(values):
    if not values:
        return dict(mean=None, p95=None, max=None)
    a = np.asarray(values)
    return dict(mean=float(a.mean()), p95=float(np.percentile(a, 95)), max=float(a.max()))


def _braking(x, A, B, h, a_max, steps):
    """[(state, input)] for repeated maximal braking; entry k holds the state after k-1 inputs."""
    out = []
    for _ in range(steps):
        u = -x[2:] / h
        norm = np.linalg.norm(u)
        if norm > a_max:
            u = u * a_max / norm
        out.append((x, u))
        x = A @ x + B @ u
    return out


def _evade(x, A, B, h, a_max, v_max, obstacle_preds, steps, trigger):
    """E8c-2 fallback (not in the paper): if an obstacle surface is within `trigger`, fly
    straight away from it at v_max (input clipped to a_max), else brake. Same format as _braking."""
    out = []
    for k in range(steps):
        p, v = x[:2], x[2:]
        away, closest = None, np.inf
        for centres, radius in obstacle_preds:
            # centres[q] is the prediction at t + (q+1) h; state k is at t + k h
            c = centres[min(k - 1, len(centres) - 1)] if k else centres[0] - (centres[1] - centres[0])
            gap = np.linalg.norm(p - c) - radius
            if gap < closest:
                closest, away = gap, (p - c) / max(np.linalg.norm(p - c), 1e-9)
        target = away * v_max if away is not None and closest < trigger else np.zeros(2)
        u = (target - v) / h
        norm = np.linalg.norm(u)
        if norm > a_max:
            u = u * a_max / norm
        out.append((x, u))
        x = A @ x + B @ u
    return out


def _min_pair(positions):
    best = np.inf
    for i, j in itertools.combinations(range(len(positions)), 2):
        best = min(best, float(np.linalg.norm(positions[i] - positions[j])))
    return best


class GuideSequence:
    """Sub-targets g_i: centreline waypoints every `spacing` m, then the agent's goal.

    Advance when within `switch_radius` of the current sub-target or once the agent's
    projection has passed it (the paper only says 'approaches the vicinity')."""

    def __init__(self, tube, spacing, goal_index):
        arc = tube.arc_lengths()
        marks = np.arange(spacing, arc[goal_index], spacing)
        self.indices = [int(np.argmin(np.abs(arc - s))) for s in marks]
        self.pointer = 0

    def target(self, tube, p, goal_point, switch_radius, offset=0.0):
        """offset=0: shared centreline waypoint; otherwise the waypoint shifted
        laterally by the agent's own slot offset (clipped inside the tube)."""
        projection = tube.project_index(p)
        while self.pointer < len(self.indices):
            index = self.indices[self.pointer]
            limit = max(tube.rtube[index] - 0.1, 0.0)
            point = tube.at(index, float(np.clip(offset, -limit, limit)))
            if np.linalg.norm(p - point) < switch_radius or projection >= index:
                self.pointer += 1
                continue
            return point, ('waypoint', index)
        return goal_point, ('goal', None)


def run(config, record_every=1, progress=None):
    dm = config['dmpc']
    r_prime = dm['r_min_prime']
    tube, obstacles = build(config['scenario'], r_prime)
    starts, goals = assign(tube, config['scenario'])
    planner = AgentPlanner(dm)
    A, B = system(dm['h'])
    h, K, M = dm['h'], dm['K'], len(starts)
    deform = config.get('deformation', {})
    deform_on = deform.get('enabled', False)
    local = config['local_tube']
    limits = config.get('tube_limits', {})          # improvement step A (off unless enabled)
    limits = limits if limits.get('enabled') else {}
    recoveries = curvature_limited = follow_limited = 0
    evasions = soft_used = 0
    # E8c-4 (not in the paper): right-hand detour when an agent sits still away from its goal.
    deadlock = config.get('deadlock') or {}
    detours = 0
    run_cfg = config['run']
    x = [np.concatenate([tube.at(*s), [0.0, 0.0]]) for s in starts]
    u_prev = [np.zeros(2) for _ in range(M)]
    apts = [np.tile(xi[:2], (K, 1)) for xi in x]                       # InitialAPT: hover
    plans = [None] * M
    guides = [GuideSequence(tube, local['guide_spacing'], g[0]) for g in goals]
    reached = [None] * M
    still, detour_until = [0] * M, [-1] * M
    highlight = config.get('report', {}).get('highlight', [0, M - 1])
    frames, plan_records, step_records = [], [], []
    pair_records = []                      # only filled when dmpc.log_pairs (learned-activation data)
    statuses, fallbacks = {}, 0
    solve_times, plan_times = [], []
    d_min_knot = d_min_cont = np.inf
    wall_min = np.inf
    obstacle_agent_min = np.inf
    tube_obstacle_min = np.inf
    planned_outside = 0
    max_speed = max_input = 0.0
    substeps = run_cfg.get('substeps', 10)
    t, step = 0.0, 0
    wall_started = time.perf_counter()
    while t < run_cfg['t_max'] - 1e-9:
        centres = [o.position(t) for o in obstacles]
        deform_info = dict(active_waypoints=0, max_shift=0.0)
        if deform_on and obstacles:
            deform_info = tube.deform(centres, deform['gamma'], deform['zeta'], deform['delta_safe'],
                                      deform['alpha'], deform['window'], deform['sigma'], deform['max_step'],
                                      limits=limits or None, agents=[xi[:2] for xi in x])
            curvature_limited += deform_info.get('curvature_limited', 0) > 0
            follow_limited += deform_info.get('follow_limited', 0) > 0
        polygon = tube.polygon()
        for o, c in zip(obstacles, centres):
            tube_obstacle_min = min(tube_obstacle_min, tube.obstacle_clearance(c, o.radius))
        new_u, new_apts, hulls, infos = [], [], {}, []
        # constant-velocity prediction from the current obstacle state (not the true future path)
        steps_ahead = h * np.arange(1, K + 1)[:, None]
        obstacle_preds = [(c + steps_ahead * o.current_velocity(t), o.radius) for o, c in zip(obstacles, centres)]
        step_pairs = []
        for i in range(M):
            p = x[i][:2]
            goal_point = tube.at(*goals[i])
            offset = goals[i][1] if local.get('subgoal', 'centreline') == 'offset' else 0.0
            target, kind = guides[i].target(tube, p, goal_point, local['switch_radius'], offset)
            if deadlock and reached[i] is None:
                away = goal_point - p
                if np.linalg.norm(x[i][2:]) < deadlock.get('speed', 0.05) and np.linalg.norm(away) > run_cfg['goal_tolerance']:
                    still[i] += 1
                else:
                    still[i] = 0
                if still[i] >= deadlock.get('window', 25) and deadlock.get('mode') == 'swap':
                    # swap goals with a parked neighbour that sits closer to i's goal (agents identical)
                    still[i] = 0
                    near = [j for j in range(M) if j != i and reached[j] is not None
                            and np.linalg.norm(x[j][:2] - p) < deadlock.get('radius', 0.6)
                            and np.linalg.norm(x[j][:2] - goal_point) < np.linalg.norm(away)]
                    if near:
                        j = min(near, key=lambda k: np.linalg.norm(x[k][:2] - goal_point))
                        goals[i], goals[j] = goals[j], goals[i]
                        guides[i], guides[j] = guides[j], guides[i]
                        reached[j] = None
                        detours += 1
                        goal_point = tube.at(*goals[i])
                        target, kind = guides[i].target(tube, p, goal_point, local['switch_radius'], offset)
                elif still[i] >= deadlock.get('window', 25) and detour_until[i] < step:
                    detour_until[i], still[i] = step + deadlock.get('hold', 15), 0
                    detours += 1
                if detour_until[i] >= step:
                    ahead = (target - p) / max(np.linalg.norm(target - p), 1e-9)
                    right = np.array([ahead[1], -ahead[0]])
                    target = p + deadlock.get('shift', 0.6) * right + deadlock.get('forward', 0.2) * ahead
                    kind = ('detour', None)
            left_out = bool(limits.get('recover')) and tube.signed_clearance(p)[0] < 0
            recoveries += left_out
            hull, span = tube.local_hull(p, local['fov'], local['max_vertices'], include_agent=left_out)
            normals, offsets = halfspaces(hull)
            neighbours = {j: apts[j] for j in range(M) if j != i}
            U, info = planner.plan(x[i], u_prev[i], target, normals, offsets, apts[i], neighbours, obstacle_preds)
            statuses[info['status']] = statuses.get(info['status'], 0) + 1
            soft_used += (info.get('tube_slack') or 0.0) > 1e-4
            if planner.log_pairs:
                step_pairs.extend((i, j, f, a, sc) for j, f, a, sc in planner.pair_log)
            solve_times.append(info['solve_time'])
            plan_times.append(info['assembly_time'] + info['solve_time'])
            ok = U is not None and info['status'] in ('optimal', 'kept', 'relaxed')
            if ok:
                plans[i] = (x[i].copy(), U)
                P, _ = planner.predict(x[i], U)
                outside = ~inside_polygon(P, polygon)
                if outside.any():
                    planned_outside += 1
                u = U[:2]
                new_apts.append(planner.next_apt(x[i], U))
            else:
                # Paper gives no failure policy. Choice: brake within ||u||<=a_max and
                # broadcast that braking trajectory as the APT; every case is counted.
                fallbacks += 1
                if dm.get('fallback') == 'evade':
                    evasions += 1
                    braking = _evade(x[i], A, B, h, dm['a_max'], dm['v_max'], obstacle_preds, K + 1,
                                     dm.get('evade_trigger', 1.0))
                else:
                    braking = _braking(x[i], A, B, h, dm['a_max'], K + 1)
                u = braking[0][1]
                new_apts.append(np.array([state[:2] for state, _ in braking[1:]]))
            new_u.append(u)
            infos.append(dict(agent=i, status=info['status'], iterations=info.get('iterations'),
                              active=info['active_neighbours'], target=kind[0]))
            if i in highlight:
                hulls[i] = hull.round(4).tolist()
        # continuous-time check inside the step (quadratic motion under constant input)
        previous = [xi.copy() for xi in x]
        for tau in np.linspace(0, h, substeps + 1)[1:]:
            pos = [pv[:2] + tau * pv[2:] + 0.5 * tau * tau * ui for pv, ui in zip(previous, new_u)]
            d_min_cont = min(d_min_cont, _min_pair(pos))
            wall_min = min(wall_min, float(tube.signed_clearance(np.array(pos)).min()))
            for o, c in zip(obstacles, centres):
                o_pos = o.position(t + tau)
                obstacle_agent_min = min(obstacle_agent_min, float(min(np.linalg.norm(q - o_pos) for q in pos) - o.radius))
        x = [A @ xi + B @ ui for xi, ui in zip(x, new_u)]
        u_prev = new_u
        apts = new_apts
        t = round(t + h, 10)
        step += 1
        positions = [xi[:2] for xi in x]
        d_knot = _min_pair(positions)
        d_min_knot = min(d_min_knot, d_knot)
        max_speed = max(max_speed, max(float(np.linalg.norm(xi[2:])) for xi in x))
        max_input = max(max_input, max(float(np.linalg.norm(ui)) for ui in new_u))
        clearance = tube.signed_clearance(np.array(positions))
        for i in range(M):
            if reached[i] is None and np.linalg.norm(positions[i] - tube.at(*goals[i])) <= run_cfg['goal_tolerance']:
                reached[i] = t
        if planner.log_pairs:
            pair_records.append(dict(t=t, positions=[p.round(4).tolist() for p in positions],
                                     statuses=[f['status'] for f in infos], pairs=step_pairs))
        step_records.append(dict(t=t, d_min=d_knot, wall=clearance.round(4).tolist(),
                                 active=[f['active'] for f in infos], statuses=[f['status'] for f in infos],
                                 deform=deform_info))
        if step % record_every == 0:
            frames.append(dict(t=t, agents=[p.round(4).tolist() for p in positions],
                               obstacles=[o.position(t).round(4).tolist() for o in obstacles],
                               centreline=tube.points.round(4).tolist() if (deform_on or not frames) else None,
                               hulls=hulls))
        if progress:
            progress(t, sum(r is not None for r in reached), M)
        if all(r is not None for r in reached):
            break
    finished = all(r is not None for r in reached)
    summary = dict(
        completed=finished, agents=M, reached=sum(r is not None for r in reached),
        t_finish=max(reached) if finished else None, steps=step, simulated_time=t,
        d_min_knots=d_min_knot, d_min_continuous=d_min_cont,
        s_margin_knots=100 * (d_min_knot - r_prime) / r_prime,
        s_margin_continuous=100 * (d_min_cont - r_prime) / r_prime,
        min_wall_clearance=wall_min, plans_leaving_tube=planned_outside,
        min_agent_obstacle_surface=obstacle_agent_min if obstacles else None,
        min_tube_obstacle_clearance=tube_obstacle_min if obstacles else None,
        max_speed=max_speed, max_input=max_input,
        recoveries=recoveries, fallback_evade=evasions, plans_using_tube_slack=soft_used, deadlock_detours=detours, steps_curvature_limited=curvature_limited, steps_follow_limited=follow_limited,
        qp_status=statuses, fallbacks=fallbacks, qp_solves=len(solve_times),
        solve_time=_quantiles(solve_times), plan_time=_quantiles(plan_times),
        wall_clock=time.perf_counter() - wall_started)
    geometry = dict(nominal=tube.nominal.round(4).tolist(), rtube=tube.rtube.round(4).tolist(),
                    radius=tube.radius.round(4).tolist(),
                    obstacle_radius=[o.radius for o in obstacles], goals=[tube.at(*g).round(4).tolist() for g in goals])
    return dict(summary=summary, steps=step_records, frames=frames, geometry=geometry, reached=reached,
                pairs=pair_records)
