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


if __name__ == '__main__':
    unittest.main()
