# PaddleOCR 3.8.0 on a self-built Paddle ROCm wheel (gfx1151)

English version of [README.md](README.md)（中文為主版本；兩版內容等價，衝突時以中文為準）。

## Conclusion

- Status: `experimental`
- One-line result: PaddlePaddle has **no prebuilt ROCm wheel** (official index only
  ships cu*／mlu／xpu etc.), so we built one from the `develop` branch
  (`4f8d9d864ae`) inside an AMD ROCm 7.2.4 container. PaddleOCR 3.8.0
  (PP-OCRv6_medium det＋rec) then runs on `gfx1151` at a steady **0.5 s/page**
  (1240×1754, 18 lines), resident at **1.3 GiB**; all 14 self-made ground-truth
  items were recognized correctly.
- Good for: printed documents, mixed Traditional-Chinese＋English text, simple
  tables; fast OCR when you need bounding boxes and confidence scores downstream
  (highlighting, grounding).
- Not for: handwriting, messy layouts, complex reading order (VLM-class models are
  stronger); the first page at each new image resolution pays a one-time MIOpen
  kernel-compile cost (~55–110 s observed here).

## Fixed environment

| Item | Value |
|---|---|
| APU／GPU | AMD Ryzen AI MAX+ 395／Radeon 8060S |
| Architecture | `gfx1151` |
| UMA／VRAM | Unified memory; BIOS／TTM settings not read or changed for this run |
| OS／kernel | Ubuntu 26.04.1; Linux **7.0.0-48-generic** (no ROCm packages on the host; all ROCm lives in the container) |
| ROCm／HIP | 7.2.4／HIP 7.2.53211 (container `rocm/dev-ubuntu-24.04:7.2.4-complete`) |
| Python | 3.12.3 |
| Framework | PaddlePaddle 3.5.0.dev20261216+4f8d9d864ae (self-built, ROCm) |
| Workload package | PaddleOCR 3.8.0 |
| Models | PP-OCRv6_medium_det、PP-OCRv6_medium_rec (official PaddleOCR models, auto-downloaded on first run; no pinned revision) |
| Source commit | PaddlePaddle/Paddle `develop` `4f8d9d864aeda08ad1d098b7427ec58e1789aee7` |

> **Kernel note:** this host runs kernel 7.0.0-48-generic, newer than both
> environments recorded elsewhere in this repo (7.0.0-29 main env, 7.0.0-44 on
> 2026-12-04). ROCm userspace comes entirely from the container image; the host
> only provides the amdgpu kernel driver via `/dev/kfd` and `/dev/dri`.

## Build and run

Official wheel index has **no ROCm build** — source build is the only path.
Reproducible commands (directories via env vars):

```bash
# container: rocm/dev-ubuntu-24.04:7.2.4-complete (--network host; bridge has no network)
apt-get install -y python3.12-dev python3-pip python3-numpy python3-protobuf \
    python3-yaml cmake ninja-build git patchelf
pip install "pybind11-stubgen==2.5.5"   # see patch 2 below
# after patch 1 (below):
cmake -S "$SRC/Paddle-dev" -B "$BUILD" -G Ninja \
    -DWITH_ROCM=ON -DWITH_TESTING=OFF -DCMAKE_BUILD_TYPE=Release \
    -DPYTHON_EXECUTABLE=/usr/bin/python3.12 -DPADDLE_AMDGPU_TARGETS=gfx1151
cmake --build "$BUILD" -j 24
```

### Patch 1: `cmake/cupti.cmake` (source, minimal diff)

CUPTI is a DTK／DCU-only debugging interface and does not exist in a ROCm
container; upstream hard-fails here. Skip instead:

```diff
-    message(
-      FATAL_ERROR
-        "CUPTI not found under ${ROCM_PATH}/cuda/extras/CUPTI or ${ROCM_PATH}/cuda/cuda/extras/CUPTI"
-    )
+    message(STATUS "CUPTI not found; skipping")
+    return()
```

### Patch 2: pin `pybind11-stubgen` (environment, not source)

Paddle's `tools/gen_pybind11_stub.py` passes a `sub_dir` kwarg that
`pybind11-stubgen` 3.0.0 removed; pinning `2.5.5` works without touching Paddle code.

### Artifact and verification

- Wheel: `paddlepaddle_dcu-3.5.0.dev20261216+4f8d9d864ae-cp312-cp312-linux_x86_64.whl`
  (337 MB). **Naming quirk:** the `develop` branch packages the ROCm build under the
  `dcu` filename; trust `paddle.is_compiled_with_rocm()` and real GPU runs, not the name.
