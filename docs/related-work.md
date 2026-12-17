# 相關工作與本專案差異

## AIwork4me/MinerU-ROCm

[AIwork4me/MinerU-ROCm](https://github.com/AIwork4me/MinerU-ROCm)（本次檢視
commit `1585e1ec08e5d37bbad068f392cbf9864f016118`）是最接近的
evaluation-backed 社群工作。其公開資料涵蓋：

- Linux Radeon PRO W7900／`gfx1100`／ROCm 7.2；
- MinerU pipeline 與 vLLM-on-ROCm；
- OmniDocBench v1.6 完整 1,651 頁與可重現結果；
- Windows-HIP 的 Ryzen AI MAX+ 395／Strix Halo 實驗。

本專案不複製其 adapter 或宣稱取代它，而是補上 Linux Strix Halo 的新交叉
組合：Ubuntu 26.04、ROCm 7.14、`gfx1151`、統一記憶體、MinerU 3.4.4、
Python 3.13 vLLM worker，以及長時間 soak／資源觀測。正式 benchmark 盡量
沿用相同 OmniDocBench schema，讓結果能互相比較。

## buptanswer/mineru

[buptanswer/mineru](https://github.com/buptanswer/mineru)（本次檢視 commit
`c6e9606883e3aee6b1a8c697a8720137a1661e44`）記錄 RX 系列 RDNA
顯卡的 ROCm、vLLM 編譯與 MinerU 適配。它的重要價值是工程踩坑與可操作
步驟；本專案則避免在已可使用官方 gfx1151 wheel 時套用不必要的
`HSA_OVERRIDE_GFX_VERSION` 或系統 source patch，並把成功與失敗組合納入
正式矩陣。

## 上游與官方

- [opendatalab/MinerU](https://github.com/opendatalab/MinerU)
- [PaddlePaddle/Paddle](https://github.com/PaddlePaddle/Paddle)（ROCm 原始碼自建；
  gfx1151 實測見 [PaddleOCR 紀錄](../results/paddleocr-3.8.0/rocm-gfx1151-build/README.md)）
- [PaddlePaddle/PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)
- [vLLM documentation](https://docs.vllm.ai/)
- [AMD ROCm documentation](https://rocm.docs.amd.com/)
- [OmniDocBench](https://github.com/opendatalab/OmniDocBench)
- [olmOCR](https://github.com/allenai/olmocr)

引用其他專案時應保留其名稱、連結、commit 與授權；若移植程式碼，另記錄
來源檔案與 license，而非只在 README 中口頭致謝。

## Strix Halo（`gfx1151`）軟體盤點（2026-12-04）

只讀公開文件、原始碼與 issue，盤點當時沒有安裝或執行任何專案（同日另做的實測放在
`results/`）。數字與問題都是**上游公開回報，本次未重現**；各家硬體、版本、量化與
量法不同，不要拿來互相比較。標「已核對」的條目在 2026-12-04 回原頁讀過，其他是盤點
時的轉述。

### 先要防的問題

- **多個行程同時生成時默默算錯**（已核對）：
  [llama.cpp #33302](https://github.com/ggml-org/llama.cpp/issues/33302)，Vulkan RADV、
  `gfx1151`，三個 `llama-server` 同時生成時錯誤 logits 約每百萬詞元 28–47 次，HIP 約
  9 次；`dmesg` 與程式輸出都沒有訊息。回報者的繞法是**每個**行程都設
  `GGML_VK_ALLOW_GRAPHICS_QUEUE=1`（有一個沒設，其他的也會錯）。回報用的模型是
  Qwen3.6-35B-A3B，同一串裡 Qwen3 0.6B 沒出現；issue 標籤仍是 `bug-unconfirmed`。
  回報者說凡是讓工作輪流的做法都擋得住（例如一次只做一個請求），但只把送出工作的
  動作序列化沒有用；向量與重排沒被測過。單一行程測試乾淨，不代表多服務並行也乾淨。
- **模型載入時整機重設**（已核對）：
  [Gufo #599](https://github.com/gufo-org/gufo/issues/599)，data fabric sync flood
  （重設原因 `0x08000800`），回報者列的兩組設定是 3/37 與 4/7；更新 BIOS／AGESA 後
  76 次載入沒再發生；維護者在另一家主機板上 40 次沒重現。本機的相關事件見
  [2026-12-04 整機重設](../incidents/2026-12-04-data-fabric-sync-flood.md)。
- **前一個請求的狀態串到下一個**（已核對）：
  [Ollama #17847](https://github.com/ollama/ollama/issues/17847)，ROCm、`gfx1151`，
  回報版本 0.32.14-rocm，未結。
- **PyTorch 的 CPU 執行緒空轉**（已核對）：
  [rocm-libraries #17037](https://github.com/ROCm/rocm-libraries/issues/17037)，
  `torch 2.15.0+rocm10.2.0` 的 CPU 執行緒走 LLVM libomp，約 11 核空轉，GPU 時脈下降
  約三分之一。回報者的合成迴圈每步慢約 26%（28.3 對 22.4 ms）。繞法：`import torch`
  之前設 `OMP_WAIT_POLICY=PASSIVE`。
- **GPU 與 NPU 同時重度運算時卡死**（已核對）：
  [amd/xdna-driver #1605](https://github.com/amd/xdna-driver/issues/1605) 於 11/24
  結案，AMD 人員 11/16 回覆修正在 BIOS，同事在一台 Halo 系統上確認有效，並要使用者
  向主機板廠詢問。[ROCm/TheRock #8709](https://github.com/ROCm/TheRock/issues/8709)
  （仍開著）裡 AMD 人員 11/12 說電源管理韌體（PMFW）`10.100.8.0` 以上已解決；
  但 11/18 有使用者在 PMFW `100.16.0`（原文寫法）持續 GPU＋NPU 重疊運算時仍會卡住，
  把資料通道時脈固定在最高檔後 63 小時沒有錯誤。**不能只憑韌體版本認定已修好。**

- **多個服務常駐時，閒置也 100% 忙**（已核對）：
  [ROCm/TheRock #7578](https://github.com/ROCm/TheRock/issues/7578)（仍開著），
  Ryzen AI MAX+ 395 上兩個以上握著模型的 Ollama runner 行程，閒置時 GPU 停在 100% 忙、
  封裝功耗比閒置高約 25 W；後續留言提到其他用戶端，也有人在自己的組合重現不出。
  [Gufo #272](https://github.com/gufo-org/gufo/issues/272)（已由 PR #317 結案）是同類
  症狀：回報者歸因於所有行程的硬體 compute queue 合計超過 8；Gufo 的修法是限制每個
  服務的佇列數。
- **GPU context 失效後健康端點仍回正常**（已核對）：
  [Gufo #278](https://github.com/gufo-org/gufo/issues/278)（已由 PR #406 結案），
  修正前停擺期間 `/health` 與 `/ready` 都回 200；維護者說偵測到失效後改回 503。
  監控最好送真實請求核對答案。
- **TensorFold HIP 的 Qwen3 服務沒有登記健康來源**（讀原始碼，未實測）：`eb3c129b`
  的 CUDA 版 `zig/src/families/qwen3/cuda/native.zig` 有登記，HIP 版
  `zig/src/families/qwen3/native.zig` 沒有；沒有來源時健康狀態只看服務是否在關閉或
  過時。

### 常駐服務的品質驗收做法（出自 Gufo 文件，已核對）

來源是 [Gufo](https://github.com/gufo-org/gufo)（自有程式 MIT，改寫的部分與相依套件
另有聲明）`15f8dcf` 的 Qwen3-Reranker-0.6B 文件；本機沒有執行。

- 基準用官方 Transformers 範例的 fp32、官方權重、一次一對且不補齊，記錄版本；詞元
  數要和基準完全一致。
- 比 `l_yes − l_no` 的分差，不比會飽和的機率。
- 容差約為「用 CPU 模擬引擎精度」最差值的兩倍（每對分差 ≤ 0.15）。另查順序：基準
  分差大於 0.15 的文件不可顛倒、top-1 一致（基準前兩名差距小於 0.15 時除外）、
  40 篇查詢的 Kendall tau ≥ 0.98。
- 併批、換順序、拆批要逐位元相同，取消後下一個請求不受影響（預設設定下；部分檢查
  只在完整模式跑）。整批文件一起打分的重排模型換順序本來就會變分，不適用這幾項。
- `gfx1151` 的 `v_wmma` 16 項加總，機率恰為 0 的項也會影響結果（探針 20,000 次有
  19,895 次改變），不能假設補位完全不影響。
- 它評估過把 0.6B 重排放到 NPU 而沒有採用：BFP16 模擬超過容差，光線性層估計每個
  請求 3.5–5.3 秒，GPU 整個請求 1.26 秒。

### 顯示晶片

- TensorFold 首頁只寫 Apple 與 NVIDIA，但程式庫裡已有 `gfx1151` 的 HIP 驗收紀錄
  （`docs/receipts/gfx1151-qwen-833bbfcb`）。看支援要看程式樹與 `docs/`，不能只看
  README。盤點時 Qwen3 向量與重排的 HIP 做法只標示在 `gfx1201` 上驗收；本機同日在
  `gfx1151` 跑通 Qwen3-Embedding-0.6B，見
  [TensorFold HIP 紀錄](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md)。
- 向量與重排（已核對）：Gufo 公布 Qwen3-Reranker 0.6B 一次請求 40 篇、42,765 詞元
  1.24 秒；EmbeddingGemma 2 有 GPU 與 XDNA NPU 兩條路，對 float32 基準的 cosine
  至少 0.99931。
- 判斷模型（已核對）：[d1-rocm](https://github.com/jethac/d1-rocm) 把 Liquid AI
  d1-2B 跑上 `gfx1151`，每次判斷（一次回答四個問題）GPU 85.7 ms、NPU 1,712 ms；晶片
  封裝功耗（不是整機）NPU 5.8 W 對 GPU 121 W。該 repo 沒有授權聲明。

| 專案 | 盤點時版本 | 授權 | `gfx1151` |
|---|---|---|---|
| ggml-org/llama.cpp | b12963（`75d911fff`） | MIT | 有大量回報與修正 |
| lemonade-sdk/llamacpp-rocm | b1396 | MIT | 有專用預編檔與資格紀錄 |
| ashhart/TensorFold | v1.3.8 | Apache-2.0 | 部分模型有驗收紀錄 |
| gufo-org/gufo | v0.39.0 | MIT | 只支援此類晶片 |
| shisa-ai/hipEngine | v0.8.3 | AGPL-3.0 | 明寫 |
| asf0/libstrix（vLLM 外掛） | v0.1.0 | MIT | 明寫 |
| ROCm/hrx-system | v0.3.0 | Apache-2.0 | 含 Strix Halo NPU profile；技術預覽 |
| ROCm/TheRock | therock-10.2 | MIT | 清單列為 Release Ready |
| ROCm/aiter | v0.1.30.post2 | MIT | 列為 Experimental |
| 1bit-MONSTER/engine | v2026.49 | Apache-2.0；發布檔含私有元件 | 明寫 |

### AI 加速晶片（NPU，XDNA2）

本機只做唯讀查詢：核心內建的 `amdxdna` 沒有 `tdr_timeout_ms` 參數；NPU 韌體
1.1.2.65；一般程序可鎖記憶體上限 8 MB。盤點後同日的上機結果見
[XRT 與 IRON 驗證](../results/xrt-2.21.75/npu2-iron-verification/README.md)。

- 多條路都要先放寬可鎖記憶體上限：Artlite、FastFlowLM 的文件要求不限；IRON 要夠鎖住
  最大約 3.5 GiB 的單塊。IRON 另要求驅動參數 `tdr_timeout_ms=150000`，AMD 單獨發布
  的驅動才有。
- [Artlite](https://github.com/artlite-project/artlite)（`1b3b0be`，LGPL-2.1-or-later，
  已核對）：不需要 XRT 或 Vitis；文件說開發用 AMD 的 xdna-driver，Linux 6.14 起內建的
  `amdxdna` 介面相同，測過 Linux 7.2 與 7.0 的驅動；7.2 以前每個程序只有一塊 64 MB
  裝置記憶體堆。公布的記憶體讀取：NPU 56.5 GB/s、iGPU 243.6 GB/s。
- 只需讀入提示的工作（向量、重排、短分類）比長篇生成適合放 NPU。但讀入速度各家差很多：
  Artlite 公布與同晶片 iGPU 相當；Gufo 公布的 EmbeddingGemma 2 在 404 詞元時 NPU
  85.6 ms、GPU 12.8 ms（2026-11-13，已核對），其他批次大小約為 GPU 吞吐的 30%。
  要自己量。
- jina-embeddings-v5-omni-small（retrieval，CC BY-NC 4.0）文字部分的 GGUF 檔頭是
  `qwen3` 架構、28 層、寬度 1024、`pooling_type=3`、`rope.freq_base=3500000`（本機
  讀檔頭確認），與 Qwen3-Embedding-0.6B 同形狀；Artlite 能不能載入只是推測。
- jina-reranker-v3.5 有 1,024 的滑動視窗與自己的打分頭；Artlite 的設定讀取沒有處理
  滑動視窗。推測直接拿來跑會得到錯的分數而且不報錯，未驗證。
- 別人踩過的：驅動的卡死偵測是整顆的，一個工作卡住，其他程序的工作一起中止（Artlite
  設計文件）；一顆 NPU 最多 16 個硬體工作環境、請求一次處理一個（FastFlowLM 文件）；
  搬資料佇列超量會卡死晶片（第一代晶片、Windows，ryzenai-npu-lab）；AMD 單獨發布的
  驅動 2.23 配 XRT 2.23 有問題回報（Halogen 文件）。

| 專案公布（未重現） | 工作 | 數字 |
|---|---|---|
| Artlite | Qwen3-Embedding-0.6B Q8_0，30／430 詞元 | 27／55 ms |
| Artlite | Qwen3-Reranker-0.6B | 25.6 對／秒（每對約 510 詞元） |
| Halogen（閉源） | Qwen3-Embedding-0.6B，100／400 詞元 | 47／63 ms |
| FastFlowLM | LFM3-1.7B 生成，1k→32k 輸入 | 41→24 詞元／秒 |
| FastFlowLM | Inkling 2 Mini 生成 | 11.6→8.3 詞元／秒 |

品質差距也有公布：FastFlowLM 的 LFM3-1.7B 在 NPU 上 150 題數學 81.3%、同權重在 CPU
87.3%；Artlite 的 Qwen3 向量對 llama.cpp 的 cosine 為 0.997–0.999。

盤點版本：[FastFlowLM](https://github.com/ROCm/FastFlowLM) `4ba64b4`、
[IRON](https://github.com/amd/IRON) `de1a549`、
[halogen-flash-server](https://github.com/peonist-ai/halogen-flash-server) `895ba66`、
[xdna-driver](https://github.com/amd/xdna-driver) `18e8ced`、
[Gufo](https://github.com/gufo-org/gufo) `2ea1987`。

### 處理器與系統

盤點 14 項，3 項值得之後試（都還沒執行）：

- llama.cpp 的
  [ZenDNN 後端](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/ZenDNN.md)：
  文件的作業系統表只列到 Ubuntu 24.04；
  [ZenDNN](https://github.com/amd/ZenDNN) 公布在 EPYC 上矩陣運算約 1.1–2 倍。
- [amd-smi](https://github.com/ROCm/rocm-systems/tree/develop/projects/amdsmi) 的唯讀
  查詢（原本的 `ROCm/amdsmi` repo 已停用）。
- AMD 的
  [Strix Halo 系統優化頁](https://rocm.docs.amd.com/en/docs-7.2.0/how-to/system-optimization/strixhalo.html)
  （ROCm 7.2.0 版，不是最新；已核對）：必要的核心修正在 Linux 6.18.4 以上；頁面也寫
  Ubuntu 26.04 等發行版自帶的套件已含這些修正。

做盤點時的經驗：

- 社群指南建議關閉 IOMMU，同一份指南又寫 NPU 與 DMA 需要它；盤點時沒在官方頁看到
  IOMMU 的建議。IOMMU 與 TTM 上限都沒有照社群改。
- 「推薦版本」與「最新發佈」可能不一致：zentorch README 推薦的 PyTorch 版本比 GitHub
  最新 release 新，兩邊都要看。
- 搜尋摘要的數字找不到原文就不引用；論壇帖常沒標日期，只當線索；GitHub 授權欄位顯示
  `NOASSERTION` 或空白時要看 LICENSE 原文。
- 不用 `sudo` 也能讀到 TTM 上限、IOMMU 群組、頻率與 EPP、amdgpu 韌體版本（`fw_version`
  目錄）；`dmesg` 受限時改讀 systemd journal 的核心訊息。SMC 版本是一個十六進位數字，
  拆法要對照 amdgpu 原始碼，不要照搬論壇。

### 盤點沒做到的

- 多數社群引擎只讀了首頁；版本與授權部分取自 GitHub API，沒有逐檔核對。
- Hugging Face 沒有全面搜尋。
- issue 搜尋筆數會把 PR 一起算，不能當故障率。
