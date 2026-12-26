"""Runs one reader on the images of a set and writes its answers.

    python harness/run_reader.py <reader> <set> [--data data] [--models models] [--limit N] [--out my-answers]

Readers: unir, unir-gray, zxing, zbar, opencv, wechat, quirc. The rows go to <out>/<set>.csv next to the published
answers of the other readers, so `python harness/bench.py --answers <out>` scores the new run in the same table (with
--limit the total stays that of the whole set). All codes in the image are searched for, without a time limit.

zxing, zbar, opencv, unir: pip install zxing-cpp pyzbar opencv-python libscanner-unir numpy pillow
wechat: opencv-contrib-python==4.10.0.84 (the constructor differs in OpenCV 5) and four model files in --models from
        github.com/WeChatCV/opencv_3rdparty, branch wechat_qrcode
quirc:  build harness/quirc_wrap.c (the command is in the file) and put the library into harness/
unir:   the published answers come from its command line program (README, "How to reproduce"); add its output with
        --batch-output <file.tsv>. Through the Python package the JPEG files are decoded by Pillow instead of unir's
        own loader, so a few borderline codes differ.
To add a reader, add a function gray -> [text] to load().
"""
import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from codes import public  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ISOLATED = {'zbar', 'opencv', 'quirc'}   # a few images crash them: they run in a child process that is restarted


def text(b):
    try:
        return b.decode('utf-8')
    except UnicodeDecodeError:
        return 'hex:' + b.hex()


def load(name, models):
    if name in ('unir', 'unir-gray'):
        import unir as U
        s = U.Settings.multi(0)
        s.symbologies = U.Symbology.QR
        s.budget_ms = 0.0
        s.timeout_ms = 0.0
        s.use_net = True
        sc = U.Scanner(s)
        if not sc.net_ready:
            raise SystemExit('unir: the scout network is not loaded')
        fmt = U.PixelFormat.GRAY8 if name == 'unir-gray' else U.PixelFormat.RGB8
        return lambda a: [c.text.decode('utf-8', 'replace') for c in
                          sc.scan(U.ImageView(a, a.shape[1], a.shape[0], a.strides[0], fmt)).codes]
    if name == 'zxing':
        import zxingcpp as z
        return lambda g: [r.text for b in (z.Binarizer.LocalAverage, z.Binarizer.GlobalHistogram)
                          for r in z.read_barcodes(g, formats=z.BarcodeFormat.QRCode, binarizer=b,
                                                   text_mode=z.TextMode.Plain)]
    if name == 'zbar':
        from pyzbar import pyzbar
        return lambda g: [text(r.data) for x in (g, 255 - g)
                          for r in pyzbar.decode(x, symbols=[pyzbar.ZBarSymbol.QRCODE])]
    if name == 'opencv':
        import cv2
        cv2.setNumThreads(1)
        det = cv2.QRCodeDetector()

        def opencv(g):
            try:
                ok, texts, _, _ = det.detectAndDecodeMulti(g)
            except cv2.error:
                return []
            return [t for t in (texts or ()) if ok and t]
        return opencv
    if name == 'wechat':
        import cv2
        cv2.setNumThreads(1)
        m = Path(models)
        wc = cv2.wechat_qrcode_WeChatQRCode(*(str(m / f) for f in ('detect.prototxt', 'detect.caffemodel',
                                                                   'sr.prototxt', 'sr.caffemodel')))

        def wechat(g):
            try:
                return [t for t in wc.detectAndDecode(g)[0] if t]
            except UnicodeDecodeError:   # read, but the text is not UTF-8: the binding does not return it
                return []
        return wechat
    if name == 'quirc':
        import ctypes
        lib = ctypes.CDLL(str(Path(__file__).resolve().parent /
                              ('quirc_wrap.dll' if sys.platform == 'win32' else 'quirc_wrap.so')))
        lib.qw_decode.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        cap = 1 << 20
        buf = ctypes.create_string_buffer(cap)

        def quirc(g):
            out = []
            for x in (g, 255 - g):
                n, pos = lib.qw_decode(x.tobytes(), x.shape[1], x.shape[0], buf, cap), 0
                raw = buf.raw
                for _ in range(max(n, 0)):
                    k = int.from_bytes(raw[pos:pos + 4], 'little')
                    out.append(text(raw[pos + 4:pos + 4 + k]))
                    pos += 4 + k
            return out
        return quirc
    raise SystemExit(f'unknown reader: {name}')


