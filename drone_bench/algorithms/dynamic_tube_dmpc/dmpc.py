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


PAIR_RANGE = 1.5          # only pairs whose predicted distance comes within this range are logged/scored
FEATURES = ('d_now', 'd_pred_min', 'k_min', 'closing_speed', 'own_speed', 'crowd')


def pair_features(own_apt, neighbour_apt, own_speed, crowd, theta_inv, h):
    """Features known to agent i at decision time from the exchanged APTs only (distributed)."""
    scaled = np.linalg.norm((own_apt - neighbour_apt) @ theta_inv, axis=1)
    k_min = int(np.argmin(scaled))
    closing = (scaled[0] - scaled[min(2, len(scaled) - 1)]) / (2 * h)   # >0: approaching
    return np.array([scaled[0], scaled[k_min], k_min / len(scaled), closing, own_speed, crowd])


def learned_score(model, features):
    """Logistic model exported from training: P(trouble within the label window | no early activation)."""
    z = (features - np.asarray(model['mean'])) / np.asarray(model['scale'])
    return float(1.0 / (1.0 + np.exp(-(z @ np.asarray(model['coef']) + model['intercept']))))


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
        # 'learned': a pair is activated from k=0 when the model score exceeds the threshold;
        # the paper rule (26) is kept as a floor, so the model can only activate earlier, never later.
        self.model = cfg.get('learned_model')
        self.log_pairs = cfg.get('log_pairs', False)
        # Improvement E8c (not in the paper): agent-obstacle half-planes, like BVC against a
        # constant-velocity prediction of each obstacle; only for obstacles within obstacle_range.
        self.obstacle_qp = cfg.get('obstacle_constraint', False)
        self.obstacle_range = cfg.get('obstacle_range', 3.0)
        # Improvement E8c-2 (not in the paper): soft tube. One slack sigma >= 0 (<= soft_tube_max)
        # relaxes every hull row, cost rho_quad*sigma^2 + rho_lin*sigma (exact-penalty style, so
        # sigma stays 0 while the hard problem is feasible); BVC, obstacle and limits stay hard.
        self.soft = cfg.get('soft_tube') or None
        # E8c-3 (not in the paper): when the QP is infeasible, re-solve with the BVC rows softened
        # by one shared slack (penalty much heavier than the tube slack); obstacle rows stay hard.
        self.priority = cfg.get('priority_fallback') or None
        self.hessian = hessian
        self._qps = {}

    def _solve(self, gradient, rows, bounds, groups):
        """Solve with one shared slack per group: rows in group get a'x - sigma <= b, 0 <= sigma <= max,
        cost rho_quad*sigma^2 + rho_lin*sigma. Returns (U, info, {group: sigma})."""
        A, b = np.vstack(rows), np.concatenate(bounds)
        if not groups:
            U, info = self.qp.solve(gradient, A, b, self.solver.get('max_iterations', 60), self.solver.get('tolerance', 1e-7))
            return U, info, {}
        n, m = A.shape[1], len(groups)
        sizes = np.cumsum([0] + [len(r) for r in rows])
        columns = np.zeros((len(b), m))
        for g, (_, members, _) in enumerate(groups):
            for idx in members:
                columns[sizes[idx]:sizes[idx + 1], g] = -1.0
        eye = np.hstack([np.zeros((m, n)), np.eye(m)])
        A = np.vstack([np.hstack([A, columns]), -eye, eye])
        b = np.concatenate([b, np.zeros(m), [p.get('max', 1.0) for _, _, p in groups]])
        key = tuple((p.get('rho_quad', 1e3)) for _, _, p in groups)
        if key not in self._qps:
            H = np.zeros((n + m, n + m))
            H[:n, :n] = self.hessian
            H[n:, n:] = np.diag([2 * q for q in key])
            self._qps[key] = DenseQP(H)
        g = np.concatenate([gradient, [p.get('rho_lin', 1e2) for _, _, p in groups]])
        x, info = self._qps[key].solve(g, A, b, self.solver.get('max_iterations', 60), self.solver.get('tolerance', 1e-7))
        if x is None:
            return None, info, {}
        return x[:n], info, {name: float(x[n + k]) for k, (name, _, _) in enumerate(groups)}
        self.pair_log = []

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

    def plan(self, x, u_previous, goal, hull_normals, hull_offsets, own_apt, neighbour_apts, obstacles=None):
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
        keep_rows, keep_bounds = [], []   # E8e: every pair within range, every k, "not closer than own APT"
        scoring = self.log_pairs or self.activation == 'learned'
        if scoring:
            self.pair_log = []
            near = {j: np.linalg.norm((own_apt - apt) @ self.theta_inv, axis=1).min()
                    for j, apt in neighbour_apts.items()}
            crowd = sum(1 for v in near.values() if v < 1.0)
            speed = float(np.linalg.norm(x[2:]))
        for j, apt in neighbour_apts.items():
            if self.priority and self.priority.get('keep_apt') and \
                    np.linalg.norm(own_apt - apt, axis=1).min() < self.priority.get('keep_range', PAIR_RANGE):
                for k in range(K):
                    a, bound = bvc_halfplane(own_apt[k], apt[k], self.r_min_prime, self.theta_inv, self.bvc_sign)
                    keep_rows.append((a @ Bp[k])[None, :])
                    keep_bounds.append(np.array([max(bound, a @ own_apt[k] + 1e-6) - a @ base[k]]))
            k_risk = 0 if self.activation == 'always' else risk_activation(
                own_apt, apt, self.r_min_prime, self.theta_inv, self.risk_margin)
            if scoring and near[j] < PAIR_RANGE:
                f = pair_features(own_apt, apt, speed, crowd, self.theta_inv, self.h)
                score = learned_score(self.model, f) if self.model else None
                if self.activation == 'learned' and score >= self.model['threshold']:
                    k_risk = 0
                self.pair_log.append((j, f.tolist(), k_risk is not None, score))
            if k_risk is None:
                continue
            active.append((j, k_risk))
            for k in range(k_risk, K):
                a, bound = bvc_halfplane(own_apt[k], apt[k], self.r_min_prime, self.theta_inv, self.bvc_sign)
                rows.append((a @ Bp[k])[None, :]); bounds.append(np.array([bound - a @ base[k]]))
        bvc_end = len(rows)                                         # rows[3:bvc_end] are BVC rows
        obstacle_rows = 0
        if self.obstacle_qp and obstacles:
            for centre_k, radius in obstacles:                      # centre_k: K x 2 predicted centres
                gap = own_apt - centre_k
                dist = np.linalg.norm(gap, axis=1)
                for k in np.flatnonzero(dist < self.obstacle_range + radius):
                    n = gap[k] / max(dist[k], 1e-9)                  # n'p >= n'o + radius + r'/2
                    rows.append((-n @ Bp[k])[None, :])
                    bounds.append(np.array([-(n @ centre_k[k] + radius + self.r_min_prime / 2) + n @ base[k]]))
                    obstacle_rows += 1
        A = np.vstack(rows)
        bvec = np.concatenate(bounds)
        groups = [('tube', [2], self.soft)] if self.soft else []
        self.last_problem = (A, bvec)
        assembled = time.perf_counter()
        U, info, slacks = self._solve(gradient, rows, bounds, groups)
        if U is None and self.priority and bvc_end > 3 and self.priority.get('keep_apt'):
            # stage 2: each BVC row only forbids getting closer than the own APT (which satisfies it)
            tube_group = [('tube', [2], self.soft or dict(rho_quad=1e3, rho_lin=1e2, max=1.0))]
            U2, info2, slacks2 = self._solve(gradient, rows[:3] + keep_rows + rows[bvc_end:],
                                             bounds[:3] + keep_bounds + bounds[bvc_end:], tube_group)
            if U2 is not None:
                U, info, slacks = U2, info2, slacks2
                info['status'] = 'kept'
        if U is None and self.priority and bvc_end > 3:
            # E8c-3 priority fallback: obstacle and limits hard, BVC soft (heavy), tube soft (lighter)
            tube_group = [('tube', [2], self.soft or dict(rho_quad=1e3, rho_lin=1e2, max=1.0))]
            U2, info2, slacks2 = self._solve(gradient, rows, bounds,
                                             tube_group + [('bvc', list(range(3, bvc_end)), self.priority)])
            if U2 is not None:
                U, info, slacks = U2, info2, slacks2
                info['status'] = 'relaxed'
        finished = time.perf_counter()
        info.update(assembly_time=assembled - started, solve_time=finished - assembled,
                    active_neighbours=len(active), collision_rows=sum(K - k for _, k in active),
                    tube_rows=len(tube_bounds), obstacle_rows=obstacle_rows,
                    tube_slack=slacks.get('tube'), bvc_slack=slacks.get('bvc'))
        return U, info

    def next_apt(self, x, U):
        """Shift the optimal prediction one step and extend it with zero acceleration."""
        P, V = self.predict(x, U)
        return np.vstack([P[1:], P[-1] + self.h * V[-1]])
