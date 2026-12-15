import json
import unittest
from pathlib import Path

import numpy as np

from drone_bench.algorithms.dynamic_tube_dmpc.dmpc import bvc_halfplane, risk_activation, AgentPlanner
from drone_bench.algorithms.dynamic_tube_dmpc.prediction import system, prediction_matrices, difference_matrix, polygon_normals
from drone_bench.algorithms.dynamic_tube_dmpc.qp import DenseQP
from drone_bench.algorithms.dynamic_tube_dmpc.tube import (ElasticTube, convex_hull, simplify_hull, halfspaces,
                                                          inside_polygon)
from drone_bench.algorithms.dynamic_tube_dmpc.simulation import run

ROOT = Path(__file__).resolve().parents[1]
I2 = np.eye(2)


class PredictionTests(unittest.TestCase):
    def test_condensed_matrices_match_step_by_step_rollout(self):
        h, K = 0.2, 6
        A, B = system(h)
        Apos, Avel, Bpos, Bvel = prediction_matrices(h, K)
        rng = np.random.default_rng(1)
        x0, U = rng.normal(size=4), rng.normal(size=2 * K)
        x, P, V = x0.copy(), [], []
        for k in range(K):
            x = A @ x + B @ U[2 * k:2 * k + 2]
            P.append(x[:2]); V.append(x[2:])
        np.testing.assert_allclose(Apos @ x0 + Bpos @ U, np.concatenate(P), atol=1e-12)
        np.testing.assert_allclose(Avel @ x0 + Bvel @ U, np.concatenate(V), atol=1e-12)

    def test_difference_matrix_matches_eq36(self):
        U = np.arange(8.0)
        np.testing.assert_allclose(difference_matrix(4) @ U, [0, 1, 2, 2, 2, 2, 2, 2])

    def test_inscribed_polygon_respects_euclidean_norm(self):
        normals, shrink = polygon_normals(16)
        angles = np.linspace(0, 2 * np.pi, 721)
        # the farthest feasible point in each direction lies inside the unit disc
        for a in angles:
            d = np.array([np.cos(a), np.sin(a)])
            reach = min(shrink / (n @ d) for n in normals if n @ d > 1e-9)
            self.assertLessEqual(reach, 1 + 1e-9)


class QPTests(unittest.TestCase):
    def test_matches_scipy_on_random_feasible_problem(self):
        from scipy.optimize import minimize
        rng = np.random.default_rng(3)
        M = rng.normal(size=(6, 6))
        H = M @ M.T + 6 * np.eye(6)
        f = rng.normal(size=6)
        A = rng.normal(size=(12, 6))
        b = A @ rng.normal(size=6) * 0 + rng.uniform(0.1, 1.0, size=12)   # x=0 strictly feasible
        x, info = DenseQP(H).solve(f, A, b)
        ref = minimize(lambda u: 0.5 * u @ H @ u + f @ u, np.zeros(6), jac=lambda u: H @ u + f,
                       constraints=[dict(type='ineq', fun=lambda u: b - A @ u, jac=lambda u: -A)],
                       method='SLSQP', options=dict(ftol=1e-12, maxiter=500))
        self.assertEqual(info['status'], 'optimal')
        np.testing.assert_allclose(x, ref.x, atol=1e-5)

    def test_infeasible_problem_is_reported(self):
        A = np.array([[1.0], [-1.0]])
        b = np.array([-1.0, -1.0])           # x <= -1 and x >= 1
        x, info = DenseQP(np.eye(1)).solve(np.zeros(1), A, b)
        self.assertIsNone(x)
        self.assertEqual(info['status'], 'infeasible')


class CollisionTests(unittest.TestCase):
    def test_corrected_bvc_keeps_separated_apt_point_feasible(self):
        p_i, p_j = np.array([0.0, 0.0]), np.array([0.5, 0.0])
        a, b = bvc_halfplane(p_i, p_j, 0.4, I2)
        self.assertLessEqual(a @ p_i, b + 1e-12)
        a2, b2 = bvc_halfplane(p_j, p_i, 0.4, I2)
        # any pair satisfying both half-planes is at least r'_min apart along the normal
        q_i = p_i + np.array([0.05, 0.0])
        self.assertLessEqual(a @ q_i, b + 1e-12)
        q_j = np.array([q_i[0] + 0.4, 0.0])
        self.assertLessEqual(a2 @ q_j, b2 + 1e-12)

    def test_printed_eq25_pulls_agent_towards_neighbour(self):
        p_i, p_j = np.array([0.0, 0.0]), np.array([0.5, 0.0])
        a, b = bvc_halfplane(p_i, p_j, 0.4, I2, sign='printed')
        self.assertGreater(a @ p_i, b)            # own (safe) point violates it
        self.assertLessEqual(a @ p_j, b)          # the neighbour's position satisfies it

    def test_risk_activation_returns_first_conflicting_step(self):
        own = np.array([[0, 0], [0.1, 0], [0.2, 0], [0.3, 0]], dtype=float)
        other = np.array([[1, 0], [0.8, 0], [0.55, 0], [0.4, 0]], dtype=float)
        self.assertEqual(risk_activation(own, other, 0.4, I2), 2)
        self.assertIsNone(risk_activation(own, other + 5, 0.4, I2))


