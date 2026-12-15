"""2D virtual tube (9), elastic reconstruction (28)-(30) and local convex hull (31).

The tube is the polygon bounded by l_a +/- Rtube n(l_a) along the centerline
waypoints. Agent centres must stay inside it (Rtube already subtracts r'_min/2).
"""
import numpy as np


def _segment_distances(points, a, b):
    """Distances from each point (P x 2) to each segment a[s]-b[s]; returns P x S."""
    ab = b - a
    length2 = np.maximum(np.einsum('ij,ij->i', ab, ab), 1e-18)
    ap = points[:, None, :] - a[None, :, :]
    t = np.clip(np.einsum('psj,sj->ps', ap, ab) / length2, 0.0, 1.0)
    closest = a[None, :, :] + t[..., None] * ab[None, :, :]
    return np.linalg.norm(points[:, None, :] - closest, axis=2), t


def polyline_distance(points, line):
    points = np.atleast_2d(points)
    distances, _ = _segment_distances(points, line[:-1], line[1:])
    return distances.min(axis=1)


def inside_polygon(points, polygon):
    points = np.atleast_2d(points)
    x, y = points[:, 0:1], points[:, 1:2]
    xa, ya = polygon[:, 0], polygon[:, 1]
    xb, yb = np.roll(xa, -1), np.roll(ya, -1)
    crosses = ((ya > y) != (yb > y)) & (x < (xb - xa) * (y - ya) / np.where(yb == ya, 1e-18, yb - ya) + xa)
    return crosses.sum(axis=1) % 2 == 1


def convex_hull(points):
    """Andrew monotone chain, counter-clockwise, no repeated end vertex."""
    pts = sorted(set(map(tuple, np.round(points, 12))))
    if len(pts) < 3:
        return np.array(pts)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1])


def simplify_hull(vertices, max_vertices):
    """Drop the vertex spanning the smallest triangle until few enough remain.

    Keeping a subset of hull vertices yields a convex polygon inside the hull."""
    v = [np.asarray(p) for p in vertices]
    while len(v) > max(3, max_vertices):
        areas = []
        for i in range(len(v)):
            a, b, c = v[i - 1], v[i], v[(i + 1) % len(v)]
            areas.append(abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])))
        v.pop(int(np.argmin(areas)))
    return np.array(v)


def halfspaces(vertices):
    """Rows a, b with a'p <= b for a counter-clockwise convex polygon."""
    edges = np.roll(vertices, -1, axis=0) - vertices
    normals = np.stack([edges[:, 1], -edges[:, 0]], axis=1)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-18)
    return normals, np.einsum('ij,ij->i', normals, vertices)