- SHA-256: `14edfc41976b20b0b4c2fc4de93f592160d53ac77151019387aafc46614bc012`
- GPU verification: `paddle.device.get_device()` usable, `device_count=1`, GPU matmul
  correct; container needs `--device /dev/kfd --device /dev/dri`.
- Service: HTTP `POST /ocr` (`{"image_base64": ...}` → `{"text", "lines", "seconds"}`,
  localhost bind), background warmup page at startup to pre-compile kernels.

## Test data

- Public／private: self-made synthetic page, publicly reproducible (PIL-drawn:
  Traditional-Chinese title＋two paragraphs, one English line, a 3-column 4-row
  bordered table, an ID number and a date range, one English line with `&`).
- Documents／prompts: 1 page; size: 1240×1754 PNG.
- Ground truth: 14 self-listed strings (CJK phrases, table values, date, ID),
  **not an official evaluator**.
- Comparator: Dots-OCR (VLM served via llama-server); same page, same machine A/B.
- Dataset revision／checksum、seed: N/A (single synthetic page).

## Performance

| Item | Value | Reruns |
|---|---|---|
| Cold start (first container run: model download＋init) | 33.7 s | 1 |
| Cold start (first page, incl. MIOpen kernel compile) | 110.4 s (container test page, 44 lines) | 1 |
| First page at new resolution (after serviceization, another page) | 54.9 s | 1 |
| Warm steady state (1240×1754, 18 lines) | **0.5 s／0.5 s** | 2 |
| Warm steady state (container test page, 44 lines) | 1.7 s | 1 |
| Resident memory (cgroup) | 1.3 GiB (1.07% of 122.2 GiB) | 1 |
| Process RSS (ps) | ~2.5 GB | 1 |
| GPU side (rocm-smi VRAM used) | ~0.6 GiB | 1 |
| Swap | not measured | — |
| Power | not measured | — |

Same-machine comparators (not cross-platform): RapidOCR (PP-OCRv5 ONNX, CPU)
~3.3 s/page, 258 MiB resident; Dots-OCR (VLM) 48.1 s/page.

## Quality and completeness

- Self-made 14-item ground truth: **Paddle 14/14, Dots 14/14** (both engines
  recognized everything; the scoring script once mis-reported a space-containing
  item as missed — manual re-check confirmed both correct).
- Output-shape difference: Paddle returns plain text＋quad boxes＋confidence
  scores (44／18 lines); Dots returns structured Markdown (heading levels, HTML tables).
- Empty output、missing pages、timeouts、errors: none.
- **No official evaluator used:** OmniDocBench／olmOCR-Bench have not been run
  against the PaddleOCR path; this section is a single-page spot check, not an
  official score, and must not be read as a quality ranking.

## Known limitations and failures

- **BF16 kernels incomplete on ROCm** (upstream
  [PaddlePaddle/Paddle#78710](https://github.com/PaddlePaddle/Paddle/issues/78710),
  still open); FP32 is fine. PaddleOCR defaults to FP32, so this run is unaffected.
- The first page at each **new image resolution** recompiles MIOpen kernels
  (~55–110 s observed); model and kernel cache directories can be persisted to
  survive container restarts.
- Wheel filename `paddlepaddle_dcu` does not match the actual ROCm build (see above).
- The Dots A/B did not control decoder／token settings; it is an output-shape and
  speed comparison only.
- Not tested: handwriting, skew／perspective distortion, multi-page batches,
  concurrency, long-run stability, power.

## Prior art and references

- **No prior public Paddle-on-gfx1151 build record found.** GitHub search
  (issues＋repos, 2026-12-17) for "Paddle ROCm Strix Halo"／"gfx1151"／"8060S"
  returned zero results; this record appears to fill that gap. Caveat: the search
  covered GitHub only — forum posts may exist.
- What the build actually referenced: PaddlePaddle/Paddle upstream source at the
  pinned commit; AMD's official ROCm 7.2.4 dev container (repo.radeon.com apt
  packages inside); upstream [issue #78710](https://github.com/PaddlePaddle/Paddle/issues/78710)
  (BF16 ROCm). Both patches were derived from upstream build errors, not from any
  third-party build guide.
- Related community work on Strix Halo／gfx1151 (not used directly by this build):
  see [docs/related-work.md](../../../docs/related-work.md).

## Provenance

- Manifest: wheel SHA-256 above; no test-data bundle (single synthetic page, no private data).
- Run dates／timezone: 2026-12-16 (build), 2026-12-17 (measurements, Asia/Taipei).
- Upstream: PaddlePaddle/Paddle `develop` `4f8d9d864ae`;
  [issue #78710](https://github.com/PaddlePaddle/Paddle/issues/78710) (BF16 ROCm).
