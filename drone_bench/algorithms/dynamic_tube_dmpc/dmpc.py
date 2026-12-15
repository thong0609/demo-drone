"""Per-agent condensed QP (40)-(41): cost (33)-(39), limits (23), BVC (24)-(27), tube (31)-(32)."""
import time
import numpy as np
from .prediction import prediction_matrices, difference_matrix, polygon_normals
from .qp import DenseQP


def risk_activation(own_apt, neighbour_apt, r_min_prime, theta_inv, margin=0.0):
    """(26): first step k (0-based, horizon steps 1..K) with scaled distance <= r'_min, else None."""
    scaled = np.linalg.norm((own_apt - neighbour_apt) @ theta_inv, axis=1)
    hits = np.flatnonzero(scaled <= r_min_prime + margin)
    return int(hits[0]) if len(hits) else None


def bvc_halfplane(p_i, p_j, r_min_prime, theta_inv, sign='corrected'):
    """(24)-(25) as rows a'p <= b for agent i against neighbour j at one step.

    'corrected': keeps i on its own side, a_ij'p >= a_ij'(p_i+p_j)/2 + r'/2 ||Theta^-1(p_i-p_j)||.
    'printed': (25) exactly as printed (a'p <= a'mid - r'/2 ||.||), which pulls i towards j.
    """
    a = theta_inv @ theta_inv @ (p_i - p_j)
    middle = a @ (p_i + p_j) / 2
    gap = r_min_prime / 2 * np.linalg.norm(theta_inv @ (p_i - p_j))
    if sign == 'printed':
        return a, middle - gap
    return -a, -(middle + gap)


class AgentPlanner:
    def __init__(self, cfg):
        self.h, self.K, self.d = cfg['h'], cfg['K'], 2
        K, d = self.K, self.d
        self.Apos, self.Avel, self.Bpos, self.Bvel = prediction_matrices(self.h, K, d)
        stage = np.full(K, cfg['weights']['stage'])
        stage[-1] = cfg['weights']['terminal']
        self.Wpos = np.diag(np.repeat(stage, d))
        self.Wu = cfg['weights']['input'] * np.eye(d * K)
        self.Wd = cfg['weights']['input_change'] * np.eye(d * K)
        self.R = difference_matrix(K, d)
        hessian = 2 * (self.Bpos.T @ self.Wpos @ self.Bpos + self.Wu + self.R.T @ self.Wd @ self.R)
        self.qp = DenseQP(hessian)
        self.vmax, self.amax = cfg['v_max'], cfg['a_max']
        self.r_min_prime = cfg['r_min_prime']
        self.theta_inv = np.linalg.inv(np.diag(cfg.get('theta_r', [1.0, 1.0])))
        self.limit_mode = cfg.get('limit_mode', 'polygon')
        self.normals, self.shrink = polygon_normals(cfg.get('polygon_sides', 16))
        self.activation = cfg.get('activation', 'risk')
        self.risk_margin = cfg.get('risk_margin', 0.0)
        self.bvc_sign = cfg.get('bvc_sign', 'corrected')
        self.solver = cfg.get('solver', {})

    def _limit_rows(self, coefficient, offset, limit):
        """Stacked per-step limits on y_k = coefficient_k U + offset_k."""
        K, d = self.K, self.d
        blocks = coefficient.reshape(K, d, d * K)
        offsets = offset.reshape(K, d)
        if self.limit_mode == 'box':                                  # (23) as printed
            normals, bound = np.vstack([np.eye(d), -np.eye(d)]), limit
        else:                                                          # inscribed polygon of (13)-(14)
            normals, bound = self.normals, limit * self.shrink
        rows = np.einsum('qd,kdn->kqn', normals, blocks).reshape(-1, d * K)
        bounds = (bound - offsets @ normals.T).reshape(-1)
        return rows, bounds

    def predict(self, x, U):
        return (self.Apos @ x + self.Bpos @ U).reshape(self.K, self.d), (self.Avel @ x + self.Bvel @ U).reshape(self.K, self.d)

    def plan(self, x, u_previous, goal, hull_normals, hull_offsets, own_apt, neighbour_apts):
        started = time.perf_counter()
        K, d = self.K, self.d
        G = np.tile(goal, K)
        U_ref = np.zeros(d * K)
        U_ref[:d] = u_previous
        gradient = 2 * (self.Bpos.T @ self.Wpos @ (self.Apos @ x - G)) - 2 * (self.R.T @ self.Wd @ U_ref)
        rows, bounds = [], []
        r, b = self._limit_rows(self.Bvel, self.Avel @ x, self.vmax)
        rows.append(r); bounds.append(b)
        r, b = self._limit_rows(np.eye(d * K), np.zeros(d * K), self.amax)
        rows.append(r); bounds.append(b)
        base = (self.Apos @ x).reshape(K, d)
        Bp = self.Bpos.reshape(K, d, d * K)
        tube_rows = np.einsum('ed,kdn->ken', hull_normals, Bp).reshape(-1, d * K)
        tube_bounds = (hull_offsets[None, :] - base @ hull_normals.T).reshape(-1)
        rows.append(tube_rows); bounds.append(tube_bounds)
        active = []
        for j, apt in neighbour_apts.items():
            k_risk = 0 if self.activation == 'always' else risk_activation(
                own_apt, apt, self.r_min_prime, self.theta_inv, self.risk_margin)
            if k_risk is None:
                continue
            active.append((j, k_risk))
            for k in range(k_risk, K):
                a, bound = bvc_halfplane(own_apt[k], apt[k], self.r_min_prime, self.theta_inv, self.bvc_sign)
                rows.append((a @ Bp[k])[None, :]); bounds.append(np.array([bound - a @ base[k]]))
        A = np.vstack(rows)
        bvec = np.concatenate(bounds)
        self.last_problem = (A, bvec)
        assembled = time.perf_counter()
        U, info = self.qp.solve(gradient, A, bvec, self.solver.get('max_iterations', 60), self.solver.get('tolerance', 1e-7))
        finished = time.perf_counter()
        info.update(assembly_time=assembled - started, solve_time=finished - assembled,
                    active_neighbours=len(active), collision_rows=sum(K - k for _, k in active),
                    tube_rows=len(tube_bounds))
        return U, info

    def next_apt(self, x, U):
        """Shift the optimal prediction one step and extend it with zero acceleration."""
        P, V = self.predict(x, U)
        return np.vstack([P[1:], P[-1] + self.h * V[-1]])
