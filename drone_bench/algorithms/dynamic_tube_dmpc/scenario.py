"""Static and dynamic 2D scenarios approximating Section 4.2 / Figures 5 and 8.

The paper does not publish waypoints, obstacle sizes or paths. Geometry here is
read approximately from the figures and recorded in the configs as choices.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from .tube import ElasticTube


class MovingDisc:
    """Circular obstacle moving at constant velocity between start_time and stop_time."""

    def __init__(self, start, velocity, radius, start_time=0.0, stop_time=float('inf')):
        self.start = np.asarray(start, dtype=float)
        self.velocity = np.asarray(velocity, dtype=float)
        self.radius = float(radius)
        self.start_time, self.stop_time = float(start_time), float(stop_time)

    def position(self, t):
        moving = min(max(t, self.start_time), self.stop_time) - self.start_time
        return self.start + self.velocity * moving

    def current_velocity(self, t):
        return self.velocity.copy() if self.start_time <= t < self.stop_time else np.zeros(2)


def resample(control, spacing):
    control = np.asarray(control, dtype=float)
    chord = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(control, axis=0), axis=1))])
    spline = CubicSpline(chord, control, bc_type='natural')
    fine = spline(np.linspace(0, chord[-1], 4000))
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
    count = int(round(arc[-1] / spacing)) + 1
    targets = np.linspace(0, arc[-1], count)
    return np.stack([np.interp(targets, arc, fine[:, k]) for k in range(2)], axis=1), targets


def build(config, r_min_prime):
    tube_cfg = config['tube']
    points, arc = resample(tube_cfg['control_points'], tube_cfg['waypoint_spacing'])
    fraction = arc / arc[-1]
    profile = np.asarray(tube_cfg['radius_profile'], dtype=float)   # rows: (arc fraction, R)
    radii = np.interp(fraction, profile[:, 0], profile[:, 1])
    tube = ElasticTube(points, radii, r_min_prime)
    obstacles = [MovingDisc(o['start'], o['velocity'], o['radius'], o.get('start_time', 0.0),
                            o.get('stop_time', float('inf'))) for o in config.get('obstacles', [])]
    return tube, obstacles


def formation(tube, count, first_arc, column_spacing, offsets, reverse=False):
    """Grid of (waypoint index, lateral offset) slots; front column first."""
    arc = tube.arc_lengths()
    slots = []
    column = 0
    while len(slots) < count:
        s = first_arc + column * column_spacing
        target = arc[-1] - s if reverse else s
        index = int(np.argmin(np.abs(arc - target)))
        limit = tube.rtube[index] - 0.05
        for offset in offsets:
            if len(slots) < count and abs(offset) <= limit:
                slots.append((index, float(offset)))
        column += 1
    return slots


def assign(tube, config):
    """Start slots at the entrance, goal slots at the exit; the front-most starter
    receives the farthest goal so that swarm order is preserved."""
    f = config['formation']
    m = config['agents']
    starts = formation(tube, m, f['first_arc'], f['column_spacing'], f['offsets'])
    goals = formation(tube, m, f['first_arc'], f['column_spacing'], f['offsets'], reverse=True)
    starts_sorted = sorted(range(m), key=lambda i: (-starts[i][0], starts[i][1]))
    goals_sorted = sorted(range(m), key=lambda i: (-goals[i][0], goals[i][1]))
    goal_of = {a: goals[g] for a, g in zip(starts_sorted, goals_sorted)}
    return [starts[i] for i in range(m)], [goal_of[i] for i in range(m)]
