"""Dense convex QP  min 0.5 x'Hx + f'x  s.t.  A x <= b  (primal-dual interior point).

Mehrotra predictor-corrector; each iteration solves one n x n system
(H + A' diag(lambda/s) A), cheap for the n = 2K = 30 variables used here.
Hildreth dual coordinate descent (as in controllers/dmpc/qp.c) was tried first but
stalled for hundreds of sweeps on feasible problems with many near-parallel BVC
rows, so it was replaced. When the method does not converge, an LP feasibility
check (scipy HiGHS) separates 'infeasible' (constraint set proven empty) from
'not_converged'. A non-converged iterate is never used as a plan.
"""
import numpy as np


class DenseQP:
    def __init__(self, hessian):
        hessian = np.asarray(hessian, dtype=float)
        if not np.allclose(hessian, hessian.T, atol=1e-10):
            raise ValueError('Hessian must be symmetric')
        if np.linalg.eigvalsh(hessian).min() <= 1e-12:
            raise ValueError('Hessian must be positive definite')
        self.H = hessian
        self.n = len(hessian)

    @staticmethod
    def infeasible(A, b):
        """True only when an LP proves {x : A x <= b} empty."""
        from scipy.optimize import linprog
        result = linprog(np.zeros(A.shape[1]), A_ub=A, b_ub=b, bounds=[(None, None)] * A.shape[1], method='highs')
        return result.status == 2

    def solve(self, gradient, rows, bounds, max_iterations=60, tolerance=1e-7):
        H, f = self.H, np.asarray(gradient, dtype=float)
        A = np.asarray(rows, dtype=float).reshape(-1, self.n)
        b = np.asarray(bounds, dtype=float)
        m = len(b)
        if m == 0:
            return np.linalg.solve(H, -f), dict(status='optimal', iterations=0, violation=0.0, gap=0.0, constraints=0)
        scale = np.maximum(np.linalg.norm(A, axis=1), 1e-12)     # row scaling: same feasible set
        A, b = A / scale[:, None], b / scale
        x = np.zeros(self.n)
        s = np.maximum(b - A @ x, 1.0)
        lam = np.ones(m)
        norm_f, norm_b = 1 + np.abs(f).max(), 1 + np.abs(b).max()

        def step_length(v, dv):
            negative = dv < 0
            return min(1.0, float(np.min(-v[negative] / dv[negative]))) if negative.any() else 1.0

        status, iteration = 'not_converged', 0
        for iteration in range(1, max_iterations + 1):
            rd = H @ x + f + A.T @ lam
            rp = A @ x + s - b
            mu = float(s @ lam) / m
            if (np.abs(rd).max() <= tolerance * norm_f and np.abs(rp).max() <= tolerance * norm_b
                    and mu <= tolerance):
                status = 'optimal'
                break
            w = lam / s
            try:
                factor = np.linalg.cholesky(H + A.T @ (w[:, None] * A))
            except np.linalg.LinAlgError:
                break

            def newton(rc):
                rhs = -rd - A.T @ ((-rc + lam * rp) / s)
                dx = np.linalg.solve(factor.T, np.linalg.solve(factor, rhs))
                ds = -rp - A @ dx
                dlam = (-rc - lam * ds) / s
                return dx, ds, dlam
            dx, ds, dlam = newton(s * lam)
            alpha = min(step_length(s, ds), step_length(lam, dlam))
            mu_aff = float((s + alpha * ds) @ (lam + alpha * dlam)) / m
            sigma = (mu_aff / mu) ** 3
            dx, ds, dlam = newton(s * lam + ds * dlam - sigma * mu)
            alpha = 0.99 * min(step_length(s, ds), step_length(lam, dlam))
            x, s, lam = x + alpha * dx, s + alpha * ds, lam + alpha * dlam
            if not (np.all(np.isfinite(x)) and np.all(np.isfinite(lam))) or lam.max() > 1e12:
                break                                   # divergence: typical of an empty feasible set
        violation = float(np.max(A @ x - b))
        info = dict(status=status, iterations=iteration, violation=violation,
                    gap=float(s @ lam) / m, constraints=m)
        if status != 'optimal':
            if self.infeasible(A, b):
                info['status'] = 'infeasible'
            elif not np.all(np.isfinite(x)):
                info['status'] = 'nonfinite'
            return None, info
        return x, info
