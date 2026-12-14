# Dependency and model review

## Source distribution

The [MIT license](../LICENSE) applies to the project's original code. This repository
includes two unchanged OpenCV Zoo ONNX files. Retain the corresponding notices when
redistributing the files. Python packages are installed separately from PyPI.

| Included file | Attribution and upstream terms | Local evidence |
| --- | --- | --- |
| YuNet 2023mar | Copyright © 2020 Shiqi Yu. [MIT](https://github.com/opencv/opencv_zoo/blob/f12e12798e8314f7c074a6656816c048dcc95b7a/models/face_detection_yunet/LICENSE) | [Copyright and permission notice](../assets/models/YUNET_LICENSE.txt) · [Manifest](../assets/models/yunet-manifest.json) |
| SFace 2021dec | [OpenCV Zoo](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/README.md) credits Yaoyao Zhong for SFace and Chengrui Wang for ONNX conversion. Its model-specific grant covers the files in that directory. | [Apache-2.0 text](../assets/models/SFACE_LICENSE.txt) · [Manifest](../assets/models/sface-manifest.json) |

Both file sizes and SHA-256 digests matched the Git LFS objects at the pinned commits.
Both license texts matched upstream after line-ending normalization. The pinned trees
had no separate NOTICE file in the model directory, its models parent or repository
root. [Reviewed asset digests](public-assets.sha256) cover both weights and licenses.

The [installed package inventory](dependency-inventory.json) lists all 26 pinned
distributions. Colorama 0.4.6 uses BSD-3-Clause as confirmed from its installed
license file. Packaging uses Apache-2.0 OR BSD-2-Clause, Pygments uses BSD-2-Clause,
and iniconfig and pluggy use MIT. The other direct and transitive terms are below.
This review covers the source repository. Executable distribution would need a
separate audit of Qt modules, codecs and bundled binary notices.

## Environment

Reviewed 2026-12-14. Package versions were queried from official PyPI metadata before
implementation. Runtime validation results are recorded separately in VALIDATION.md.
Python 3.12–3.15 is the declared range; NumPy 2.5.5 requires 3.12+. Only Python 3.12.16
on this Windows laptop was executed. Phase 4 raises the former 3.11 floor accordingly.

The resolved environment and transitive license declarations are recorded in
`dependency-inventory.json` and `requirements-lock.txt`. Runtime transitives include
Shiboken (same Qt license alternatives), Mako (MIT), MarkupSafe (BSD-3-Clause) and
typing-extensions (PSF-2.0). The remaining inventory entries support testing/linting.
These package declarations do not replace a complete binary distribution notice audit.

## Installed Phase 1–6 dependencies

| Dependency | Pin | License | Compatibility / decision |
| --- | --- | --- | --- |
| [PySide6-Essentials](https://pypi.org/project/PySide6-Essentials/) | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only; commercial option | Python >=3.10,<3.16; official PySide6 distribution providing native Qt Widgets/UiTools |
| [PySide6-Addons](https://pypi.org/project/PySide6-Addons/6.12.1/) | 6.12.1 | Qt license alternatives; module-specific notices apply | Phase 3 uses Qt Multimedia for named devices, supported formats and threaded live preview |
| [SQLAlchemy](https://pypi.org/project/SQLAlchemy/) | 2.1.10 | MIT | Python >=3.11; SQLite driver is in Python |
| [Alembic](https://pypi.org/project/alembic/) | 1.20.1 | MIT | Python >=3.10; versioned migrations |
| [python-dotenv](https://github.com/theskumar/python-dotenv/blob/main/LICENSE) | 1.2.4 | BSD-3-Clause | Python >=3.10; local configuration only |
| [argon2-cffi](https://pypi.org/project/argon2-cffi/25.1.0/) | 25.1.0 | MIT | Maintained Argon2id password hashing; installed and exercised by authentication tests |
| [cryptography](https://pypi.org/project/cryptography/51.0.1/) | 51.0.1 | Apache-2.0 OR BSD-3-Clause | AES-GCM and Ed25519 verification. Windows DPAPI uses the system crypt32 library |
| [opencv-python-headless](https://pypi.org/project/opencv-python-headless/4.14.0.94/) | 4.14.0.94 | Installed distribution declares Apache 2.0; bundled third-party notices apply | CPU YuNet, image conversion and quality metrics; no OpenCV GUI/capture paths |
| [NumPy](https://pypi.org/project/numpy/2.5.5/) | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 (wheel declaration) | In-memory arrays; Python >=3.12 |
| [pytest](https://pypi.org/project/pytest/) | 9.2.0 | MIT | Python >=3.10; development only |
| [pytest-qt](https://pypi.org/project/pytest-qt/) | 4.5.0 | MIT | Python >=3.9; PySide6 GUI tests |
| [Ruff](https://pypi.org/project/ruff/) | 0.17.7 | MIT | Development formatting and static checks |
| [openpyxl](https://pypi.org/project/openpyxl/3.1.5/) | 3.1.5 | MIT | Excel export, with et_xmlfile 2.0.0 (MIT). CSV uses the standard library |

Phase 2 adds argon2-cffi and its resolved bindings 26.2.0 (MIT), cffi 2.1.1 (MIT-0),
and pycparser 3.12 (BSD-3-Clause). These declarations come from installed package
metadata recorded in `dependency-inventory.json`. Phase 2 introduced no image-processing
libraries. Phase 4 adds the two pins above. Native Argon2 hashing remains unchanged.

PySide6 is not permissively licensed in the same sense as MIT. Qt's LGPL option
has distribution obligations: retain notices, supply license texts and required
source/relinking information, and preserve users' ability to replace the LGPL
libraries. Review every bundled Qt module. The app does not use Qt Charts, WebEngine,
or GPL-only UI add-on APIs. Phase 3 adds the matching Addons wheel because Qt Multimedia
is not in Essentials. Other modules may be present in that distribution but are not
imported by the app. Packaged deployment must include only needed modules and review
their binaries/notices; this source environment is not a completed packaging audit. See
[Qt's obligations](https://www.qt.io/development/open-source-lgpl-obligations) and
[Qt licensing](https://doc.qt.io/qt-6/licensing.html). A distributable executable and
its full notice/source compliance bundle remain Phase 7 work.

Qt Multimedia's camera API supplies device-advertised video formats. The
[QCameraFormat reference](https://doc.qt.io/qtforpython-6/PySide6/QtMultimedia/QCameraFormat.html)
states that the camera attempts the maximum rate supported by the selected format;
the UI therefore offers FPS profiles and separately measures delivered FPS. The
[Qt Multimedia licensing/backend reference](https://doc.qt.io/qt-6/qtmultimedia-index.html)
documents the module's LGPL/commercial options and FFmpeg/other third-party notices.
No media recording, network playback or microphone is enabled. The actual Windows
camera result is recorded in PHASE3_REPORT.md, separately from license declarations.

## Planned dependencies — not installed as application requirements yet

| Dependency | License / source | Evaluation before its phase |
| --- | --- | --- |
| [ONNX Runtime](https://pypi.org/project/onnxruntime/) | MIT | CPU baseline; optional GPU packages/providers are separate compatibility decisions |
| [Pandas](https://pypi.org/project/pandas/) | BSD-3-Clause | Optional candidate only. Current reports use openpyxl and the standard library. |
| [ReportLab](https://pypi.org/project/reportlab/) | BSD | PDF candidate; verify Arabic shaping and embedded-font licensing |
| [PyInstaller](https://pyinstaller.org/en/stable/license.html) | GPL-2.0 with bootloader exception; some Apache-2.0 files | Exception does not waive bundled dependencies' licenses; prefer onedir and replaceable Qt libraries |

Future dependency versions have deliberately not been selected or compatibility-tested.
Recheck licenses, notices and wheel support when each dependency is introduced.

## Pretrained model evaluation

| Candidate | Code vs. weight evidence | Decision |
| --- | --- | --- |
| OpenCV Zoo YuNet | [Model directory license](https://github.com/opencv/opencv_zoo/blob/f12e12798e8314f7c074a6656816c048dcc95b7a/models/face_detection_yunet/LICENSE) is MIT; [model documentation](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) identifies ONNX artifacts | Installed for Phase 4 detection only; exact artifact below |
| OpenCV Zoo SFace | [Model directory license](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/LICENSE) is Apache-2.0. [Upstream documentation](https://github.com/opencv/opencv_zoo/tree/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface) covers all files in the directory | Bundled for Phase 5 with separate authorization checks |
| InsightFace pretrained packs | [Upstream policy](https://github.com/deepinsight/insightface#license) distinguishes MIT code from non-commercial research weights | Do not adopt publicly supplied weights for unrestricted distribution |

The pinned SFace file is loaded by OpenCV FaceRecognizerSF on the CPU.
No blanket assurance about all training-data rights is inferred from a model license.
YuNet is exercised through OpenCV FaceDetectorYN CPU, not ONNX Runtime. No network
inference or downloaded face dataset exists in the application.

## Pinned offline detector

- Model: **YuNet 2023mar**, `face_detection_yunet_2023mar.onnx`, 232,589 bytes.
- Upstream commit: `f12e12798e8314f7c074a6656816c048dcc95b7a`.
- [Exact official model download](https://media.githubusercontent.com/media/opencv/opencv_zoo/f12e12798e8314f7c074a6656816c048dcc95b7a/models/face_detection_yunet/face_detection_yunet_2023mar.onnx).
- SHA-256: `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`.
- MIT license, copyright Shiqi Yu 2020, retained verbatim in `assets/models/YUNET_LICENSE.txt`.
- Machine-readable provenance: `assets/models/yunet-manifest.json`.
- The application verifies the hash on load and never downloads anything at runtime.
  A missing/mismatched file stops detection while camera preview remains available.
- All positive-model automated tests use original geometric drawings generated in
  `app/tests/synthetic_faces.py`; no real-person photo assets are used or saved.

OpenCV 5.1 was evaluated but emitted a new-engine native warning under Windows test
capture. The final pin is OpenCV 4.14.0.94; the complete tests and hardware measurements
use that release. Runtime requirements and the full environment lock are synchronized.

## Pinned offline embedding model

OpenCV Zoo SFace 2021dec uses MobileFaceNet. The unmodified
[ONNX artifact](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/face_recognition_sface_2021dec.onnx)
is 38,696,353 bytes. Its SHA-256 is
`0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79`.
The file matches the upstream Git LFS object. The model loader verifies the digest.
The model-specific README applies Apache-2.0 to files in this directory, including
the weights. No research-only restriction appears in that grant. Preserve the license,
applicable attribution and notices, and identify modifications on redistribution.
The grant does not establish deployment approval or rights over individual training data.
See [the manifest](../assets/models/sface-manifest.json) and
[bundled license](../assets/models/SFACE_LICENSE.txt). There are no runtime downloads.
