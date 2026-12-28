# TensorFold NPU Backend 與 GPU+NPU 偕同研究計畫

建立日期：2026-12-28（Asia/Taipei）。狀態：**已定案佇列，依序派工**；每一步 bounded，
完成後回報再放行下一步。

目標：以 amd395（AMD Ryzen AI MAX+ 395／Radeon 8060S `gfx1151`／XDNA2 NPU5，128 GB
統一記憶體）為對象，先摸清 NPU 與 iGPU 的實際特性，最終為 TensorFold 建立可用的
**NPU backend**，並在可行時讓 NPU 與 GPU 在同一個框架內偕同（例如 NPU draft、GPU target）。

標籤：【實測】本機實際量測／讀檔；【既有報告】先前報告；【推論】工程判斷；【未測】。

---

## 0. 目前佇列（依序）

| 順序 | 項目 | 狀態 |
|---|---|---|
| 0 | **item 169** Qwen4 Phase 2：TFQ-2.00 MTP head denseRouted／merged 路徑最佳化 | 進行中（dispatch `ctx_4556008eb014`）；**不中斷** |
| 1 | **item 175** sparkDash 統一測試標準：amd395／TensorFold 相容性評估與導入 | 等 item 169 完成後派工 |
| 2 | **item 176** sparkDash 重測既有模型與原 SC117／Swift 配置 | 等 item 175 完成後派工 |
| 3 | **item 159** NemoChonk Nano 基本特性了解 | 隨後派工（對齊 sparkDash 協定） |
| 4 | **NPU-0** NPU draft step／跨裝置同步延遲量測 PoC | 待派工 |
| 5 | **NPU-1** TensorFold sidecar 整合（外部 NPU 服務） | 待派工 |
| 6 | **NPU-2** embedding／rerank 原生 NPU backend | 待派工 |
| 7 | **NPU-3** 0.6B 固定圖 LLM NPU backend | 待派工 |
| 8 | **NPU-4** draft backend（NPU draft + GPU target） | 待派工；依 NPU-0 結果決定路線 A/B 或暫緩 |

同機重型測試不重疊：item 169 在 amd395 跑 sweep 時，不並行啟動另一場 GPU／大型模型測試。

---

## 1. 進行中：item 169（不放棄、不中斷）

- 範圍：TFQ-2.00 merged BF16 MTP head 的 `denseRouted`／host-sync／denseGemm 成本最佳化；
  NVFP4 不列為優先。
- 附帶交付：gfx1151 特性盤點與 TensorFold 原生支援缺口章節。
- 完成後喚醒；先讀其報告與 patch，再決定是否合併到後續工作。

## 2. 下一個：item 159 NemoChonk Nano 基本特性了解

模型：NemoChonk-Nano-95B-A7B-Preview（MoE，總 95B／active 7B 級），已下載
`nemochonk/models/gguf-official/`（MXFP4 主檔 53,382,640,032 B、MTP MXFP4 3,530,462,432 B、
mmproj Q8_0 1,827,190,752 B；sha256 全 MATCH）。既有極少量基線【既有報告】：
`kyuz0/amd-strix-halo-toolboxes:rocm-10.0` llama.cpp b13728，載入 8.4 s、GTT 峰值
53.47 GB、244-token prompt prefill 598 tok/s、7,613-token prompt prefill 796 tok/s、
decode 29.8 tok/s（1000-char/244 tok 樣本）；尚未測 MTP sidecar、C>1、參數掃描。

本次「先玩玩看」只做**基本特性了解**，不急著全面最佳化（**必須用 sparkDash 跑一次並留下基準記錄**，含
Decode／Prefill／Quality v2；若 sparkDash 尚未能在 amd395 直接跑，先用相同協定在既有 harness 對齊
engine record 與統計欄位，並在報告註明）：
- 讀取 GGUF metadata：架構、層數、expert 數／active experts、context 上限、rope、tokenizer 詞表、
  KV cache 形狀、MTP 結構、mmproj 影像編碼器。
- 確認可用 runtime（llama.cpp ROCm/HIP、TensorFold 是否已有 family／format 支援），
  做最小可重現 load + prefill/decode，記錄記憶體（GTT/MemAvailable）、速度、輸出品質 sanity。