def read(fn, name, path):
    im = ImageOps.exif_transpose(Image.open(path)).convert('RGB' if name == 'unir' else 'L')
    return sorted({public(c) for c in fn(np.ascontiguousarray(np.asarray(im, dtype=np.uint8)))})


def from_batch(path, files):
    """Output of `unir --batch`: path, status, ms, text, symbology, corners, one line per code."""
    out = {f: set() for f in files}
    with open(path, encoding='utf-8', errors='replace', newline='\n') as f:
        for line in f:
            c = line.rstrip('\n').split('\t')
            n = c[0].replace('\\', '/').split('/')[-1]
            if len(c) > 3 and c[3] and n in out:
                out[n].add(public(c[3]))
    return lambda p: sorted(out[Path(p).name])


def worker(name, models):
    fn = load(name, models)
    for line in sys.stdin:
        print(json.dumps(read(fn, name, line.rstrip('\r\n'))), flush=True)


class Child:
    def __init__(self, name, models):
        self.cmd, self.p = [sys.executable, str(Path(__file__).resolve()), name, '-', '--models', models, '--worker'], None

    def __call__(self, path):
        if self.p is None or self.p.poll() is not None:
            self.p = subprocess.Popen(self.cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding='utf-8')
        self.p.stdin.write(f'{path}\n')
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if line:
            return json.loads(line)
        self.p.wait()
        if not getattr(self, 'ok', False):
            raise SystemExit('the reader does not start: see the error above')
        return []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('reader')
    ap.add_argument('set')
    ap.add_argument('--data', default=str(ROOT / 'data'))
    ap.add_argument('--models', default=str(ROOT / 'models'))
    ap.add_argument('--out', default=str(ROOT / 'my-answers'))
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--batch-output', help='take the answers from this output of `unir --batch`')
    ap.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.worker:
        return worker(a.reader, a.models)
    with open(ROOT / 'lists' / f'{a.set}.csv', encoding='utf-8', newline='') as f:
        files = [r['file'] for r in csv.DictReader(f, delimiter=';')]
    files = [f for f in files if (Path(a.data) / a.set / f).exists()][:a.limit or None]
    if not files:
        raise SystemExit(f'no images in {Path(a.data) / a.set}: see harness/fetch_images.py')
    if a.batch_output:
        run = from_batch(a.batch_output, files)
    elif a.reader in ISOLATED:
        run = Child(a.reader, a.models)
    else:
        fn = load(a.reader, a.models)
        run = lambda p: read(fn, a.reader, p)   # noqa: E731
    new = []
    for i, f in enumerate(files, 1):
        new += [[f, a.reader, c] for c in run(Path(a.data) / a.set / f)]
        if isinstance(run, Child):
            run.ok = True
        if i % 200 == 0:
            print(f'{i}/{len(files)}', flush=True)
    out = Path(a.out) / f'{a.set}.csv'
    base = out if out.exists() else ROOT / 'results' / 'answers' / f'{a.set}.csv'
    with open(base, encoding='utf-8', newline='') as f:
        rows = [r for r in csv.reader(f, delimiter=';')][1:]
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter=';', lineterminator='\n')
        w.writerow(['file', 'reader', 'code'])
        w.writerows([r for r in rows if r[1] != a.reader] + new)
    print(f'{a.reader} {a.set}: {len(files)} images, {len({r[0] for r in new})} read, {len(new)} codes -> {out}')


if __name__ == '__main__':
    main()
