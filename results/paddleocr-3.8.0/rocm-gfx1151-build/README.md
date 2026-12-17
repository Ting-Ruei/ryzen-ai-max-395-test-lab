# PaddleOCR 3.8.0 在自建 Paddle ROCm wheel（gfx1151）

English: [README.en.md](README.en.md)（兩版等價，衝突時以中文為準）

## 結論

- 狀態：`experimental`
- 一句話結果：PaddlePaddle `develop` 分支原始碼自建 ROCm wheel 成功（官方 wheel index
  無 ROCm 版），PaddleOCR 3.8.0（PP-OCRv6_medium det＋rec）在 `gfx1151` GPU 上稳態
  0.5s/頁（1240×1754、18 行），常駐 1.3 GiB；自製 14 項 ground-truth 抽查全過。
- 適用情境：印刷文件、繁中＋英文混排、簡單表格的快速 OCR；需要座標框與信心分數的
  下游（高亮、grounding）。
- 不適用情境：手寫、髒乱版面、複雜閱讀順序（VLM 類較強）；每種新圖片解析度的第一頁
  需 MIOpen kernel 编译（本次觀察 ~55–110s）。

## 固定環境

| 項目 | 值 |
|---|---|
| APU／GPU | AMD Ryzen AI MAX+ 395／Radeon 8060S |
| architecture | `gfx1151` |
| UMA／VRAM 設定 | 統一記憶體；本記錄未讀取、未更動 BIOS／TTM 設定 |
| OS／kernel | Ubuntu 26.04.1；Linux 7.0.0-48-generic（主機未裝 ROCm 套件；ROCm 全部在容器內） |
| ROCm／HIP | 7.2.4／HIP 7.2.53211（容器 `rocm/dev-ubuntu-24.04:7.2.4-complete`） |
| Python | 3.12.3 |
| framework | PaddlePaddle 3.5.0.dev20261216+4f8d9d864ae（自建，ROCm） |
| workload package | PaddleOCR 3.8.0 |
| model repository／revision | PP-OCRv6_medium_det、PP-OCRv6_medium_rec（PaddleOCR 官方模型，首次執行自動下載，無固定 revision） |
| source commit | PaddlePaddle/Paddle `develop` `4f8d9d864aeda08ad1d098b7427ec58e1789aee7` |

> **Kernel 註記**：本機核心為 7.0.0-48-generic，比本 repo 其他紀錄的兩個環境都新
> （主環境 7.0.0-29、2026-12-04 環境 7.0.0-44）。ROCm userspace 全部來自容器镜像，
> 主機只透過 `/dev/kfd` 與 `/dev/dri` 提供 amdgpu 核心驅動。

## 安裝與執行

官方 wheel index（`www.paddlepaddle.org.cn/whl/...`）只有 cu*／mlu／xpu 等，**無 ROCm
預編譯**，只能從原始碼自建。以下命令可公開重現，目錄以環境變數代替：

```bash
# 容器：rocm/dev-ubuntu-24.04:7.2.4-complete（--network host；bridge 內無網路）
apt-get install -y python3.12-dev python3-pip python3-numpy python3-protobuf \
    python3-yaml cmake ninja-build git patchelf
pip install "pybind11-stubgen==2.5.5"   # 見下方 patch 2
# patch 1（見下）後：
cmake -S "$SRC/Paddle-dev" -B "$BUILD" -G Ninja \
    -DWITH_ROCM=ON -DWITH_TESTING=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$BUILD" -j 24
```

### Patch 1：`cmake/cupti.cmake`（原始碼，最小 diff）

CUPTI 是 DTK／DCU 專用的偵錯介面，ROCm 容器內不存在；上游在此直接 FATAL_ERROR。
改為跳過：

```diff
-    message(
-      FATAL_ERROR
-        "CUPTI not found under ${ROCM_PATH}/cuda/extras/CUPTI or ${ROCM_PATH}/cuda/cuda/extras/CUPTI"
-    )
+    message(STATUS "CUPTI not found; skipping")
+    return()
```

### Patch 2：`pybind11-stubgen` 版本 pin（環境，非原始碼）

Paddle `tools/gen_pybind11_stub.py` 會傳 `sub_dir` kwarg，`pybind11-stubgen` 3.0.0
已移除該參數；pin `2.5.5` 即可，不需改 Paddle 程式。

### 產物與驗證

- wheel：`paddlepaddle_dcu-3.5.0.dev20261216+4f8d9d864ae-cp312-cp312-linux_x86_64.whl`
  （337 MB）。**命名 quirk**：`develop` 分支的 ROCm 建置沿用 `dcu` 檔名；以
  `paddle.is_compiled_with_rocm()` 回傳 `True` 與 GPU 實測為準，不要依賴檔名判斷。
- SHA-256：`14edfc41976b20b0b4c2fc4de93f592160d53ac77151019387aafc46614bc012`
- GPU 驗證：`paddle.device.get_device()` 可用、`device_count=1`、GPU matmul 結果正確；
  容器需 `--device /dev/kfd --device /dev/dri`。
