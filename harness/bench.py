"""Accuracy: answers of the readers against the truth.

    python harness/bench.py [--answers results/answers] [--md]

Reads truth/<set>.csv (file;code), truth/<set>-counts.csv (file;codes, if the authors counted the codes) and
<answers>/<set>.csv (file;reader;code). A set's total is the number of codes in the images: the authors' count or the
number of truth codes, whichever is larger. A code counts as read if it is in the truth of that image. "Foreign" codes
are not in the truth: confirmed ones were returned by another reader too, lone ones only by this reader (candidates
for false reads). To score your own reader, append its rows to a copy of the answers (harness/run_reader.py does it).
"""
import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETS = ['boofcv', 'ub-surfaces', 'commons', 'zxing-cpp']
ORDER = ['unir', 'unir-gray', 'zxing', 'wechat', 'zbar', 'opencv', 'quirc']
NAMES = {'unir': 'unir', 'unir-gray': 'unir (greyscale)', 'zxing': 'zxing-cpp', 'wechat': 'WeChat', 'zbar': 'ZBar',
         'opencv': 'OpenCV', 'quirc': 'quirc'}


def rows(p):
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


def score(s, answers):
    files = [r['file'] for r in rows(ROOT / 'lists' / f'{s}.csv')]
    truth = defaultdict(set)
    for r in rows(ROOT / 'truth' / f'{s}.csv'):
        truth[r['file']].add(r['code'])
    cp = ROOT / 'truth' / f'{s}-counts.csv'
    counts = {r['file']: int(r['codes']) for r in rows(cp)} if cp.exists() else {}
    got = defaultdict(lambda: defaultdict(set))
    for r in rows(Path(answers) / f'{s}.csv'):
        got[r['reader']][r['file']].add(r['code'])
    total = sum(max(counts.get(f, 0), len(truth[f])) for f in files)
    res = {}
    for n in sorted(got, key=lambda x: (ORDER.index(x) if x in ORDER else 99, x)):
        read = conf = lone = 0
        others = [m for m in got if m.split('-')[0] != n.split('-')[0]]   # unir in colour and in grey is one reader
        for f in files:
            mine = got[n][f]
            read += len(mine & truth[f])
            for c in mine - truth[f]:
                if any(c in got[m][f] for m in others):
                    conf += 1
                else:
                    lone += 1
        res[n] = (read, conf, lone)
    return len(files), total, res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--answers', default=str(ROOT / 'results' / 'answers'))
    a = ap.parse_args()
    sets = [s for s in SETS if (Path(a.answers) / f'{s}.csv').exists()]
    table = {s: score(s, a.answers) for s in sets}
    readers = list(dict.fromkeys(n for s in sets for n in table[s][2]))
    print('| set | images | codes | ' + ' | '.join(NAMES.get(n, n) for n in readers) + ' |')
    print('|---|---:|---:|' + '---:|' * len(readers))
    for s in sets:
        nf, total, res = table[s]
        print(f'| {s} | {nf} | {total} | ' + ' | '.join(
            f'{res[n][0]} ({100 * res[n][0] / total:.1f} %)' if n in res else '—' for n in readers) + ' |')
    print('\nForeign codes, confirmed by another reader / lone:\n')
    print('| set | ' + ' | '.join(NAMES.get(n, n) for n in readers) + ' |')
    print('|---|' + '---:|' * len(readers))
    for s in sets:
        res = table[s][2]
        print(f'| {s} | ' + ' | '.join(f'{res[n][1]} / {res[n][2]}' if n in res else '—' for n in readers) + ' |')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