class TubeTests(unittest.TestCase):
    def make(self):
        points = np.stack([np.linspace(0, 10, 41), np.zeros(41)], axis=1)
        return ElasticTube(points, np.full(41, 1.0), 0.4)

    def test_effective_radius_and_walls(self):
        tube = self.make()
        np.testing.assert_allclose(tube.rtube, 0.8)
        pts = np.array([[5.0, 0.3], [5.0, 1.0], [5.0, -1.1]])
        left, right = tube.wall_clearance(pts)
        np.testing.assert_allclose(left, [0.5, 0.2, 1.9], atol=1e-9)
        np.testing.assert_allclose(right, [1.1, 1.8, 0.3], atol=1e-9)
        # outside: depth to the nearer wall, not the far one
        np.testing.assert_allclose(tube.signed_clearance(pts), [0.5, -0.2, -0.3], atol=1e-9)

    def test_hull_contains_samples_and_simplification_stays_inside(self):
        rng = np.random.default_rng(0)
        pts = rng.normal(size=(60, 2))
        hull = convex_hull(pts)
        normals, offsets = halfspaces(hull)
        self.assertTrue(np.all(pts @ normals.T <= offsets + 1e-9))
        small = simplify_hull(hull, 5)
        self.assertLessEqual(len(small), 5)
        self.assertTrue(np.all(inside_polygon(small * 0.999, hull)))

    def test_deformation_pushes_away_keeps_endpoints_and_rate(self):
        tube = self.make()
        before = tube.points.copy()
        info = tube.deform([np.array([5.0, 0.5])], gamma=1.0, zeta=0.1, delta_safe=2.0, alpha=0.1,
                           window=3, sigma=1.5, max_step=0.05)
        moved = tube.points - before
        self.assertGreater(info['active_waypoints'], 0)
        np.testing.assert_allclose(moved[[0, -1]], 0)
        self.assertLessEqual(np.linalg.norm(moved, axis=1).max(), 0.05 + 1e-12)
        middle = int(np.argmin(np.abs(before[:, 0] - 5.0)))
        self.assertLess(moved[middle, 1], 0)      # obstacle above -> centreline moves down

    def test_far_obstacle_changes_nothing(self):
        tube = self.make()
        before = tube.points.copy()
        tube.deform([np.array([5.0, 9.0])], 1.0, 0.1, 2.0, 0.1, 3, 1.5, 0.05)
        np.testing.assert_allclose(tube.points, before)


class SimulationSmokeTests(unittest.TestCase):
    def test_short_static_run_reports_complete_diagnostics(self):
        cfg = json.loads((ROOT / 'configs/experiments/dynamic_tube_dmpc_static.json').read_text(encoding='utf-8'))
        cfg['run']['t_max'] = 0.6
        result = run(cfg)
        s = result['summary']
        self.assertEqual(s['steps'], 3)
        self.assertEqual(s['qp_solves'], 3 * cfg['scenario']['agents'])
        self.assertEqual(sum(s['qp_status'].values()), s['qp_solves'])
        self.assertEqual(len(result['frames']), 3)

    def test_dynamic_config_moves_tube(self):
        cfg = json.loads((ROOT / 'configs/experiments/dynamic_tube_dmpc_dynamic.json').read_text(encoding='utf-8'))
        cfg['run']['t_max'] = 0.4
        result = run(cfg)
        self.assertEqual(len(result['frames']), 2)
        self.assertIsNotNone(result['frames'][-1]['centreline'])