- 服务化：HTTP `POST /ocr`（`{"image_base64": ...}` → `{"text", "lines", "seconds"}`，
  本機迴圈），啟動時背景跑一次 warmup 页以预编译 kernel。

## 測試資料

- 公開／私有：自製合成頁，可公開重現（PIL 繪製：繁中標題＋兩段、英文一行、
  3 欄 4 列含邊框表格、計畫編號與日期區間、含 `&` 的英文行）。
- 文件／prompt 數：1 頁；規模：1240×1754 PNG。
- ground-truth：自行列舉 14 項字串（含 CJK 詞組、表格數值、日期、編號），
  **非官方 evaluator**。
- 對照組：Dots-OCR（VLM，llama-server 服务化）；同頁同機 A/B。
- dataset revision／checksum、seed：不適用（單頁合成）。

## 效能

| 項目 | 值 | 重跑次數 |
|---|---|---|
| cold start（容器首次：模型下載＋初始化） | 33.7s | 1 |
| cold start（第一頁，含 MIOpen kernel 编译） | 110.4s（容器測試頁，44 行） | 1 |
| 新解析度第一頁（服务化後，另一張頁） | 54.9s | 1 |
| warm 稳態（1240×1754、18 行） | **0.5s／0.5s** | 2 |
| warm 稳態（容器測試頁，44 行） | 1.7s | 1 |
| 常駐記憶體（cgroup） | 1.3 GiB（122.2 GiB 的 1.07%） | 1 |
| 程序 RSS（ps） | ~2.5 GB | 1 |
| GPU 侧（rocm-smi VRAM used） | ~0.6 GiB | 1 |
| swap | 未量測 | — |
| 功耗 | 未測 | — |

同機對照（非跨平台）：RapidOCR（PP-OCRv5 ONNX，CPU）~3.3s/頁、常駐 258 MiB；
Dots-OCR（VLM）48.1s/頁。

## 品質與完整性

- 自製 14 項 ground-truth 抽查：**Paddle 14/14、Dots 14/14**（兩家皆全數認出；
  評分腳本一度把含空格項目誤報為漏字，逐項重核對後確認皆正確）。
- 輸出形式差異：Paddle 給純文字＋四邊形座標＋信心分數（44 行／18 行）；
  Dots 給結構化 Markdown（標題層級、HTML 表格）。
- 空輸出、缺頁、timeout、錯誤：無。
- **未用官方 evaluator**：OmniDocBench／olmOCR-Bench 尚未對 PaddleOCR 路徑執行；
  本節為單頁抽查，不是正式分數，也不能解讀為品質排名。

## 已知限制與失敗

- **BF16 kernel 在 ROCm 不完整**（上游 [PaddlePaddle/Paddle#78710](https://github.com/PaddlePaddle/Paddle/issues/78710)，
  尚未關閉）；FP32 正常。PaddleOCR 預設 FP32，本測試不受影響。
- 每種**新圖片解析度**的第一頁要重跑 MIOpen kernel 编译（本次 ~55–110s）；
  模型與 kernel 快取目錄可持久化，重開容器免重新下載／重编。
- wheel 檔名 `paddlepaddle_dcu` 與實際 ROCm 建置不一致（見「產物與驗證」）。
- 與 Dots 的 A/B 未控制 decoder／token 設定，只作為輸出形式與速度對照。
- 未測：手寫、傾斜／透氣变形、多頁批量、併發、長時間穩定性、功耗。

## 先例與引用

- **未找到既有的 gfx1151 Paddle ROCm 公開建置紀錄**：2026-12-17 以 GitHub 搜尋
  （issues＋repos）查 "Paddle ROCm Strix Halo"／"gfx1151"／"8060S" 均為零結果；
  本紀錄疑似填補該空缺。注意：搜尋僅涵蓋 GitHub，論壇帖可能存在。
- 建置過程實際參考：PaddlePaddle/Paddle 上游原始碼（固定 commit）；AMD 官方
  ROCm 7.2.4 dev 容器（容器內 repo.radeon.com apt 套件）；上游
  [issue #78710](https://github.com/PaddlePaddle/Paddle/issues/78710)（BF16 ROCm）。
  兩個 patch 均由上游建置錯誤推導，未參考任何第三方建置指南。
- Strix Halo／gfx1151 相關社群工作（本建置未直接使用）：見
  [docs/related-work.md](../../../docs/related-work.md)。

## Provenance

- manifest：wheel SHA-256 如上；無測試資料 bundle（合成單頁，無私有資料）。
- 執行日期／時區：2026-12-16（建置）、2026-12-17（實測，Asia/Taipei）。
- 相關上游：PaddlePaddle/Paddle `develop` `4f8d9d864ae`；
  [issue #78710](https://github.com/PaddlePaddle/Paddle/issues/78710)（BF16 ROCm）。
