"""Figures for the dynamic-scenario guide, drawn from a run's replay.json/steps.json.

python -m drone_bench.cli.plot_dynamic_tube_dmpc            (needs matplotlib)
"""
import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def walls(c, r):
    t = np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([-t[:, 1], t[:, 0]], axis=1)
    return c + r[:, None] * n, c - r[:, None] * n


def centrelines(frames, nominal):
    out, cur = [], nominal
    for f in frames:
        if f['centreline']:
            cur = f['centreline']
        out.append(np.array(cur))
    return out


def frame_at(frames, t):
    return min(range(len(frames)), key=lambda i: abs(frames[i]['t'] - t))


def draw(ax, k, frames, cls, g, cfg, hulls=True, labels=None, delta=False):
    import matplotlib.pyplot as plt
    f, c, r = frames[k], cls[k], np.array(g['rtube'])
    nominal = np.array(g['nominal'])
    ax.plot(nominal[:, 0], nominal[:, 1], ':', c='gray', lw=1)
    ax.plot(c[:, 0], c[:, 1], 'k-', lw=1)
    for b in walls(c, r):
        ax.plot(b[:, 0], b[:, 1], 'r-', lw=1.2)
    for o, rad in zip(f['obstacles'], g['obstacle_radius']):
        ax.add_patch(plt.Circle(o, rad, color='salmon'))
        if delta:
            ax.add_patch(plt.Circle(o, cfg['deformation']['delta_safe'], fill=False, ls='--', color='salmon'))
    if hulls:
        for h in f['hulls'].values():
            h = np.array(h + h[:1])
            ax.plot(h[:, 0], h[:, 1], 'g-', lw=1)
    a = np.array(f['agents'])
    ax.scatter(a[:, 0], a[:, 1], s=10, c='b', zorder=3)
    for p in a:
        ax.add_patch(plt.Circle(p, cfg['dmpc']['r_min_prime'] / 2, fill=False, color='b', lw=0.5))
    for i in labels or []:
        ax.annotate(str(i), a[i], xytext=(4, 4), textcoords='offset points', fontsize=8, color='b')
    ax.set_aspect('equal')
    ax.grid(alpha=0.3)
    ax.set_title(f"t = {f['t']:.1f} s", fontsize=10)


def main(argv=None):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', default=str(ROOT / 'artifacts/dynamic_tube_dmpc/dynamic'))
    parser.add_argument('--output', default=str(ROOT / 'docs/experiments/dynamic_tube_dmpc/figures'))
    args = parser.parse_args(argv)
    run, out = Path(args.run), Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    replay = json.loads((run / 'replay.json').read_text(encoding='utf-8'))
    steps = json.loads((run / 'steps.json').read_text(encoding='utf-8'))
    cfg = json.loads((run / 'resolved_config.json').read_text(encoding='utf-8'))
    frames, g = replay['frames'], replay['geometry']
    cls = centrelines(frames, g['nominal'])

    # 1. scenario at the start, with obstacle paths
    fig, ax = plt.subplots(figsize=(10, 4.2))
    draw(ax, 0, frames, cls, g, cfg, hulls=False, delta=True)
    for o in cfg['scenario']['obstacles']:
        s, v = np.array(o['start']), np.array(o['velocity'])
        e = s + v * (o['stop_time'] - o['start_time'])
        ax.annotate('', e, s, arrowprops=dict(arrowstyle='->', color='firebrick'))
        ax.plot(*e, 'x', c='firebrick')
    ax.set_title('Ca động lúc bắt đầu: 12 UAV ở đầu tube, 2 vật cản sẽ đi vào (mũi tên: đường đi, x: điểm dừng; '
                 'nét đứt: vùng ảnh hưởng δ_safe)', fontsize=10)
    fig.tight_layout(); fig.savefig(out / 'dyn_1_scenario.png', dpi=90); plt.close(fig)

    # 2. sequence of snapshots
    times = [5, 10, 14, 25, 40]
    fig, axes = plt.subplots(len(times), 1, figsize=(10, 3.3 * len(times)))
    for ax, t in zip(axes, times):
        draw(ax, frame_at(frames, t), frames, cls, g, cfg, labels=[6, 9])
    fig.tight_layout(); fig.savefig(out / 'dyn_2_sequence.png', dpi=80); plt.close(fig)

    # 3. deformation zoom around obstacle 1
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6))
    for ax, t in zip(axes, [2, 8, 14]):
        draw(ax, frame_at(frames, t), frames, cls, g, cfg, hulls=False, delta=True)
        ax.set_xlim(3, 13); ax.set_ylim(-5.5, 4)
    fig.suptitle('Tube bị đẩy khỏi vật cản 1 (nét đứt đỏ nhạt: vùng ảnh hưởng δ_safe; chấm xám: tube danh định)', fontsize=10)
    fig.tight_layout(); fig.savefig(out / 'dyn_3_deformation.png', dpi=90); plt.close(fig)

    # 4. local convex hull
    k = frame_at(frames, 10)
    fig, ax = plt.subplots(figsize=(8, 5))
    draw(ax, k, frames, cls, g, cfg, labels=list(map(int, frames[k]['hulls'].keys())))
    ax.set_xlim(4, 13); ax.set_ylim(-4.5, 1.5)
    ax.set_title('Bao lồi cục bộ (xanh lá) của 2 UAV được chọn, t = %.1f s' % frames[k]['t'], fontsize=10)
    fig.tight_layout(); fig.savefig(out / 'dyn_4_hull.png', dpi=90); plt.close(fig)

    # 5. min distance and failed QPs over time
    st = steps['steps']
    t = [s['t'] for s in st]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.5), sharex=True)
    a1.plot(t, [s['d_min'] for s in st], lw=1)
    a1.axhline(cfg['dmpc']['r_min_prime'], color='r', ls='--', label="ngưỡng r'_min = 0.4 m")
    a1.set_ylabel('d_min giữa UAV (m)'); a1.legend(); a1.grid(alpha=0.3)
    a2.plot(t, [sum(x != 'optimal' for x in s['statuses']) for s in st], lw=1, c='darkorange')
    a2.set_ylabel('Số QP vô nghiệm / bước'); a2.set_xlabel('thời gian (s)'); a2.grid(alpha=0.3)
    a1.set_xlim(0, 60)
    fig.tight_layout(); fig.savefig(out / 'dyn_5_dmin.png', dpi=90); plt.close(fig)

    # 6. stuck pair: at 14 s and at the end
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    for ax, kk in zip(axes, [frame_at(frames, 14), len(frames) - 1]):
        draw(ax, kk, frames, cls, g, cfg, hulls=False, labels=[6, 9])
        ax.set_xlim(0, 7); ax.set_ylim(-3.5, 1.5)
    fig.suptitle('Cặp UAV 6 và 9 kẹt gần đầu tube; tube tiếp tục trượt và bỏ chúng lại bên ngoài', fontsize=10)
    fig.tight_layout(); fig.savefig(out / 'dyn_6_stuck.png', dpi=90); plt.close(fig)
    print('figures in', out)


if __name__ == '__main__':
    main()
