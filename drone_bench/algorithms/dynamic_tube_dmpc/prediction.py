"""Double-integrator model (1)-(3) and condensed prediction matrices (17)-(22)."""
import numpy as np


def system(h, d=2):
    I, O = np.eye(d), np.zeros((d, d))
    A = np.block([[I, h * I], [O, I]])
    B = np.vstack([0.5 * h * h * I, h * I])
    return A, B


def prediction_matrices(h, K, d=2):
    """Return Apos, Avel (dK x 2d) and Bpos, Bvel (dK x dK) for steps k=1..K."""
    A, B = system(h, d)
    Psi = np.hstack([np.eye(d), np.zeros((d, d))])
    Phi = np.hstack([np.zeros((d, d)), np.eye(d)])
    powers = [np.eye(2 * d)]
    for _ in range(K):
        powers.append(A @ powers[-1])
    Apos = np.vstack([Psi @ powers[k] for k in range(1, K + 1)])
    Avel = np.vstack([Phi @ powers[k] for k in range(1, K + 1)])
    Bpos = np.zeros((d * K, d * K))
    Bvel = np.zeros((d * K, d * K))
    for row in range(K):
        for col in range(row + 1):
            block = powers[row - col] @ B
            Bpos[d * row:d * row + d, d * col:d * col + d] = Psi @ block
            Bvel[d * row:d * row + d, d * col:d * col + d] = Phi @ block
    return Apos, Avel, Bpos, Bvel


def difference_matrix(K, d=2):
    """R in (37): (R U)_0 = u_0, (R U)_k = u_k - u_{k-1}."""
    R = np.eye(d * K)
    R[d:, :-d] -= np.eye(d * (K - 1))
    return R


def polygon_normals(sides):
    """Unit normals of a regular polygon; n'x <= c*cos(pi/sides) lies inside ||x||<=c."""
    angles = 2 * np.pi * np.arange(sides) / sides
    return np.stack([np.cos(angles), np.sin(angles)], axis=1), float(np.cos(np.pi / sides))
