# QR code readers on public photo sets

[Русская версия](README.ru.md)

An open comparison of six QR code readers on real photographs: 5760 codes in 4892 images from four public sets. The
truth of every image, the answers of every reader for every image and the programs are here, so every number below can
be checked, and your own reader can be added to the table.

| reader | version |
|---|---|
| **unir** — [Universal Reader](https://github.com/libscanner/universal-reader) (ours, commercial, with a trial month) | 1.2.27, scout network on (`--net on`) |
| [zxing-cpp](https://github.com/zxing-cpp/zxing-cpp) | 3.1.1 (Python binding) |
| WeChat QR detector (a neural network with super-resolution) | opencv-contrib 4.10 |
| [ZBar](https://github.com/mchehab/zbar) | via pyzbar 0.1.9 |
| [OpenCV](https://opencv.org) `QRCodeDetector` | 5 |
| [quirc](https://github.com/dlbeer/quirc) | through `harness/quirc_wrap.c` |

Commercial SDKs are not included: the licence terms of most of them prohibit publishing benchmark results without the
vendor's consent.

## Accuracy

Codes read; all codes in the image are searched for, no time limit:

| set | codes | **unir** | zxing-cpp | WeChat | ZBar | OpenCV | quirc |
|---|---:|---:|---:|---:|---:|---:|---:|
| BoofCV | 1443 | **933 (64.7 %)** | 824 (57.1 %) | 658 (45.6 %) | 486 (33.7 %) | 448 (31.0 %) | 415 (28.8 %) |
| Barcelona, curved surfaces | 92 | **82 (89.1 %)** | 71 (77.2 %) | 33 (35.9 %) | 33 (35.9 %) | 22 (23.9 %) | 13 (14.1 %) |
| Wikimedia Commons | 4151 | **3953 (95.2 %)** | 3552 (85.6 %) | 2941 (70.9 %) | 2471 (59.5 %) | 1525 (36.7 %) | 1232 (29.7 %) |
| zxing-cpp test images | 74 | **70 (94.6 %)** | 65 (87.8 %) | 56 (75.7 %) | 54 (73.0 %) | 26 (35.1 %) | 26 (35.1 %) |
| lone foreign codes * | | 10 | 0 | 1 | 35 | 2 | 3 |

\* Returned by one reader only and absent from the truth: candidates for false reads. The full table is
[results/summary.md](results/summary.md).

unir gets the image in colour here; from the greyscale image it reads 936, 82, 3968 and 70. The other readers get the
greyscale image, which is what they work with. On 4231 images without a QR code none of the six readers returned
anything (788 backgrounds of the DEAL KAIST set, 200 synthetic traps and 3243 frames of production cameras, which we
cannot publish).

## Time

Commons and BoofCV images are grouped by who reads them, up to 150 random images per group. One call for one code, the
greyscale image already in memory, one core of a laptop, the best of three rounds. Read correctly within 60 / 100 / 500 ms:

| group (images) | unir | zxing-cpp | WeChat | ZBar |
|---|---:|---:|---:|---:|
| clear: these four read it (150) | **149** / 149 / **150** | 148 / **150** / **150** | 116 / 127 / 147 | 21 / 27 / 147 |
| medium: unir and some of the others (150) | **128 / 132 / 140** | 120 / 129 / 132 | 53 / 68 / 88 | 5 / 7 / 33 |
| hard: only unir (150) | **42 / 51 / 98** | 0 | 0 | 0 |
| others read it, unir does not (66) | 3 / 3 / 8 | **35 / 38 / 39** | 17 / 21 / 25 | 0 / 0 / 14 |

unir is given the limit for real (`budget_ms`, exceeded by at most 9 ms); the others have no such setting, so a code
counts if the call took no longer. Without a limit unir spends much longer on images it cannot read: a median of 2.1 s
on an image without a code, against 2 ms for zxing-cpp. Set a limit when you read a stream of frames. All groups:
[results/speed/speed.md](results/speed/speed.md), every measurement: [results/speed/times.csv](results/speed/times.csv).

## Sets

| set | images | licence | where |
|---|---:|---|---|
| BoofCV QR codes v4 | 718 | not stated | [boofcv.org](https://boofcv.org/index.php?title=Performance:QrCode), [qrcodes_v4.zip](https://boofcv.org/notwiki/regression/fiducial/qrcodes_v4.zip) |
| QR codes on top of different surfaces, Universitat de Barcelona | 92 | CC BY 4.0 | [Mendeley Data](https://data.mendeley.com/datasets/m6mfwc52vk/1) (I. Benito-Altamirano, D. Martínez-Carpena) |
| Wikimedia Commons, categories of QR codes | 4008 | per file | [lists/commons.csv](lists/commons.csv) |
| zxing-cpp test samples, photographs only | 74 | Apache-2.0 | [lists/zxing-cpp.csv](lists/zxing-cpp.csv) |

The images are not copied here. `lists/<set>.csv` gives the source, licence and author of every image, and the size and
SHA-256 of our copy.

**Truth** (`truth/<set>.csv`): the strings given by the authors (zxing-cpp, Barcelona, a part of Commons); otherwise a
code returned by at least two of the six readers, or a code of a single reader that we checked by hand (the text makes
sense; suspicious ones were looked at in the image). unir votes along with the others. A code that nobody read and
nobody marked is therefore not in the truth, except in BoofCV, where the authors counted the codes in every image.

**How codes are written.** Links without a query string are given as they are. Everything else — contact cards, Wi-Fi passwords, tickets, links with parameters, plain
text — is given as a SHA-256, so that the repository does not collect personal data from people's photos
([harness/codes.py](harness/codes.py)). Whoever has the image can still check any answer.

## How to reproduce

```bash
python harness/bench.py            # the accuracy table from the published answers
python harness/speed.py            # the time table from the published measurements

pip install numpy pillow zxing-cpp pyzbar opencv-python libscanner-unir
python harness/fetch_images.py commons
python harness/fetch_images.py boofcv --src <folder with qrcodes_v4>
python harness/run_reader.py zxing commons
python harness/bench.py --answers my-answers
```

The answers of unir come from its command line program
([releases](https://github.com/libscanner/universal-reader/releases)):

```bash
unir --batch list.txt --sym qr --codes 0 --net on --color --budget-ms 0 --timeout-ms 0 > unir.tsv
python harness/run_reader.py unir commons --batch-output unir.tsv
```

To add your reader, write a function that takes a greyscale array and returns strings, in `load()` of
[harness/run_reader.py](harness/run_reader.py). WeChat and quirc need extra files, see the top of the same file.
Without a licence key unir runs a trial month ([libscanner.com](https://libscanner.com)).

Code: MIT No Attribution ([LICENSE](LICENSE)). The images belong to their authors under their licences.
