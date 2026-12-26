"""Time report from results/speed/times.csv:  python harness/speed.py

Columns: group;image;reader;budget_ms;ms;correct — the best of three rounds, one call for one code. budget_ms is the
time limit unir was given (0 — none); the other readers have no such setting, so for them a code counts as read within
N ms if the call took no longer than N ms and the answer is correct. For unir it is the run with that limit."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

GROUPS = {'clear': 'clear — unir, zxing-cpp, ZBar and WeChat read it', 'medium': 'medium — unir and some of the others',
          'hard': 'hard — only unir', 'rivals': 'others read it, unir does not', 'nobody': 'nobody reads it',
          'nocode': 'no QR code in the image'}
NAMES = {'unir': 'unir', 'zxing': 'zxing-cpp', 'wechat': 'WeChat', 'zbar': 'ZBar'}
LIMITS = [60, 100, 500]


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def main():
    t = defaultdict(list)
    p = Path(__file__).resolve().parent.parent / 'results' / 'speed' / 'times.csv'
    with open(p, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f, delimiter=';'):
            t[r['group'], r['reader'], int(r['budget_ms'])].append((float(r['ms']), r['correct'] == '1'))
    head = '| group (images) | ' + ' | '.join(NAMES.values()) + ' |\n|---|' + '---:|' * len(NAMES)
    print('Median / 90th percentile without a limit, ms\n\n' + head)
    for g, title in GROUPS.items():
        v = {n: [m for m, _ in t[g, n, 0]] for n in NAMES}
        print(f'| {title} ({len(v["unir"])}) | ' + ' | '.join(f'{pct(v[n], .5):.0f} / {pct(v[n], .9):.0f}'
                                                             for n in NAMES) + ' |')
    print('\nRead correctly within 60 / 100 / 500 ms\n\n' + head)
    for g in list(GROUPS)[:4]:
        cells = []
        for n in NAMES:
            cells.append(' / '.join(str(sum(ok and ms <= b for ms, ok in t[g, n, b if n == 'unir' else 0]))
                                    for b in LIMITS))
        print(f'| {GROUPS[g]} ({len(t[g, "unir", 0])}) | ' + ' | '.join(cells) + ' |')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