- 用控制變數確認主要瓶頸（例如 decode 是記憶體頻寬／active experts／MoE kernel；prefill 是
  長序列 attention 或 MoE GEMM），估算距 DGX Spark 公開數字（decode C=1 71–79 tok/s、
  Track B prefill 4,272 tok/s@64K）的差距來源。
- 只做量測與結構判讀，不做未经核准的 kernel／格式改寫；若發現可最佳化點，寫成建議清單。
- `qwen4-sc117` 維持 stopped（主人 2026-12-28 指示，除非主人說恢復）；但 NemoChonk 如需關閉
  qwen4（已 stopped）無須還原，僅記錄狀態。所有新檔在 `nemochonk/`；報告繁中並標記證據等級。

驗收：基本特性表（架構／參數／記憶體／context／KV／MTP）、最小 load/prefill/decode 實測、
與 DGX Spark 差距拆解、下一步最佳化候選清單；清理狀態（無殘留容器、GTT 回閒置）。

## 2A. item 176：sparkDash 重測既有模型與原 SC117／Swift 配置（2026-12-28 主人新增）

在 item 175 完成 sparkDash 導入評估後，用同一套 sparkDash 標準重測之前跑過的與原本在用的配置：
- **原 SC117／Swift 配置【本機實測】**：`Qwen4-SC117-Q6KXL`（port 9033）與
  `Qwen4-Swift-Q6K`（port 9031），映像 `kyuz0/amd-strix-halo-toolboxes:vulkan-radv`
  （llama.cpp Vulkan RADV）。主人此次指示可為測試啟動 `qwen4-sc117`（先前 Phase 0 的
  stopped 限制在測試窗口內放寬；測完回報狀態並詢問是否維持 running）。
- **先前跑過的模型／路徑**（沿用 repo results／能力表紀錄）：Qwen4-35B-A3B 的 TensorFold
  MLX／TFQ-2.00／EXL3（NVFP4 非優先）；Qwen3-Embedding-0.6B、jina-embeddings-v5、
  jina-reranker-v3.5、PaddleOCR 3.8.0、MinerU 3.4.4、dots.mocr、GLM-OCR 等已驗證或
  實驗性項目；以及 amd395 既有 serving 容器（rapidocr 等）。實際可測清單先在 item 175
  的報告與能力表對帳後再定，不憑記憶亂跑。
- **協定**：LLM 用 sparkDash DecodeBench／PrefillBench／QualityBench v2（含 Fidelity／
  Divergence）；沒有對應 harness 的 embedding／rerank／OCR，沿用既有量測腳本但對齊
  engine record（模型／版本／量化／後端設定）與重複／統計欄位，不可用舊的單次樣本冒充比較。
- 重型測試同機不並行；每次測完清容器、保留 receipts；`qwen4-sc117` 测试完成后的状态
  依主人指示決定，不擅自長期改變原服務。

## 3. NPU-0：NPU draft step／跨裝置同步延遲量測 PoC

目的：在接入 TensorFold 前，先量 NPU 跑單一 draft step 的真實成本與跨裝置同步成本，決定
「NPU draft + GPU target」路線 A／B 是否值得；若不值得，後續優先做 sidecar／embedding。

- **路線 A**：NPU 跑獨立小型 draft model（只需要傳 token IDs／驗證結果，不傳 hidden state）。
- **路線 B**：NPU 跑 DFlash2 draft（需要 GPU 傳 5 個 tap 層 hidden state，`target_layer_ids
  [19,23,27,31,35]`；每次資料量小，但每輪要 GPU↔NPU 同步）。
- 量測項目：NPU 單次 draft forward（可先用既有 NPU runtime 的小模型／固定圖，例如
  FastFlowLM、Halogen、IRON、d1-rocm 等）；XRT command submit 與 host sync；裝置間搬移
  （tap hidden state、token IDs、KV/activation 停留裝置的成本）；與 GPU 同 draft 模型／
  DFlash2 每輪成本的對照。
