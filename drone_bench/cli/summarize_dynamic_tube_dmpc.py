"""Collect summary.json of every dynamic tube DMPC run into one comparison table.

python -m drone_bench.cli.summarize_dynamic_tube_dmpc
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'artifacts/dynamic_tube_dmpc'
COLUMNS = [('run', 'Lần chạy'), ('reached', 'Tới đích'), ('t_finish', 't_finish (s)'), ('d_min_knots', 'd_min bước (m)'),
           ('d_min_continuous', 'd_min liên tục (m)'), ('min_wall_clearance', 'Hở thành tube min (m)'),
           ('plans_leaving_tube', 'Kế hoạch ra ngoài tube'), ('min_agent_obstacle_surface', 'UAV–vật cản min (m)'),
           ('infeasible', 'QP vô nghiệm'), ('qp_solves', 'Số QP'), ('solve_mean_ms', 'Giải TB (ms)'), ('solve_max_ms', 'Giải max (ms)')]


def row(path):
    s = json.loads(path.read_text(encoding='utf-8'))
    name = path.parent.relative_to(BASE).as_posix()
    return dict(run=name, reached=f"{s['reached']}/{s['agents']}", t_finish=s['t_finish'],
                d_min_knots=s['d_min_knots'], d_min_continuous=s['d_min_continuous'],
                min_wall_clearance=s['min_wall_clearance'], plans_leaving_tube=s['plans_leaving_tube'],
                min_agent_obstacle_surface=s['min_agent_obstacle_surface'],
                infeasible=sum(v for k, v in s['qp_status'].items() if k != 'optimal'), qp_solves=s['qp_solves'],
                solve_mean_ms=1e3 * s['solve_time']['mean'], solve_max_ms=1e3 * s['solve_time']['max'],
                overrides=s.get('overrides', []))


def fmt(v):
    if v is None:
        return '—'
    return f'{v:.3f}' if isinstance(v, float) else str(v)


def main():
    rows = [row(p) for p in sorted(BASE.rglob('summary.json'))]
    (BASE / 'comparison.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    lines = ['| ' + ' | '.join(h for _, h in COLUMNS) + ' |', '|' + '---|' * len(COLUMNS)]
    lines += ['| ' + ' | '.join(fmt(r[k]) for k, _ in COLUMNS) + ' |' for r in rows]
    table = '\n'.join(lines)
    (BASE / 'comparison.md').write_text(table + '\n', encoding='utf-8')
    print(table)


if __name__ == '__main__':
    main()
