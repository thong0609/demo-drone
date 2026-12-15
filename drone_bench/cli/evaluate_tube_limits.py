"""Improvement step A for the dynamic tube DMPC adaptation: tube that does not abandon its agents.

    python -X utf8 -m drone_bench.cli.evaluate_tube_limits

Three changes (none in the paper), all in tube.py, off unless config tube_limits.enabled:
curvature limit (min_radius), follow limit near agents (follow_step within follow_radius),
recovery hull for agents left outside the tube. Limits are fixed a priori (not tuned on
these results): min_radius 1.0 m > Rtube 0.8 m and > v_max^2/a_max = 0.33 m; follow_step
0.04 m/update < 0.06 m an agent covers from rest in one step.
Compared on the two held-out scenarios of learn_bvc_activation (paper, faster obstacles).
"""
import argparse
import copy
import hashlib
import json
import platform
import sys
import time
from multiprocessing import Pool
from pathlib import Path

from ..algorithms.dynamic_tube_dmpc.simulation import run
from .learn_bvc_activation import POLICIES, variant

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'artifacts/dynamic_tube_dmpc/tube_limits'
MODEL = ROOT / 'artifacts/dynamic_tube_dmpc/learned_activation/model.json'
FULL = dict(enabled=True, min_radius=1.0, follow_radius=1.5, follow_step=0.04, recover=True)
PARTS = {
    'none': None,
    'full': FULL,
    'curvature': dict(enabled=True, min_radius=1.0),
    'follow': dict(enabled=True, follow_radius=1.5, follow_step=0.04),
    'recover': dict(enabled=True, recover=True),
    'no_curvature': dict(enabled=True, follow_radius=1.5, follow_step=0.04, recover=True),
    'full_yield': dict(FULL, yield_to_obstacles=True),
}
OBSTACLE_QP = dict(obstacle_constraint=True, obstacle_range=3.0)   # E8c, in dmpc config
PRIORITY = dict(priority_fallback=dict(rho_quad=1e4, rho_lin=1e3, max=0.4))   # E8c-3
SWAP = dict(mode='swap', window=25, speed=0.05, radius=0.6)   # E8c-5, simulation config
DEADLOCK = dict(window=25, speed=0.05, hold=15, shift=0.6, forward=0.2)   # E8c-4, simulation config
SOFT = dict(soft_tube=dict(rho_quad=1e3, rho_lin=1e2, max=1.0), fallback='evade', evade_trigger=1.0)  # E8c-2
# (scenario, BVC policy, tube limits)
RUNS = [(sc, pol, lim) for sc in ('test_paper', 'test_fast')
        for pol, lim in [('risk', 'none'), ('margin_0.2', 'none'), ('risk', 'full'),
                         ('margin_0.2', 'full'), ('learned', 'full')]]
RUNS += [('test_paper', 'margin_0.2', part) for part in ('curvature', 'follow', 'recover')]
# Suite 'sweep' (E8b): faster obstacles, and a deeper intrusion that bends the tube harder.
SWEEP = [(f'speed_{v}', pol, lim) for v in ('0.5', '0.6', '0.8')
         for pol, lim in [('risk', 'none'), ('margin_0.2', 'full'), ('learned', 'full')]]
SWEEP += [('deep', pol, lim) for pol, lim in [('risk', 'none'), ('margin_0.2', 'full'),
                                              ('learned', 'full'), ('learned', 'no_curvature')]]


# Suite 'obstacle' (E8c): agent-obstacle constraint in the QP, with/without the tube yielding.
OBSTACLE = [(sc, 'learned', lim) for sc in ('test_paper', 'test_fast', 'speed_0.5', 'speed_0.6', 'speed_0.8')
            for lim in ('full+obsqp', 'full_yield+obsqp')]
# Suite 'soft' (E8c-2): soft tube + evasive fallback, with the obstacle constraint.
SOFT_RUNS = [(sc, 'learned', lim) for sc in ('test_paper', 'test_fast', 'speed_0.5', 'speed_0.6', 'speed_0.8')
             for lim in ('full+obsqp+soft', 'none+obsqp+soft')]

# Suite 'priority' (E8c-3): when the QP is infeasible, re-solve with BVC soft (heavy), obstacle hard.
PRIORITY_RUNS = [(sc, 'learned', 'none+obsqp+soft+prio')
                 for sc in ('test_paper', 'test_fast', 'speed_0.5', 'speed_0.6', 'speed_0.8')]
# Suite 'detour' (E8c-4): priority fallback + right-hand detour on deadlock.
DETOUR_RUNS = [(sc, 'learned', 'none+obsqp+soft+prio+detour')
               for sc in ('test_paper', 'test_fast', 'speed_0.5', 'speed_0.6', 'speed_0.8')]

SWAP_RUNS = [(sc, 'learned', 'none+obsqp+soft+prio+swap')
             for sc in ('test_paper', 'test_fast', 'speed_0.5', 'speed_0.6', 'speed_0.8')]

# Suite 'sigma' (E8e): smaller BVC slack cap in the priority fallback.
SIGMA_RUNS = [(sc, 'learned', f'none+obsqp+soft+prio{m}+swap')
              for sc in ('test_fast', 'speed_0.6', 'speed_0.8') for m in ('0.1', '0.2')]

# Suite 'keep' (E8e lần 2): stage 2 keeps every BVC no looser than the own APT before slack.
KEEP_RUNS = [(sc, 'learned', 'none+obsqp+soft+priokeep+swap')
             for sc in ('test_paper', 'test_fast', 'speed_0.5', 'speed_0.6', 'speed_0.8')]