- 產出：延遲分解表、可重現腳本／receipts、路線 A/B 建議、Go／No-Go 門檻：
  - 若 NPU draft + sync 每輪成本明顯高於 GPU 的 draft／DFlash2 每輪成本 → 暫緩 NPU-4，
    優先 NPU-1/NPU-2。
  - 若接近或可接受，且 lossless 可保證 → 進入 NPU-4。
- 邊界：不改 TensorFold 原始碼、不寫新 NPU kernel；唯讀／量測既有 runtime 與硬體；
  memlock / XRT 依既有文件；若同時跑 GPU 與 NPU 重負載，先做短時間穩定性檢查（留意
  GPU+NPU 同時負載的 PMFW／韌體卡死風險）。

## 4. NPU-1：TensorFold sidecar 整合

- 以外部 NPU 服務（embedding／rerank 或小模型）提供 HTTP/API；TensorFold 端以 router／
  API gateway 或最小 plugin 呼叫，不改核心推論引擎。
- 驗證：同一 API 可同時服務 GPU LLM 與 NPU sidecar；錯誤處理、逾時、健康檢查、
  回到 GPU/CPU fallback；量測 overhead 與 GTT/MemAvailable。
- 產出：可重現 sidecar 啟動腳本、API 介面、整合測試與 rollback。

## 5. NPU-2：embedding／rerank 原生 NPU backend

- 先以小型、固定 shape 的 embedding／rerank 模型（例如 Qwen3-Embedding-0.6B、
  jina-embeddings-v5、jina-reranker-v3.5）驗證；既有 IRON／Artlite／Halogen 可作參考，
  但 TensorFold 端要新增 NPU backend 路徑與 `Backend` 介面（至少 embed/rerank 能力）。
- 驗收：與 CPU/GPU 的向量 cosine／分數一致性（依既有品質門檻）、延遲、記憶體、並行；
  支援失敗 fallback GPU；不影響既有 GPU 路徑。
- 風險：每個模型需 IRON/MLIR-AIE 編譯固定圖；動態長度／批次需特別處理。

## 6. NPU-3：0.6B 固定圖 LLM NPU backend

- 先挑一個 0.6B 級、已能在 NPU 跑的模型（例如 Qwen3-0.6B；可參考 FastFlowLM `.q4nx`／
  TensorFold NPU 先前的 probe），固定 context、batch 1、單一量化格式，編譯固定圖。
- 目標：先跑通 generate（prefill + decode）並與 HF/PyTorch reference 做數值 sanity；
  不追求 35B／MoE，也不改 TensorFold 既有 HIP 路徑。
- 驗收：固定 prompt 的 lossless／可接受誤差、decode/prefill tok/s、GTT、與 GPU 對照、
  失敗時 fallback；提供 NPU backend VTable 的最小實作與單元測試。

## 7. NPU-4：draft backend（NPU draft + GPU target，同一個 TensorFold 框架）

- 依 NPU-0 結果選路線 A 或 B；若選 B，NPU 需實作 DFlash2 的 conv／attention／selector／
  codebook 與 draft KV 常駐；若選 A，draft 需共用 Qwen4 tokenizer／vocab（248,320 詞表，
  輸出 head 成本要先算）。
- 在 TensorFold 內新增 draft-device dispatch：GPU target verify、NPU draft、跨裝置交換
  token IDs／tap hidden states、框架內同步與錯誤處理；必須保持 greedy 輸出 lossless。
- 驗收：接受率、有效 decode tok/s、每輪同步開銷、峰值 GTT／MemAvailable；與現有 GPU
  MTP／DFlash2 對照；若無淨增益，照實回報並保留 sidecar／embedding backend。
- 風險：GPU+NPU 同時重負載穩定性（需長時間測試與 recovery）、NPU BF16／量化精度、
  動態 shape 與 KV cache、共用 LPDDR5X 頻寬上限。

---

## 8. 統一測試標準（2026-12-28 主人指示）

- 之後所有模型測試以 **sparkDash（MiaAI-Lab/sparkDash，Apache-2.0，目前 v2.95.0）**
  為統一標準；主人的 DGX 已用它監看設備，這次發現它同時含完整 benchmark 套件。