class LearnedActivationTests(unittest.TestCase):
    """Pair logging must not change behaviour; 'learned' with an unreachable threshold equals rule (26)."""

    def _short(self):
        cfg = json.loads((ROOT / 'configs/experiments/dynamic_tube_dmpc_dynamic.json').read_text(encoding='utf-8'))
        cfg['run']['t_max'] = 3.0
        return cfg

    @staticmethod
    def _trace(result):
        return [(s['statuses'], s['active'], round(s['d_min'], 12)) for s in result['steps']]

    def test_logging_does_not_change_the_run(self):
        plain = run(self._short())
        cfg = self._short()
        cfg['dmpc']['log_pairs'] = True
        logged = run(cfg)
        self.assertEqual(self._trace(plain), self._trace(logged))
        self.assertTrue(any(p['pairs'] for p in logged['pairs']))
        self.assertEqual(plain['pairs'], [])

    def test_learned_with_unreachable_threshold_equals_paper_rule(self):
        model = dict(mean=[0] * 6, scale=[1] * 6, coef=[0] * 6, intercept=0.0, threshold=2.0)
        cfg = self._short()
        cfg['dmpc'].update(activation='learned', learned_model=model)
        self.assertEqual(self._trace(run(self._short())), self._trace(run(cfg)))

    def test_learned_activation_only_adds_constraints(self):
        model = dict(mean=[0] * 6, scale=[1] * 6, coef=[0] * 6, intercept=0.0, threshold=0.0)   # always fires
        cfg = self._short()
        cfg['dmpc'].update(activation='learned', learned_model=model)
        eager = run(cfg)['steps']
        rule = run(self._short())['steps']
        self.assertGreaterEqual(sum(map(sum, (s['active'] for s in eager[:1]))),
                                sum(map(sum, (s['active'] for s in rule[:1]))))



class TubeLimitTests(unittest.TestCase):
    """Improvement step A: curvature limit, follow limit, recovery hull."""

    def _tube(self):
        xs = np.linspace(0, 10, 41)
        return ElasticTube(np.stack([xs, np.zeros_like(xs)], axis=1), np.ones(41), 0.4)

    def _push(self, tube, limits=None, agents=None, steps=30):
        for _ in range(steps):
            tube.deform([[5.0, 0.8]], 1.0, 0.1, 3.15, 0.3, 4, 2.0, 0.1, limits=limits, agents=agents)
        return tube

    def test_curvature_limit_keeps_radius_above_minimum(self):
        from drone_bench.algorithms.dynamic_tube_dmpc.tube import curvature
        free = self._push(self._tube())
        limited = self._push(self._tube(), limits=dict(min_radius=5.0))
        self.assertGreater(curvature(free.points).max(), 1 / 5.0)
        self.assertLessEqual(curvature(limited.points).max(), 1 / 5.0 + 1e-6)
        self.assertGreater(np.abs(limited.points[:, 1]).max(), 0.05)      # still deforms

    def test_follow_limit_caps_waypoints_near_agents(self):
        tube = self._tube()
        before = tube.points.copy()
        agent = np.array([[5.0, 0.0]])
        tube.deform([[5.0, 0.8]], 1.0, 0.1, 3.15, 0.3, 4, 2.0, 0.1,
                    limits=dict(follow_step=0.02, follow_radius=1.0), agents=agent)
        moved = np.linalg.norm(tube.points - before, axis=1)
        near = np.linalg.norm(before - agent, axis=1) <= 1.0
        self.assertLessEqual(moved[near].max(), 0.02 + 1e-9)
        self.assertGreater(moved[~near].max(), 0.02)

    def test_recovery_hull_contains_agent_outside_tube(self):
        tube = self._tube()
        p = np.array([5.0, 1.2])                                            # outside (Rtube 0.8)
        self.assertLess(tube.signed_clearance(p)[0], 0)
        hull, _ = tube.local_hull(p, 1.5, 8, include_agent=True)
        normals, offsets = halfspaces(hull)
        self.assertTrue(np.all(normals @ p <= offsets + 1e-9))
        plain, _ = tube.local_hull(p, 1.5, 8)
        n2, o2 = halfspaces(plain)
        self.assertFalse(np.all(n2 @ p <= o2 + 1e-9))


class ObstacleConstraintTests(unittest.TestCase):
    def test_plan_keeps_predicted_positions_off_obstacle(self):
        cfg = json.loads((ROOT / 'configs/experiments/dynamic_tube_dmpc_dynamic.json').read_text(encoding='utf-8'))['dmpc']
        cfg['obstacle_constraint'] = True
        planner = AgentPlanner(cfg)
        K = cfg['K']
        x = np.array([0.0, 0.0, 1.0, 0.0])
        apt = np.array([[0.2 * (k + 1), 0.0] for k in range(K)])
        hull = np.array([[-1, -2], [6, -2], [6, 2], [-1, 2]], dtype=float)
        normals, offsets = halfspaces(hull)
        obstacle = (np.tile([2.0, 0.3], (K, 1)), 0.5)
        U, info = planner.plan(x, np.zeros(2), np.array([5.0, 0.0]), normals, offsets, apt, {}, [obstacle])
        self.assertEqual(info['status'], 'optimal')
        self.assertGreater(info['obstacle_rows'], 0)
        P, _ = planner.predict(x, U)
        self.assertGreaterEqual(np.linalg.norm(P - [2.0, 0.3], axis=1).min(), 0.5 + 0.2 - 1e-6)
        free, _ = AgentPlanner(dict(cfg, obstacle_constraint=False)).plan(
            x, np.zeros(2), np.array([5.0, 0.0]), normals, offsets, apt, {}, [obstacle])
        P_free, _ = planner.predict(x, free)
        self.assertLess(np.linalg.norm(P_free - [2.0, 0.3], axis=1).min(), 0.7)


