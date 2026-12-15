"""Run the 2D dynamic tube DMPC adaptation (Dai et al., Drones 2026) and export results.

python -m drone_bench.cli.run_dynamic_tube_dmpc --scenario static
python -m drone_bench.cli.run_dynamic_tube_dmpc --scenario dynamic --set dmpc.activation=always --output artifacts/x
"""
import argparse
import copy
import hashlib
import json
import platform
import sys
from pathlib import Path

from ..algorithms.dynamic_tube_dmpc.simulation import run
from ..visualization.dynamic_tube_dmpc_report import render

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ['drone_bench/algorithms/dynamic_tube_dmpc/' + n for n in
           ('dmpc.py', 'prediction.py', 'qp.py', 'scenario.py', 'simulation.py', 'tube.py')] + [
           'drone_bench/visualization/dynamic_tube_dmpc_report.py', 'drone_bench/cli/run_dynamic_tube_dmpc.py']


def apply_override(config, text):
    path, value = text.split('=', 1)
    keys = path.split('.')
    node = config
    for k in keys[:-1]:
        node = node.setdefault(k, {})
    try:
        node[keys[-1]] = json.loads(value)
    except json.JSONDecodeError:
        node[keys[-1]] = value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--scenario', choices=['static', 'dynamic'], default='static')
    parser.add_argument('--config', help='config file (default: configs/experiments/dynamic_tube_dmpc_<scenario>.json)')
    parser.add_argument('--set', action='append', default=[], help='override, e.g. dmpc.activation=always')
    parser.add_argument('--output', help='output directory (default: artifacts/dynamic_tube_dmpc/<scenario>)')
    args = parser.parse_args(argv)
    config_path = Path(args.config or ROOT / f'configs/experiments/dynamic_tube_dmpc_{args.scenario}.json')
    config = json.loads(config_path.read_text(encoding='utf-8'))
    for text in args.set:
        apply_override(config, text)
    output = Path(args.output or ROOT / f'artifacts/dynamic_tube_dmpc/{args.scenario}')
    output.mkdir(parents=True, exist_ok=True)

    def progress(t, reached, total):
        if abs(t / 5 - round(t / 5)) < 1e-9:
            print(f'  t={t:6.1f} s  reached {reached}/{total}', flush=True)
    result = run(copy.deepcopy(config), progress=progress)
    summary = dict(result['summary'], scenario=args.scenario, config=str(config_path.relative_to(ROOT)),
                   overrides=args.set, platform=platform.platform(), python=sys.version.split()[0],
                   processor=platform.processor())
    write = lambda name, obj: (output / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding='utf-8')
    write('resolved_config.json', config)
    write('summary.json', summary)
    write('steps.json', dict(steps=result['steps'], reached=result['reached']))
    (output / 'replay.json').write_text(json.dumps(dict(frames=result['frames'], geometry=result['geometry']),
                                                   separators=(',', ':')), encoding='utf-8')
    write('source_hashes.json', {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES + [str(config_path.relative_to(ROOT)).replace('\\', '/')]})
    title = f'Dynamic Tube DMPC (adaptation 2D) — ca {"tĩnh" if args.scenario == "static" else "động"}'
    (output / 'report.html').write_text(render(result, config, args.scenario, title), encoding='utf-8')
    s = result['summary']
    print(json.dumps({k: s[k] for k in ('completed', 'reached', 't_finish', 'd_min_knots', 'd_min_continuous',
                                        'min_wall_clearance', 'min_agent_obstacle_surface', 'qp_status', 'fallbacks')}, indent=1))
    print('report:', output / 'report.html')
    return 0 if s['completed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
