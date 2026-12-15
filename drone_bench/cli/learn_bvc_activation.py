"""Exploratory: learned BVC activation for the dynamic tube DMPC adaptation (Dai et al.).

Replaces the risk-activation rule (26) by a logistic model that may only activate a pair
EARLIER than (26) (the paper rule stays as a floor); QP, tube and braking are unchanged.

    python -X utf8 -m drone_bench.cli.learn_bvc_activation            # collect, train, evaluate
    python -X utf8 -m drone_bench.cli.learn_bvc_activation --stage eval  # reuse model.json

Small, exploratory protocol (few hours budget): 2 training variants x 3 data policies,
2 held-out test variants x 5 policies. Not a full evaluation.
"""
import argparse
import copy
import hashlib
import json
import platform
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from ..algorithms.dynamic_tube_dmpc.dmpc import FEATURES
from ..algorithms.dynamic_tube_dmpc.simulation import run

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'configs/experiments/dynamic_tube_dmpc_dynamic.json'
OUT = ROOT / 'artifacts/dynamic_tube_dmpc/learned_activation'
WINDOW = 5            # label window: next 5 steps = 1 s
NEAR_INFEASIBLE = 0.6  # an infeasible QP is attributed to pair (i, j) if they are this close

POLICIES = {
    'risk': dict(activation='risk', risk_margin=0.0),          # paper rule (26)
    'margin_0.1': dict(activation='risk', risk_margin=0.1),
    'margin_0.2': dict(activation='risk', risk_margin=0.2),
    'always': dict(activation='always'),
}
DATA_POLICIES = ['risk', 'margin_0.2', 'always']
EVAL_POLICIES = ['risk', 'margin_0.1', 'margin_0.2', 'always', 'learned']


def variant(name):
    """Scenario variants. Training: obstacles shifted along x. Test: paper scenario, faster obstacles."""
    config = json.loads(BASE.read_text(encoding='utf-8'))
    obstacles = config['scenario']['obstacles']
    if name in ('train_shift-1', 'train_shift+1'):
        dx = -1.0 if name.endswith('-1') else 1.0
        for o in obstacles:
            o['start'][0] += dx
    elif name == 'test_fast':
        # same start and stop positions as the paper scenario, speed 0.3 -> 0.4 m/s
        for o in obstacles:
            travel = abs(o['velocity'][1]) * o['stop_time']
            o['velocity'][1] = 0.4 * np.sign(o['velocity'][1])
            o['stop_time'] = round(travel / 0.4, 3)
    elif name != 'test_paper':
        raise ValueError(name)
    return config


def job(args):
    scenario, policy, model, log = args
    config = variant(scenario)
    if policy == 'learned':
        config['dmpc'].update(activation='learned', risk_margin=0.0, learned_model=model)
    else:
        config['dmpc'].update(POLICIES[policy])
    config['dmpc']['log_pairs'] = log
    started = time.perf_counter()
    result = run(copy.deepcopy(config), record_every=10 ** 6)
    s = result['summary']
    s.update(scenario=scenario, policy=policy, run_seconds=time.perf_counter() - started)
    return scenario, policy, config, s, result['pairs'] if log else None


def labels(pairs, r_prime):
    """Per logged (step, i, j): trouble = pair closer than r' or i's QP infeasible near j within WINDOW steps."""
    rows = []
    n = len(pairs)
    pos = [np.asarray(p['positions']) for p in pairs]
    for s, record in enumerate(pairs):
        for i, j, f, active, _ in record['pairs']:
            trouble = False
            for q in range(s, min(n, s + WINDOW)):
                d = np.linalg.norm(pos[q][i] - pos[q][j])
                if d < r_prime:
                    trouble = True
                    break
                if q + 1 < n and pairs[q + 1]['statuses'][i] != 'optimal' and d < NEAR_INFEASIBLE:
                    trouble = True
                    break
            rows.append((record['t'], i, j, *f, float(active), float(trouble)))
    return np.array(rows)


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=float), encoding='utf-8')


def collect(workers):
    tasks = [(sc, pol, None, True) for sc in ('train_shift-1', 'train_shift+1') for pol in DATA_POLICIES]
    data = {}
    with Pool(min(workers, len(tasks))) as pool:
        for scenario, policy, config, summary, pairs in pool.imap_unordered(job, tasks):
            name = f'{scenario}__{policy}'
            write(OUT / 'collect' / name / 'summary.json', summary)
            write(OUT / 'collect' / name / 'resolved_config.json', config)
            data[name] = labels(pairs, config['dmpc']['r_min_prime'])
            print(f'collected {name}: {len(data[name])} pair-steps, trouble {data[name][:, -1].mean():.3f}', flush=True)
    names = sorted(data)
    np.savez_compressed(OUT / 'dataset.npz', columns=np.array(['t', 'i', 'j', *FEATURES, 'active', 'trouble']),
                        runs=np.array(names), **{n: data[n] for n in names})
    return data