- 採用／對齊其測試方法與欄位：
  - **DecodeBench**：並發 1–32 的 streaming decode tok/s、固定取樣協定、warmup 32 tokens，
    decode tok/s = `(completion_tokens − 1) / (last − first token)`。
  - **PrefillBench**：1k–300k context sweep、unique-salt 前綴、固定 overhead 校準、
    各大小重複次數、TTFT。
  - **QualityBench v2**：固定 seed 題庫（QA／reasoning／arithmetic chain／state tracking／
    GSM8K-Platinum／MMLU-Pro／MATH-500／MMLU／instruction following／long-context recall／
    tokenizer／divergence／fidelity），temperature 0 + 固定 seed，題目 id 可逐題配對。
  - **Fidelity**：`/v1/completions` `prompt_logprobs` 的 token NLL／perplexity／bits per byte，
    與參考權重比較 ΔNLL、top-1 agreement、tail loss（TensorFold／vLLM 支援）。
  - **Divergence**：長生成、迴圈、終止、JSON/schema、tool-call 正確性；跨 run 比 identical、
    first divergence、edit distance。
  - **ToolEvalBench**（SeraphimSerapis/tool-eval-bench fork，MIT）與 MiaAI-Lab
    `local-coding-eval`（Suite 12 + SWE-bench Pro V2 HARD-51）。
  - **統計與重現性**：Wilson 95% 區間、stratified bootstrap、paired McNemar（Holm 調整）、
    paired bootstrap interval、noise floor（整輪重跑比 flip rate／identical rate），以及
    engine record（引擎版本／commit／checkpoint hash／量化／KV dtype／TP／context／
    speculative decoding／tokenizer hash 等）。
- 若 sparkDash 尚未能在 amd395 Linux＋TensorFold 上直接跑，先做相容性評估；過渡期用我們
  既有 harness 時，輸出欄位與重複／統計協定必須對齊上述標準，不可各寫一套孤兒腳本。
- 引用／重製 sparkDash 與資料集時保留授權與出處（Apache-2.0、MIT 資料集聲明）。

## 9. 共通邊界與護欄

- 每步 bounded，完成後先回報（報告＋receipts）再放行下一步；不跳級、不擴大範圍。
- 所有新檔在 amd395 `/home/tim/BioLab/llm_opt_20261227/` 下對應目錄：NemoChonk 用
  `nemochonk/`；NPU 用 `npu_backend/`（scripts／logs／receipts／patches／reports），
  既有 `qwen4_prefill/` 僅在需要重用 Phase 0/1 證據時唯讀引用。
- 報告一律繁中，標【實測】【既有報告】【推論】【未測】，附 sha256 與清理狀態。
- 不 sudo／apt／reboot、不改驅動／韌體／systemd、不動 `/data/models` 原檔、不寫 Tim-MF、
  不做未經同意的外部寫入。
- `qwen4-sc117` 保持 stopped，不自動 `docker start`、不佔 9033（主人 2026-12-28 指示）。
- 每次測試後清容器，確認閒置 GTT 約 33 MB、MemAvailable >30 GiB；同機不重疊重型測試。
- 任何新資料先更新本檔與 `strix-halo-inference-engine-landscape.md`；有突破再 push repo。

## 10. 參考

- sparkDash 統一測試標準：https://github.com/MiaAI-Lab/sparkDash（Apache-2.0；README v2.95.0；
  `server/collectors/{DecodeBench,PrefillBench,QualityBench,qualitySuite}.js`）
- Qwen4 Phase 0 報告：`qwen4_prefill/reports/QWEN4-PHASE0-AUDIT-REPORT.md`
- Qwen4 Phase 1 報告：`qwen4_prefill/reports/QWEN4-PHASE1-REPORT.md`
- NemoChonk 下載狀態：`nemochonk/reports/NEMOCHONK-DOWNLOAD-ONLY-STATUS.md`
- TensorFold NPU 先前報告：`reports/TENSORFOLD-NPU-REPORT.md`、`reports/NPU-CUDA-REPORT.md`
- 引擎版圖整理：`docs/strix-halo-inference-engine-landscape.md`
