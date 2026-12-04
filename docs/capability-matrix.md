# 能力表：GPU（HIP）與 NPU（XDNA2）

快照時間：2026-12-04 上午（UTC+8）。裝置：AMD Ryzen AI Max+ 395，GPU `gfx1151`／Radeon 8060S，
NPU XDNA2。**只依本 repo 已有的紀錄**，有新紀錄再更新。各框架的環境與版本見
[硬體與軟體矩陣](hardware-matrix.md)。

分兩層看：**狀態**回答「這條路算得對不對、重跑穩不穩」；**驗收項**回答「六項驗收哪幾項有證據」。
已驗證不代表六項都量過。

## 狀態怎麼判

| 狀態 | 判定 |
|---|---|
| 已驗證 | 三項都要：① 對標準答案（處理器 FP32）通過 ② 紀錄寫明同一輸入重跑結果一致 ③ 有公開紀錄 |
| 實驗性 | 本實驗室跑過或能編譯，但上面三項不齊（含只跑一次、只編譯、只做冒煙測試） |
| 未實作 | 本實驗室沒有可執行的實作，也沒有跑過。**不代表上游做不到** |

通過的門檻：向量是 cosine 中位數 ≥0.99 且第五百分位 ≥0.98；重排是每一組的完整排序都相同。
**通過與重跑一致只涵蓋紀錄列的輸入**：目前已驗證的三格都只用幾十筆合成輸入。兩格向量的重跑在
同一程序內（重新載入沒驗）；重排是分兩次載入模型重跑。長時間穩定三格都沒驗。

## 總表

| 模型 | GPU（HIP） | NPU：IRON＋XRT | NPU：HSA／ROCr | NPU：Artlite（只作對照） |
|---|---|---|---|---|
| Qwen3-Embedding-0.6B（向量） | 實驗性 | 實驗性 | 未實作 | 實驗性 |
| jina-embeddings-v5-omni-small（向量，只算文字部分） | 實驗性 | **已驗證** | 未實作 | **已驗證** |
| jina-reranker-v3.5（重排） | **已驗證** | 未實作 | 未實作 | 未實作（開發中，尚無結果） |
| OCR | 實驗性 | 未實作 | 未實作 | 未實作 |

## 各實作的驗收證據

六項：輸出一致、檢索排序（OCR 改看辨識正確率）、延遲、吞吐量、記憶體、功耗。
括號是這項證據的限制；「單次」的時間只能當紀錄，不是效能基準。**功耗目前沒有任何一列有**（NPU 功耗的[讀法](../results/linux-7.0.0-44/npu-power-telemetry/README.md)已找到，還沒用在任何一列）。

### Qwen3-Embedding-0.6B

| 實作 | 狀態 | 重跑 | 已有證據的驗收項 | 紀錄 |
|---|---|---|---|---|
| GPU：TensorFold HIP（BF16） | 實驗性 | 沒做 | 一致、排序（公開 120 查詢）、吞吐（單次，含逐層追蹤） | [TensorFold](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md) |
| GPU：PyTorch（FP32、BF16） | 實驗性 | 沒做 | 一致、排序（只有衛教一組有 CPU 對照）、吞吐（單次）、記憶體（只有框架配置器） | [PyTorch](../results/pytorch-2.15.0-rocm10.2.0/qwen3-embedding-0.6b/README.md) |
| NPU：IRON＋XRT | 實驗性 | 沒做（只比一次） | 一致（36 筆合成；空字串低於逐筆門檻）、吞吐（單次） | [IRON](../results/iron-de1a549/npu2-embeddings/README.md) |
| NPU：Artlite（Q8_0） | 實驗性 | 沒做（有效比對一次） | 一致（空字串偏低、原因不明）、排序（只有 8 題合成）、吞吐（單次）、記憶體（程序常駐記憶體） | [Artlite](../results/artlite-1b3b0be/npu2-embeddings/README.md) |

### jina-embeddings-v5-omni-small（文字）