# Suite 'early' (E8e lần 3): earlier BVC activation now that infeasibility has a fallback.
EARLY_RUNS = [(sc, pol, 'none+obsqp+soft+prio+swap')
              for sc in ('test_paper', 'test_fast', 'speed_0.5', 'speed_0.6', 'speed_0.8')
              for pol in ('always', 'margin_0.2')]


def scenario(name):
    """test_* from learn_bvc_activation; speed_<v>: paper paths at v m/s (same start and stop
    points); deep: paper speed, but each obstacle travels 1.3 m further into the tube."""
    if name.startswith('test_'):
        return variant(name)
    config = variant('test_paper')
    for o in config['scenario']['obstacles']:
        travel = abs(o['velocity'][1]) * o['stop_time']
        sign = 1.0 if o['velocity'][1] > 0 else -1.0
        if name.startswith('speed_'):
            speed = float(name.split('_')[1])
        elif name == 'deep':
            speed, travel = abs(o['velocity'][1]), travel + 1.3
        else:
            raise ValueError(name)
        o['velocity'][1] = sign * speed
        o['stop_time'] = round(travel / speed, 3)
    return config


def job(args):
    scenario_arg, policy, limits, model = args
    scenario_name = scenario_arg
    config = scenario(scenario_name)
    if policy == 'learned':
        config['dmpc'].update(activation='learned', risk_margin=0.0, learned_model=model)
    else:
        config['dmpc'].update(POLICIES[policy])
    tube_part, _, extra = limits.partition('+')
    extra = extra.split('+')
    if PARTS[tube_part]:
        config['tube_limits'] = PARTS[tube_part]
    if 'obsqp' in extra:
        config['dmpc'].update(OBSTACLE_QP)
    if 'soft' in extra:
        config['dmpc'].update(SOFT)
    for token in extra:
        if token.startswith('prio'):                        # 'prio' or 'prio<max slack>', e.g. prio0.1
            config['dmpc'].update(copy.deepcopy(PRIORITY))
            rest = token[4:]
            if rest.startswith('keep'):                     # 'priokeep': stage 2 "not closer than APT" first
                config['dmpc']['priority_fallback']['keep_apt'] = True
                rest = rest[4:]
            if rest:
                config['dmpc']['priority_fallback']['max'] = float(rest)
    if 'detour' in extra:
        config['deadlock'] = DEADLOCK
    if 'swap' in extra:
        config['deadlock'] = SWAP
    started = time.perf_counter()
    s = run(copy.deepcopy(config), record_every=10 ** 6)['summary']
    s.update(scenario=scenario_name, policy=policy, limits=limits, run_seconds=time.perf_counter() - started)
    return config, s


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=float), encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--workers', type=int, default=13)
    parser.add_argument('--suite', choices=['main', 'sweep', 'obstacle', 'soft', 'priority', 'detour', 'swap', 'sigma', 'keep', 'early'], default='main')
    args = parser.parse_args(argv)
    runs = dict(main=RUNS, sweep=SWEEP, obstacle=OBSTACLE, soft=SOFT_RUNS, priority=PRIORITY_RUNS, detour=DETOUR_RUNS, swap=SWAP_RUNS, sigma=SIGMA_RUNS, keep=KEEP_RUNS, early=EARLY_RUNS)[args.suite]
    out = OUT if args.suite == 'main' else OUT / args.suite
    model = json.loads(MODEL.read_text(encoding='utf-8'))
    sources = ['drone_bench/algorithms/dynamic_tube_dmpc/' + n for n in ('dmpc.py', 'simulation.py', 'tube.py')] + [
        'drone_bench/cli/evaluate_tube_limits.py', 'drone_bench/cli/learn_bvc_activation.py',
        'configs/experiments/dynamic_tube_dmpc_dynamic.json', 'artifacts/dynamic_tube_dmpc/learned_activation/model.json']
    write(out / 'provenance.json', dict(sources={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sources},
                                        platform=platform.platform(), python=sys.version.split()[0], limits=PARTS))
    rows = []
    with Pool(min(args.workers, len(runs))) as pool:
        for config, s in pool.imap_unordered(job, [(*r, model) for r in runs]):
            name = f"{s['scenario']}__{s['policy']}__{s['limits']}"
            write(out / name / 'summary.json', s)
            write(out / name / 'resolved_config.json', config)
            rows.append(s)
            print(f"{name}: {s['reached']}/{s['agents']} d_min {s['d_min_knots']:.3f}", flush=True)
    rows.sort(key=lambda r: [list(map(tuple, runs)).index((r['scenario'], r['policy'], r['limits']))])
    fmt = lambda v, n=3: '—' if v is None else f'{v:.{n}f}'
    lines = ['| Kịch bản | Bật BVC | Giới hạn tube | Tới đích | t_finish (s) | d_min (m) | QP vô nghiệm / tổng | '
             'Hở thành tube min (m) | Kế hoạch ra ngoài tube | UAV–vật cản min (m) | Hở tube–vật cản min (m) | Lần kéo về | Chu kỳ giới hạn độ cong | Kế hoạch dùng tube mềm |',
             '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        lines.append(f"| {r['scenario']} | {r['policy']} | {r['limits']} | {r['reached']}/{r['agents']} | "
                     f"{fmt(r['t_finish'], 1)} | {fmt(r['d_min_knots'])} | {r['qp_status'].get('infeasible', 0)} / {r['qp_solves']} | "
                     f"{fmt(r['min_wall_clearance'])} | {r['plans_leaving_tube']} | {fmt(r['min_agent_obstacle_surface'])} | "
                     f"{fmt(r['min_tube_obstacle_clearance'])} | {r['recoveries']} | {r['steps_curvature_limited']} | "
                     f"{r.get('plans_using_tube_slack', 0)} |")
    (out / 'comparison.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    write(out / 'results.json', rows)
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
