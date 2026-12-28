# Strix Halo（gfx1151／Ryzen AI MAX+ 395）推理引擎與 Qwen4 實測整理

建立日期：2026-12-28（Asia/Taipei）。這是一份**持續整理**的文件：先放公開查回的
引擎／專案資訊，再放本機（amd395，Ryzen AI MAX+ 395／Radeon 8060S／`gfx1151`，
128 GB 統一記憶體）的 Qwen4 實測與待辦。每次有新證據或突破就更新此檔，並把
有突破的部分推回 repo。

標籤：
- 【公開】網路查到或上游文件，本輪未在本機重現，數字不能直接互比。
- 【本機實測】本次在本機實際跑出或讀檔確認。
- 【推論】依證據的工程判斷。
- 【未測】還沒驗證。

較舊（2026-12-04）的 Strix Halo 軟體盤點與踩坑清單見
[相關工作](related-work.md)，本檔不重複抄；本檔聚焦 2026-12-28 的引擎版圖、
目前 SC117／Swift 設定，以及 TensorFold／Qwen4 的 Phase 0／Phase 1 進度。
能力矩陣仍以[能力表](capability-matrix.md)為準。

---

## 1. 現況起點：SC117 與 Swift 設定【本機實測】

- 模型別名：`Qwen4-SC117-Q6KXL`（port 9033）與 `Qwen4-Swift-Q6K`（port 9031），
  端點都在 amd395（`192.168.10.92`）。
- 兩個模型容器使用同一個映像：`kyuz0/amd-strix-halo-toolboxes:vulkan-radv`
  （AMD Strix Halo 的 llama.cpp Vulkan RADV 工具箱），屬於 llama.cpp Vulkan 路線。
- 2026-12-28 檢查時兩個容器都是 `Exited (0)`；`qwen4-sc117` 依主人指示在 Phase 0
  期間刻意保持 stopped（不自動 `docker start`、不佔 9033）。
- 目前 amd395 上的常駐容器：vmgateway、amd395-mcp、rapidocr、vlmcsd、
  drawio-proxy、drawio；GTT 閒置約 33 MB、MemAvailable > 110 GiB。

---

## 2. 公開引擎／專案版圖（2026-12-28 查回）【公開】

### 2.1 與現有設定同源（llama.cpp 系）