class ElasticTube:
    def __init__(self, points, radii, r_min_prime):
        self.nominal = np.array(points, dtype=float)
        self.points = self.nominal.copy()
        self.radius = np.asarray(radii, dtype=float)              # environmental R
        self.rtube = np.maximum(self.radius - r_min_prime / 2, r_min_prime / 2)  # Section 2.3

    # geometry -----------------------------------------------------------
    def normals(self):
        tangent = np.gradient(self.points, axis=0)
        tangent /= np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), 1e-18)
        return np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)

    def boundaries(self):
        n = self.normals()
        return self.points + self.rtube[:, None] * n, self.points - self.rtube[:, None] * n

    def polygon(self):
        left, right = self.boundaries()
        return np.vstack([left, right[::-1]])

    def at(self, index, offset):
        """Point at waypoint index with signed lateral offset along the normal."""
        return self.points[index] + offset * self.normals()[index]

    def project_index(self, p):
        distances, t = _segment_distances(np.atleast_2d(p), self.points[:-1], self.points[1:])
        s = int(np.argmin(distances[0]))
        return s + float(t[0, s])

    def arc_lengths(self):
        return np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(self.points, axis=0), axis=1))])

    def wall_clearance(self, p):
        """(left, right) unsigned distances of agent centres to the side walls."""
        left, right = self.boundaries()
        p = np.atleast_2d(p)
        return polyline_distance(p, left), polyline_distance(p, right)

    def signed_clearance(self, p):
        """Distance to the nearer side wall; negative (depth of violation) if outside."""
        p = np.atleast_2d(p)
        left, right = self.wall_clearance(p)
        sign = np.where(inside_polygon(p, self.polygon()), 1.0, -1.0)
        return sign * np.minimum(left, right)

    def obstacle_clearance(self, center, radius):
        """Distance from an obstacle disc to the effective tube region; <0 means overlap."""
        polygon = self.polygon()
        closed = np.vstack([polygon, polygon[:1]])
        distance = polyline_distance(center, closed)[0]
        if inside_polygon(center, polygon)[0]:
            return -distance - radius
        return distance - radius

    # (28)-(30) ------------------------------------------------------------
    def deform(self, obstacles, gamma, zeta, delta_safe, alpha, window, sigma, max_step):
        previous = self.points.copy()
        force = np.zeros_like(previous)
        for center in obstacles:
            diff = previous - np.asarray(center)
            d = np.linalg.norm(diff, axis=1)
            active = (d <= delta_safe) & (d > 1e-12)
            normalized = d[active] / delta_safe
            magnitude = gamma / (delta_safe * (normalized + zeta) ** 2)   # -dU/dd for U=gamma/(d~+zeta)
            force[active] += magnitude[:, None] * diff[active] / d[active, None]
        shift = alpha * force
        norms = np.linalg.norm(shift, axis=1)
        shift *= np.minimum(1.0, max_step / np.maximum(norms, 1e-18))[:, None]
        shift[0] = shift[-1] = 0.0
        moved = previous + shift
        touched = np.flatnonzero(np.linalg.norm(shift, axis=1) > 0)
        result = moved.copy()
        # smooth the whole deformed region (pushed now or displaced earlier), so the
        # transition to the nominal part stays smooth; untouched nominal parts are kept
        deformed = np.flatnonzero((np.linalg.norm(shift, axis=1) > 0)
                                  | (np.linalg.norm(previous - self.nominal, axis=1) > 1e-9))
        touched_count = len(touched)
        touched = deformed
        if len(touched):
            weights = np.exp(-0.5 * (np.arange(-window, window + 1) / sigma) ** 2)
            n = len(moved)
            zone = np.unique(np.clip((touched[:, None] + np.arange(-window, window + 1)).ravel(), 1, n - 2))
            for i in zone:
                lo, hi = max(0, i - window), min(n, i + window + 1)
                w = weights[lo - i + window:hi - i + window]
                result[i] = (w[:, None] * moved[lo:hi]).sum(axis=0) / w.sum()
        change = result - previous                                       # temporal smoothness
        step = np.linalg.norm(change, axis=1)
        result = previous + change * np.minimum(1.0, max_step / np.maximum(step, 1e-18))[:, None]
        result[0], result[-1] = previous[0], previous[-1]
        self.points = result
        return dict(active_waypoints=int(touched_count), max_shift=float(np.linalg.norm(result - previous, axis=1).max()))

    # local tube and its convex hull (Fig. 4, (31)) -------------------------
    def local_hull(self, p, fov, max_vertices):
        """Hull of the contiguous tube piece around p whose waypoints lie within the FOV."""
        centre = int(round(self.project_index(p)))
        distance = np.linalg.norm(self.points - np.asarray(p), axis=1)
        lo = hi = centre
        while lo > 0 and distance[lo - 1] <= fov:
            lo -= 1
        while hi < len(self.points) - 1 and distance[hi + 1] <= fov:
            hi += 1
        left, right = self.boundaries()
        samples = np.vstack([left[lo:hi + 1], right[lo:hi + 1]])
        hull = simplify_hull(convex_hull(samples), max_vertices)
        return hull, (lo, hi)