| 實作 | 狀態 | 重跑 | 已有證據的驗收項 | 紀錄 |
|---|---|---|---|---|
| GPU：PyTorch（FP32、BF16） | 實驗性 | 沒做 | 一致、吞吐（單次）、記憶體（只有框架配置器） | [PyTorch](../results/pytorch-2.15.0-rocm10.2.0/jina-embeddings-v5-omni-small/README.md) |
| GPU：llama.cpp HIP 服務（F16） | 實驗性 | 沒做 | 一致、延遲（36 次請求一輪）、吞吐（單次）、記憶體 | [服務短測](../results/gpu-service-smoke/jina-and-glm-ocr/README.md) |
| GPU：TensorFold HIP | 實驗性（只編譯） | — | 無 | [TensorFold](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md) |
| NPU：IRON＋XRT | **已驗證** | 同程序 3 輪逐位元相同 | 一致、延遲（單筆單次）、吞吐（36 筆） | [IRON](../results/iron-de1a549/npu2-embeddings/README.md) |
| NPU：Artlite（F16、Q8_0） | **已驗證** | 同程序 3 輪逐位元相同 | 一致、吞吐（36 筆三輪） | [Artlite](../results/artlite-1b3b0be/npu2-embeddings/README.md) |

IRON 那份紀錄的標準答案當時沒有為這個模型另訂門檻，本表套用上面的向量門檻
（實測中位數 0.999722、第五百分位 0.999620）。

### jina-reranker-v3.5

| 實作 | 狀態 | 重跑 | 已有證據的驗收項 | 紀錄 |
|---|---|---|---|---|
| GPU：PyTorch（FP32、BF16） | **已驗證** | 分兩次載入，27／27 分數相同 | 一致、排序（9 組合成）、吞吐（單次）、記憶體（只有框架配置器） | [PyTorch](../results/pytorch-2.15.0-rocm10.2.0/jina-reranker-v3.5/README.md) |
| GPU：PyTorch 服務（BF16） | **已驗證** | 分數跟另一程序的 BF16 完全相同 | 一致、排序（9 組合成）、延遲（9 次請求）、吞吐（單次）、記憶體 | [服務短測](../results/gpu-service-smoke/jina-and-glm-ocr/README.md) |
| GPU：llama.cpp HIP | 實驗性（只編譯） | — | 無 | [HIP 編譯](../results/llama.cpp-hip-gfx1151/embedding-rerank-ocr-build/README.md) |

重排分數會隨同一請求裡的候選清單而變（逐篇單送與整批送不同），比較時要用同一份清單。

### OCR

| 實作 | 狀態 | 重跑 | 已有證據的驗收項 | 紀錄 |
|---|---|---|---|---|
| GPU：GLM-OCR，llama.cpp HIP 服務 | 實驗性 | 沒做 | 正確率（1 張合成表單 4／5 欄）、延遲（單次）、記憶體 | [服務短測](../results/gpu-service-smoke/jina-and-glm-ocr/README.md) |
| GPU：MinerU 3.4.4（重裝系統前的環境） | 實驗性 | 沒做 | 正確率（OmniDocBench 1,651 頁）、吞吐、記憶體（用戶端與伺服器紀錄） | [完整評測](../results/mineru-3.4.4/omnidocbench/README.md)、[256 頁連續跑](../results/mineru-3.4.4/domain-256p/README.md) |

[硬體與軟體矩陣](hardware-matrix.md)裡舊系統 MinerU 列的 `validated-…` 字樣，指該工作當時
跑通並通過當時的檢查，跟本頁的「已驗證」不是同一把尺。

## 平台基礎（不綁上表模型）

| 項目 | 狀態 | 紀錄 |
|---|---|---|
| GPU：HIP、PyTorch、Vulkan、ROCm 容器的小運算 | 實驗性（冒煙測試） | [硬體與軟體矩陣](hardware-matrix.md) |
| NPU：IRON＋XRT 的 XRT 內建驗證、向量加法、BF16 矩陣乘、AXPY、Granite 4.2 3B 推論一次 | 實驗性（冒煙測試；矩陣乘用較寬的容差，Granite 沒跟 CPU 比） | [XRT 與 IRON 紀錄](../results/xrt-2.21.75/npu2-iron-verification/README.md) |
| NPU：HSA／ROCr 執行路徑 | 未實作（上機對照還沒跑，本 repo 沒有紀錄） | — |

## 整合層

| 功能 | 狀態 |
|---|---|
| TensorFold 的 NPU 後端 | 未實作 |
| 同一個介面選 GPU 或 NPU 執行，並記下哪些步驟退回 CPU | 未實作 |