| 專案 | 重點 | gfx1151 狀態 | 備註 |
|---|---|---|---|
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | 官方 Vulkan／ROCm-HIP 後端；目前 SC117/Swift 的底層 | 大量回報與修正；官方 benchmark dashboard 已列 Radeon 8060S | 目前最成熟、格式最廣；但 Vulkan RADV 多行程有 logits 錯誤 issue（見 related-work 的 #33302） |
| [kyuz0/amd-strix-halo-toolboxes](https://github.com/kyuz0/amd-strix-halo-toolboxes) | 預建 llama.cpp Vulkan-RADV／ROCm／vLLM 容器與後端 benchmark | 專為 gfx1151 | 現在 SC117／Swift 用的就是 `vulkan-radv` toolbox |
| [strix-halo-llamacpp](https://github.com/Nathanw1014/strix-halo-llamacpp)（Nathanw1014） | 針對 gfx1151、長 context、量化 KV 調整的 llama.cpp fork，含 Flash-Attention 類調整 | 專為 Strix Halo | 公開資料，未在本機重現 |
| [strix-halo-llama-fix](https://github.com/flueben/strix-halo-llama-fix)（flueben） | 修正 gfx1151 ROCm/Vulkan 建置與設定問題 | 專為 Strix Halo | 公開資料，未在本機重現 |
| Ollama／LM Studio／Jan | 基於 llama.cpp 的封裝與模型管理；Ollama 已原生支援 AMD Vulkan | gfx1151 有 Vulkan／ROCm 回報與已知 issue（例如 Ollama #17847、#17604） | 效能取決於其內建 llama.cpp 版本與後端 |

### 2.2 AMD 官方或深度整合方案

| 專案 | 重點 | 備註 |
|---|---|---|
| [Lemonade Server](https://lemonade-server.ai/)（AMD） | 統一 API；LLM 主要後端是 llama.cpp，可搭配 NPU（FastFlowLM 等）與 GPU | AMD 開發者文章將其定位為 AI PC 統一本地 API |
| [FastFlowLM](https://github.com/ROCm/FastFlowLM)／[fastflowlm.com](https://fastflowlm.com/) | Ryzen AI XDNA2 NPU 的 LLM runtime，支援文字／視覺／語音／嵌入／MoE；v1.0.13 起加入 iGPU（HIP EP）early access | 本機 Phase 0 測過 v1.0.16 跑 Qwen3-0.6B-NPU2（見 §3.4）；35B 無現成 `.q4nx` |
| ONNX Runtime VitisAI EP／Ryzen AI Software／OGA | 靜態 ONNX 圖、CNN／固定 shape 路徑；非通用動態 LLM | Phase 0 引用先前 CNN 實測；LLM OGA flow 未測 |
| [IRON](https://github.com/amd/IRON)／MLIR-AIE | 自訂 NPU kernel 編譯堆疊 | Phase 0 引用：IRON+XRT Jina v5 embedding PoC；不適合先做 35B MoE |
| AMD [ROCm Strix Halo system optimization](https://rocm.docs.amd.com/en/docs-7.2.0/how-to/system-optimization/strixhalo.html) | 官方 Strix Halo 系統調校與核心版本建議 | 公共文件；本機未依此改系統 |

### 2.3 專為統一記憶體／Strix Halo 的獨立引擎

| 專案 | 重點 | 授權／狀態 | 備註 |
|---|---|---|---|
| [ashhart/TensorFold](https://github.com/ashhart/TensorFold) | Zig 二進位直接服務，Metal／CUDA／HIP kernel；MLX/TFQ/NVFP4/EXL3 格式、MTP/DFlash2、prompt cache、OpenAI／Anthropic API | Apache-2.0；2026-12-27 檢視 HEAD `9113384b` | 我們 Phase 0／1 的主體；gfx1151 上有 Qwen3 向量／重排與 Qwen3.8／Qwen4 HIP 路徑 |
| [Ch0mpaa/TensorFold（amd-port-gfx1151）](https://github.com/Ch0mpaa/TensorFold) | 社群 gfx1151 HIP port 分支 | 追蹤上游 HIP port；NVFP4 on gfx1151 仍 pre-release | 公開資料，未在本機重現 |
| [gufo-org/gufo](https://github.com/gufo-org/gufo) | 針對 Ryzen AI 統一記憶體（Strix Halo／Gorgon Halo／Strix Point／Gorgon Point，32–192 GiB）的推理引擎；C++／HIP，服務文字／語音／影像，OpenAI 相容 API，Docker/Podman toolbox | MIT（程式）；2026-12-05 仍在更新 | 先前 repo 已記錄其品質驗收做法與多項 issue（見 related-work）；本機未跑過新一輪 |
| [shawnshekari/strixite](https://github.com/shawnshekari/strixite) | Rust、HIP kernel（源自 ggml/llama.cpp）、只鎖定 gfx1151 + 128 GB 少數模型；Strata 的 fork | 2026-10-04 公開；一人一機測試 | 公開資料，未在本機重現 |
| Strata（[Niko1221/Strata](https://github.com/Niko1221/Strata)、[itekdev/llm-Strata](https://github.com/itekdev/llm-Strata)） | 跨 Intel／AMD／Nvidia／Apple 的推理引擎，有 gfx1151 專頁與 128 GB 回報 | 公開資料 | 與 strixite 有 fork 關係 |
| [lablup/mlxcel](https://github.com/lablup/mlxcel) | Rust 引擎，原以 Apple Silicon／CUDA 為主，0.8 起實驗性 ROCm `gfx1151`（`MLX_ROCM_ARCHITECTURES=gfx1151`） | Apache-2.0 | 公開資料，未在本機重現 |
| [1bit-MONSTER/engine](https://github.com/1bit-MONSTER/engine)（[1bit.systems](https://1bit.systems/)） | Strix Halo NPU+GPU+CPU 開源引擎，稱已反向重寫 XDNA2 NPU 驅動／runtime、37 個 NPU 模型 | 相關工作表列 Apache-2.0（發布檔含私有元件） | 公開資料，未在本機重現 |
| shisa-ai/hipEngine | `gfx1151` 明寫；相關工作表列 AGPL-3.0 | 公開資料 | 2026-12-04 盤點項目 |
| asf0/libstrix | vLLM 外掛；相關工作表列 MIT | 公開資料 | 2026-12-04 盤點項目 |
| ROCm/hrx-system | Strix Halo NPU profile；相關工作表列 Apache-2.0；技術預覽 | 公開資料 | 2026-12-04 盤點項目 |

### 2.4 從伺服器端搬過來的 ROCm

- **vLLM on gfx1151**：可用社群 [`kyuz0/amd-strix-halo-vllm-toolboxes`](https://github.com/kyuz0/amd-strix-halo-vllm-toolboxes)
  或 ROCm nightly／TheRock 自行編譯；gfx1151 不在 upstream vLLM 官方支援清單內，
  設定與版本較敏感【公開】。
- **MLC-LLM／SGLang 等**：有 Vulkan／ROCm 路線，但 gfx1151 不是主要目標，本次
  查到的公開實測較少【公開＋未充分查證】。

### 2.5 選型小結【推論】

- 你目前最順、最成熟的路線是 **llama.cpp Vulkan RADV（kyuz0 toolbox）**；
  若只是要穩定跑通用模型，先維持。
- **TensorFold** 是唯一直接針對 Qwen4 的 MLX／TFQ／NVFP4／EXL3 格式、MTP／DFlash2
  與 gfx1151 HIP 做特化的引擎，因此值得繼續投資；目前主要缺口是 merged BF16 MTP
  loader（Phase 1 修復中）、NVFP4／EXL3 kernel 效率與 profiler 相容性。
- **gufo／strixite／Strata／mlxcel／Lemonade+FastFlowLM** 適合當候選 A/B：若要
  為 Qwen4-35B 選長期引擎，應挑 2–3 個在 gfx1151 有實際 benchmark 的專案做同模型、
  同 prompt、同量化條件的對照；目前尚未做這類跨引擎 A/B【未測】。

---

## 3. 本機 Qwen4／TensorFold 實測進度

> 實測位置：amd395 `/home/tim/BioLab/llm_opt_20261227/qwen4_prefill/`。
> Phase 0 報告：`qwen4_prefill/reports/QWEN4-PHASE0-AUDIT-REPORT.md`
> （sha256 `772d6c3e1ed5b22414e89e0101fbcb8ab4dcbc00c070efd390f566e19844c434`）。

### 3.1 Phase 0 基線（2026-12-28；【本機實測】）

受控條件：`--context 4096 --parallel 1 --prompt-cache-gib 1`、temperature 0、
seed 42、max_tokens 32、cold request；單位：prefill / decode tok/s、峰值 GTT GB。

| 格式 | L1838 prefill | L1838 decode | 峰值 GTT | MTP |
|---|---:|---:|---:|---|
| MLX q4g64 | 1,906–1,927 | 111.4–113.5 | 26.07 | MTP + copies（L1838 接受 22/25） |
| TFQ-2.00 | 1,864–1,876 | 93.7–95.9 | 13.78 | 被 loader 跳過（copies only） |
| EXL3-v3-12GB | 168.8–168.9 | 76.4–78.2 | 15.10 | MTP + copies（24/24） |
| NVFP4 | 522–530 | 21.7–22.3 | 28.57 | 被 loader 跳過（copies only） |

其他 Phase 0 結論：
- **MTP 缺口**：TFQ-2.00 與 NVFP4 的 MTP 是 merged 3D BF16（`experts.gate_up_proj/down_proj`），
  `mtpHipSupported()` 只認逐 expert 名稱或 MLX `switch_mlp`，因此被跳過。
- **DFlash2**：`incoai/Qwen4-35B-A3B-DFlash2` 與本機 `/data/models/Qwen4-Swift-DFlash2/draft-hf`
  同一份（config sha256、model.safetensors sha256 相符）；HIP `--drafter` 曾成功載入
  （先前 tf_drafter：drafted 70 / accepted 24、decode 50.8 tok/s），但未在 TFQ／NVFP4
  上測過。
- **Splash**：Apple Metal／ANE／Swift 專用（65 個 `.metal`、`runtime/ane/` 5 檔、
  49 個 Swift app 檔），沒有 Vulkan／CUDA／ROCm／HIP 後端；移植等於重寫，建議先
  借鏡設計而非完整移植。
- **AMD NPU**：硬體可存取（XDNA2、`/dev/accel/accel0`、FW 1.1.2.65），但現有路徑
  都是外部 sidecar（FastFlowLM 0.6B／Halogen embedding／VitisAI EP CNN）；TensorFold
  只有 `xdna_npu.zig` discovery/probe，沒有 NPU compute kernel 或 backend。
- **Profiling**：rocprof v1／v2／v3 都無法成功 profile TensorFold Zig server（libdw、
  panic、metric error、attach 無輸出），kernel 歸因目前是 timing＋原始碼推論。

### 3.2 Phase 1 Step 1（進行中；【本機實測】截至 2026-12-28 05:50 UTC）

主人 2026-12-28 回覆「依照建議做」：核准 Phase 1、允許 bounded 修改 TensorFold 原始碼，
先做 TFQ-2.00 merged BF16 MTP loader 與 DFlash2 跨格式 A/B；`qwen4-sc117` 維持 stopped。

- **Patch**：`qwen4_prefill/phase1/patches/01-tfq2-merged-mtp-loader.patch`；
  TensorFold working tree 共 9 檔修改、+323/−32，涉及 `index.zig`、
  `hip/load.zig`、`hip/load_nvfp4.zig`、`hip/plan.zig`、`hip/tfq6_pack.zig`、
  `hip/native_test.zig`、`index_tfq6_test.zig`、`index_nvfp4_test.zig`、
  `hip/ops/project.zig`。尚未 commit。
- **TFQ-2.00 開 MTP 後（preliminary，worker 尚未回報驗收）**：
  - L28：接受率 29.2%（7/24），decode 33.8–55.2 tok/s；
  - L923：接受率 87.0%（20/23），decode 64.3–102.5 tok/s；
  - L1838：接受率 87.5%（21/24），decode 103.3–104.6 tok/s，峰值 GTT 15.98 GB。
  - 相較 Phase 0 copies-only（L1838 decode 93.7–95.9）：長 prompt decode 有改善，
    但短 prompt L28 低接受率時被 MTP overhead 拖慢；數值與 MLX MTP 基準
    （24%／87.5%／88%）同級。
- **NVFP4 開 MTP 後（異常待釐清）**：
  - L28：24%（6/25），decode 10.4–10.8 tok/s；
  - L923：87.0%（20/23），decode 20.0–20.4 tok/s；
  - L1838：只有 19.2%（5/26），decode 10.0–10.5 tok/s，峰值 GTT 30.63 GB。
  - 相較 Phase 0 copies-only（decode 21.7–22.3、GTT 28.57 GB）反而更慢，
    且 L1838 接受率遠低於 TFQ 的 87.5%／MLX 的 88%——已請 worker 先比對
    TFQ／NVFP4 的 MTP safetensors 佈局與同一 prompt 的 draft／verify 行為，
    並檢查 NVFP4 verify 寬度 >1 的 kernel 成本，不先歸因為 overhead。
- **DFlash2 A/B**：TFQ-2.00 加 `--drafter` 時第一次 health 檢查逾時 240 秒，
  worker 正在排查；MLX/NVFP4 的 A/B 與 coding prompt 尚未完成。
- **MLX 對照（Phase 1 重跑）**：L28 24%／48.6–50.9 tok/s、L923 87.5%／102.2–103.8、
  L1838 88%／109.4–113.9、GTT 26.06 GB；與 Phase 0 在誤差內一致。

### 3.3 目前待辦（交棒用）

1. 等 Phase 1 worker 完成：NVFP4 MTP 異常診斷、DFlash2 跨格式 A/B、coding prompt
   （>2K tokens）、最終報告與清理驗證。
2. 驗收 Patch 正確性與數值（MTP logits／接受率、輸出品質 sanity、單元測試）後，
   再決定是否進 Phase 2（NVFP4／EXL3 kernel）或先補 profiler。
3. 評估是否挑 gufo／strixite／Strata／mlxcel／Lemonade+FastFlowLM 做 2–3 個候選
   引擎的同模型 A/B（目前完全未測）。
4. 任何新資料先寫回本檔；若是有意義的突破（例如 NVFP4 MTP decode 超過 copies-only
   且接受率合理、DFlash2 跨格式成功、或 profiler 可用），再 commit／push 到 repo。

---

## 4. 突破與更新紀錄

- 2026-12-28：建立本檔，記錄公開引擎版圖與 Qwen4 Phase 0／Phase 1 preliminary；
  尚無最終突破，Phase 1 worker 仍在跑。