class SoftTubeAndEvadeTests(unittest.TestCase):
    def _setup(self, soft):
        cfg = json.loads((ROOT / 'configs/experiments/dynamic_tube_dmpc_dynamic.json').read_text(encoding='utf-8'))['dmpc']
        if soft:
            cfg['soft_tube'] = dict(rho_quad=1e3, rho_lin=1e2, max=1.0)
        hull = np.array([[-1, -0.5], [6, -0.5], [6, 0.5], [-1, 0.5]], dtype=float)
        return AgentPlanner(cfg), halfspaces(hull), cfg['K']

    def test_soft_tube_unused_when_hard_problem_feasible(self):
        planner, (n, o), K = self._setup(True)
        x = np.array([0.0, 0.0, 0.5, 0.0])
        apt = np.array([[0.1 * (k + 1), 0.0] for k in range(K)])
        U, info = planner.plan(x, np.zeros(2), np.array([5.0, 0.0]), n, o, apt, {})
        hard, _ = self._setup(False)[0].plan(x, np.zeros(2), np.array([5.0, 0.0]), n, o, apt, {})
        self.assertLess(info['tube_slack'], 1e-4)
        np.testing.assert_allclose(U, hard, atol=1e-3)

    def test_soft_tube_keeps_agent_outside_hull_feasible(self):
        x = np.array([0.0, 0.9, 0.0, 0.0])                                   # 0.4 m outside the hull
        hard, (n, o), K = self._setup(False)
        apt = np.tile(x[:2], (K, 1))
        U, info = hard.plan(x, np.zeros(2), np.array([5.0, 0.0]), n, o, apt, {})
        self.assertIsNone(U)
        soft, _, _ = self._setup(True)
        U, info = soft.plan(x, np.zeros(2), np.array([5.0, 0.0]), n, o, apt, {})
        self.assertEqual(info['status'], 'optimal')
        self.assertGreater(info['tube_slack'], 0.3)

    def test_evade_moves_away_from_obstacle(self):
        from drone_bench.algorithms.dynamic_tube_dmpc.simulation import _evade
        A, B = system(0.2)
        x = np.array([0.0, 0.0, 0.0, 0.0])
        preds = [(np.array([[0.6 + 0.0 * k, 0.0] for k in range(15)]), 0.3)]
        out = _evade(x, A, B, 0.2, 3.0, 1.0, preds, 6, 1.0)
        self.assertLess(out[-1][0][0], -0.1)                                 # moved in -x, away from obstacle

    def test_priority_fallback_relaxes_bvc_only_when_infeasible(self):
        cfg = json.loads((ROOT / 'configs/experiments/dynamic_tube_dmpc_dynamic.json').read_text(encoding='utf-8'))['dmpc']
        cfg.update(soft_tube=dict(rho_quad=1e3, rho_lin=1e2, max=1.0),
                   priority_fallback=dict(rho_quad=1e4, rho_lin=1e3, max=0.4))
        planner = AgentPlanner(cfg)
        hull = np.array([[-1, -0.5], [6, -0.5], [6, 0.5], [-1, 0.5]], dtype=float)
        n, o = halfspaces(hull)
        K = cfg['K']
        x = np.zeros(4)
        apt = np.tile(x[:2], (K, 1))
        far = {1: np.tile([3.0, 0.0], (K, 1))}
        U, info = planner.plan(x, np.zeros(2), np.array([5.0, 0.0]), n, o, apt, far)
        self.assertEqual(info['status'], 'optimal')                        # no relaxation needed
        close = {1: np.tile([0.15, 0.0], (K, 1))}                            # 0.15 m apart: hard BVC infeasible
        U, info = planner.plan(x, np.zeros(2), np.array([5.0, 0.0]), n, o, apt, close)
        self.assertEqual(info['status'], 'relaxed')
        self.assertGreater(info['bvc_slack'], 0.0)
        self.assertLessEqual(info['bvc_slack'], 0.4 + 1e-6)

if __name__ == '__main__':
    unittest.main()
