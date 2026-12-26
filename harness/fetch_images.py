"""Collects the images of a set into data/<set>/.

    python harness/fetch_images.py commons   [--limit N]        downloads from Wikimedia Commons
    python harness/fetch_images.py zxing-cpp [--limit N]        downloads from the zxing-cpp repository
    python harness/fetch_images.py boofcv      --src <folder>   the folder with qrcodes_v4/ unpacked
    python harness/fetch_images.py ub-surfaces --src <folder>   the folder with qr_codes_in_surfaces/ unpacked

As in our run, images are turned upright by EXIF and those larger than 1920 px are scaled down to 1920 px (JPEG 95).
Images already present are skipped. lists/<set>.csv gives the size and SHA-256 of our copies: a scaler of another
version gives other bytes, so compare the size first.
"""
import argparse
import csv
import io
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
UA = 'qr-benchmark/1.0 (+https://github.com/libscanner/qr-benchmark)'
SIDE = 1920


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r:
        return r.read()


def source_bytes(s, source, src):
    if s == 'commons':
        name = urllib.parse.unquote(source.split('/wiki/File%3A')[-1].split('/wiki/File:')[-1])
        url = 'https://commons.wikimedia.org/wiki/Special:FilePath/' + urllib.parse.quote(name)
        try:
            return get(f'{url}?width={SIDE}')
        except urllib.error.HTTPError:      # smaller than 1920 px: the original
            return get(url)
    if s == 'zxing-cpp':
        return get(source.replace('github.com', 'raw.githubusercontent.com').replace('/blob/', '/').replace('#', '%23'))
    return (Path(src) / source).read_bytes()


def save(raw, out):
    im = Image.open(io.BytesIO(raw))
    same = (im.format == 'JPEG') == (out.suffix.lower() in ('.jpg', '.jpeg')) and max(im.size) <= SIDE \
        and im.getexif().get(0x0112, 1) == 1
    if same:
        out.write_bytes(raw)
        return
    im = ImageOps.exif_transpose(im)
    if max(im.size) > SIDE:
        im.thumbnail((SIDE, SIDE), Image.LANCZOS)
    im.convert('RGB').save(out, **({'quality': 95} if out.suffix.lower() == '.jpg' else {}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('set', choices=['commons', 'zxing-cpp', 'boofcv', 'ub-surfaces'])
    ap.add_argument('--src')
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    if a.set in ('boofcv', 'ub-surfaces') and not a.src:
        ap.error('--src is needed for this set')
    d = ROOT / 'data' / a.set
    d.mkdir(parents=True, exist_ok=True)
    with open(ROOT / 'lists' / f'{a.set}.csv', encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f, delimiter=';'))[:a.limit or None]
    ok = bad = other = 0
    for r in rows:
        out = d / r['file']
        if not out.exists():
            try:
                save(source_bytes(a.set, r['source'], a.src), out)
            except Exception as e:   # noqa: BLE001 — one missing image must not stop the rest
                print(f'{r["file"]}: {e}')
                bad += 1
                continue
            if a.src is None:
                time.sleep(1)
        ok += 1
        with Image.open(out) as im:
            other += im.size != (int(r['width']), int(r['height']))
    print(f'{a.set}: {ok} images, {bad} failed, {other} of another size than ours')


if __name__ == '__main__':
    main()