def train(data):
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    nf = len(FEATURES)
    split = lambda key: np.vstack([v for k, v in data.items() if k.startswith(key)])
    fit, val = split('train_shift-1'), split('train_shift+1')
    X = lambda a: a[:, 3:3 + nf]
    mean, scale = X(fit).mean(0), X(fit).std(0) + 1e-9
    clf = LogisticRegression(class_weight='balanced', max_iter=2000).fit((X(fit) - mean) / scale, fit[:, -1])
    p_val = clf.predict_proba((X(val) - mean) / scale)[:, 1]
    y_val = val[:, -1]
    auc = roc_auc_score(y_val, p_val)
    # Threshold on the validation variant only: smallest score that still recalls >= 90 % of troubles.
    order = np.sort(p_val[y_val == 1])
    threshold = float(order[int(0.1 * len(order))]) if len(order) else 0.5
    flagged = p_val >= threshold
    stats = dict(auc_validation=auc, threshold=threshold, recall=float(flagged[y_val == 1].mean()),
                 flag_rate=float(flagged.mean()), trouble_rate_fit=float(fit[:, -1].mean()),
                 trouble_rate_val=float(y_val.mean()), n_fit=len(fit), n_val=len(val))
    # Refit on both training variants with the chosen threshold kept.
    both = np.vstack([fit, val])
    mean, scale = X(both).mean(0), X(both).std(0) + 1e-9
    clf = LogisticRegression(class_weight='balanced', max_iter=2000).fit((X(both) - mean) / scale, both[:, -1])
    model = dict(features=list(FEATURES), mean=mean.tolist(), scale=scale.tolist(), coef=clf.coef_[0].tolist(),
                 intercept=float(clf.intercept_[0]), threshold=threshold, window_steps=WINDOW,
                 trained_on=sorted(data), validation=stats)
    write(OUT / 'model.json', model)
    print('model:', json.dumps(stats, default=float), flush=True)
    print('coef:', dict(zip(FEATURES, np.round(clf.coef_[0], 3))), flush=True)
    return model


def evaluate(model, workers):
    tasks = [(sc, pol, model, False) for sc in ('test_paper', 'test_fast') for pol in EVAL_POLICIES]
    rows = []
    with Pool(min(workers, len(tasks))) as pool:
        for scenario, policy, config, summary, _ in pool.imap_unordered(job, tasks):
            write(OUT / 'eval' / f'{scenario}__{policy}' / 'summary.json', summary)
            write(OUT / 'eval' / f'{scenario}__{policy}' / 'resolved_config.json', config)
            rows.append(summary)
            print(f'eval {scenario} {policy}: {summary["reached"]}/{summary["agents"]} d_min {summary["d_min_knots"]:.3f}', flush=True)
    rows.sort(key=lambda r: (r['scenario'], EVAL_POLICIES.index(r['policy'])))
    fmt = lambda v, n=3: '—' if v is None else f'{v:.{n}f}'
    lines = ['| Kịch bản | Luật bật BVC | Tới đích | t_finish (s) | d_min (m) | QP vô nghiệm / tổng | '
             'Hở thành tube min (m) | Kế hoạch ra ngoài tube | UAV–vật cản min (m) |',
             '|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        lines.append(f"| {r['scenario']} | {r['policy']} | {r['reached']}/{r['agents']} | {fmt(r['t_finish'], 1)} | "
                     f"{fmt(r['d_min_knots'])} | {r['qp_status'].get('infeasible', 0)} / {r['qp_solves']} | "
                     f"{fmt(r['min_wall_clearance'])} | {r['plans_leaving_tube']} | {fmt(r['min_agent_obstacle_surface'])} |")
    (OUT / 'comparison.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    write(OUT / 'results.json', rows)
    print('\n'.join(lines))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--stage', choices=['all', 'eval'], default='all')
    parser.add_argument('--workers', type=int, default=10)
    args = parser.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    sources = ['drone_bench/algorithms/dynamic_tube_dmpc/dmpc.py', 'drone_bench/algorithms/dynamic_tube_dmpc/simulation.py',
               'drone_bench/cli/learn_bvc_activation.py', 'configs/experiments/dynamic_tube_dmpc_dynamic.json']
    write(OUT / 'provenance.json', dict(sources={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sources},
                                        platform=platform.platform(), python=sys.version.split()[0],
                                        window_steps=WINDOW, near_infeasible=NEAR_INFEASIBLE))
    if args.stage == 'all':
        model = train(collect(args.workers))
    else:
        model = json.loads((OUT / 'model.json').read_text(encoding='utf-8'))
    evaluate(model, args.workers)


if __name__ == '__main__':
    main()
