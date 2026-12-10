# 能力表：GPU（HIP）與 NPU（XDNA2）

快照時間：2026-12-04 約 11 時半（UTC+8）；大模型各列與停用範圍 2026-12-07 更新，Qwen4-35B-A3B 列與 jina 重排的 NPU 結果 2026-12-10 補上。裝置：AMD Ryzen AI Max+ 395，GPU `gfx1151`／Radeon 8060S，
NPU XDNA2。狀態依本 repo 已有的紀錄；少數標「尚無公開紀錄」的格子是本實驗室跑過、紀錄
還沒寫好的。各框架的環境與版本見[硬體與軟體矩陣](hardware-matrix.md)。

三張表回答三件事：

1. [模型 × 四層](#模型--四層)：每個模型走到哪一層（參考實作、AMD 原生、開源框架、TensorFold）。
2. [模型 × 執行路徑](#模型--執行路徑)：GPU 和 NPU 的哪條路能用。
3. [各實作的驗收證據](#各實作的驗收證據)：六項驗收逐項打勾。

**狀態**回答「這條路算得對不對、重跑穩不穩」；**驗收項**回答「哪幾項量過」。已驗證不代表
六項都量過。

## 狀態怎麼判

| 狀態 | 判定 |
|---|---|
| 已驗證 | 三項都要：① 對標準答案（同一模型在處理器上的 FP32 結果）通過 ② 紀錄寫明同一輸入重跑結果一致 ③ 有公開紀錄 |
| 實驗性 | 本實驗室跑過或能編譯，但上面三項不齊（含只跑一次、只編譯、只做冒煙測試） |
| 未實作 | 本實驗室沒有可執行的實作，也沒有跑過。**不代表上游做不到** |
| 未測 | 只用在四層表：本實驗室還沒跑。**不代表跑不起來** |
| 不支援 | 在目前環境試過、確認不能用（寫原因；環境換版後可能改變） |

通過的門檻：向量是 cosine 中位數 ≥0.99 且第五百分位 ≥0.98；重排是每一組的完整排序都相同。
**通過與重跑一致只涵蓋紀錄列的輸入**：目前已驗證的都只用幾十筆公開授權或自編的輸入。向量的
重跑在同一程序內（重新載入沒驗）；重排跨兩次載入或兩個程序。長時間穩定都沒驗。

## 模型 × 四層

| 層 | 指什麼 |
|---|---|
| 1 基本能跑 | 官方參考做法（Transformers／官方範例，處理器即可）跑得出正確結果，當這個模型的標準答案。這一層沒有「對標準答案」可比，已驗證＝重跑一致＋有公開紀錄 |
| 2 AMD 原生框架 | ROCm（PyTorch ROCm、MIGraphX）、Ryzen AI 軟體／Lemonade、IRON＋XRT（NPU） |
| 3 開源框架 | llama.cpp（HIP 版或只用 CPU）、vLLM（ROCm）、Artlite（NPU） |
| 4 TensorFold | TensorFold 原生支援，或改造後支援 |

每格寫「裝置與做法：狀態」，點狀態看證據。沒寫到的框架就是沒測。

| 模型 | 1 基本能跑 | 2 AMD 原生框架 | 3 開源框架 | 4 TensorFold |
|---|---|---|---|---|
| **大模型（六款）** | | | | |
| Qwen3.8-27B | 未測 | 未測 | GPU llama.cpp：[實驗性](../results/llama.cpp-b12957/lfm3-1.7b-structured-decision/README.md)<br>CPU llama.cpp：[實驗性](../results/llama.cpp-b12957/lfm3-1.7b-structured-decision/README.md) | 未測 |
| Qwen3.8-Flash-Next | 未測 | 未測 | CPU llama.cpp：[實驗性](../results/llama.cpp-b12957/lfm3-1.7b-structured-decision/README.md) | 未測 |
| Inkling 2 Mini | 未測 | 未測 | CPU llama.cpp：[實驗性](../results/llama.cpp-b12957/lfm3-1.7b-structured-decision/README.md) | 未測 |
| Nemotron 3.5 Bolt | 未測 | 未測 | CPU llama.cpp：[實驗性](../results/llama.cpp-b12957/lfm3-1.7b-structured-decision/README.md) | 未測 |
| Nemotron 3.5 Super | 未測 | 未測 | CPU llama.cpp：[實驗性](../results/llama.cpp-b12957/lfm3-1.7b-structured-decision/README.md) | 未測 |
| Qwen4-35B-A3B | 未測 | 未測 | CPU llama.cpp：[實驗性](../results/llama.cpp-b12957/lfm3-1.7b-structured-decision/README.md) | 未測 |
| **LFM 系列**（小模型，整個系列都試；全系列 58 款見[盤點](lfm-model-inventory.md)） | | | | |
| 文字：LFM3-1.7B | 未測 | 未測 | CPU llama.cpp：[實驗性](../results/llama.cpp-b12957/lfm3-1.7b-structured-decision/README.md)<br>GPU llama.cpp：實驗性（尚無公開紀錄） | 未測 |
| 判斷模型：d1-2B（Liquid AI 出的、同一份 LFM 授權，名稱不帶 LFM） | 未測 | 未測 | CPU llama.cpp：[實驗性](../results/llama.cpp-b12957/lfm3-1.7b-structured-decision/README.md) | 未測 |
| 文字其他款（含 LFM2.5-1.2B-Instruct，[清單](lfm-model-inventory.md)） | 未測 | 未測 | 未測 | 未測 |
| 向量：[LFM2.5-Embedding-350M](lfm-model-inventory.md) | 未測 | 未測 | 未測 | 未測 |
| 多向量檢索：[LFM2-ColBERT-350M、LFM2.5-ColBERT-350M](lfm-model-inventory.md) | 未測 | 未測 | 未測 | 未測 |
| 視覺：[LFM2-VL 三款、LFM2.5-VL 三款與兩款 Extract、LFM3-VL-2B](lfm-model-inventory.md) | 未測 | 未測 | 未測 | 未測 |
| 多模態：[LFM3-Omni-2B](lfm-model-inventory.md) | 未測 | 未測 | 未測 | 未測 |
| 音訊：[四款](lfm-model-inventory.md) | 未測 | 未測 | 未測 | 未測 |
| 編碼器與分類：[六款](lfm-model-inventory.md) | 未測 | 未測 | 未測 | 未測 |
| **本來就要用的工具：向量、重排、OCR** | | | | |
| jina-embeddings-v5-omni-small（只算文字） | CPU：[實驗性](../results/pytorch-2.15.0-rocm10.2.0/jina-embeddings-v5-omni-small/README.md) | GPU PyTorch：[實驗性](../results/pytorch-2.15.0-rocm10.2.0/jina-embeddings-v5-omni-small/README.md)<br>NPU IRON：[**已驗證**](../results/iron-de1a549/npu2-embeddings/README.md) | GPU llama.cpp：[實驗性](../results/gpu-service-smoke/jina-and-glm-ocr/README.md)<br>NPU Artlite：[**已驗證**](../results/artlite-1b3b0be/npu2-embeddings/README.md) | GPU：實驗性（[公開紀錄](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md)只到編譯） |
| jina-reranker-v3.5 | CPU：[**已驗證**](../results/pytorch-2.15.0-rocm10.2.0/jina-reranker-v3.5/README.md) | GPU PyTorch：[**已驗證**](../results/pytorch-2.15.0-rocm10.2.0/jina-reranker-v3.5/README.md)<br>NPU IRON：[**已驗證**](../results/iron-de1a549/npu2-jina-reranker-v3.5/README.md)（≤2,048 詞元） | GPU llama.cpp：[實驗性](../results/llama.cpp-hip-gfx1151/embedding-rerank-ocr-build/README.md)（只編譯） | GPU：[**已驗證**](../results/tensorfold-eb3c129b/jina-reranker-v3.5/README.md)<br>NPU：[**已驗證**](../results/iron-de1a549/npu2-jina-reranker-v3.5/README.md)（≤2,048 詞元） |
| Qwen3-Embedding-0.6B | CPU：[實驗性](../results/pytorch-2.15.0-rocm10.2.0/qwen3-embedding-0.6b/README.md) | GPU PyTorch：[實驗性](../results/pytorch-2.15.0-rocm10.2.0/qwen3-embedding-0.6b/README.md)<br>NPU IRON：[實驗性](../results/iron-de1a549/npu2-embeddings/README.md) | NPU Artlite：[實驗性](../results/artlite-1b3b0be/npu2-embeddings/README.md) | GPU：[實驗性](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md) |
| Qwen3-Reranker-0.6B | CPU：實驗性（尚無公開紀錄） | 未測 | 未測 | 未測 |
| GLM-OCR | 未測 | 未測 | GPU llama.cpp：[實驗性](../results/gpu-service-smoke/jina-and-glm-ocr/README.md) | 未測 |
| dots.mocr | 未測 | GPU PyTorch：[實驗性](../results/pytorch-2.15.0-rocm10.2.0/dots.mocr/README.md) | 未測 | 未測 |

### 沒到已驗證的原因

- **Qwen3.8-27B**：llama.cpp 在 GPU 上跑完一輪 150 題私有判斷題（不思考）；開思考的生成中多次整機
  [硬重置](../incidents/2026-12-04-data-fabric-sync-flood.md)（原因未查明），之後 GPU 上逐字產生文字的工作（含讀圖認字）
  一律暫停。處理器版只用自編暖身試過。沒有第 1 層的標準答案可比，也沒有重跑比對。
- **Inkling 2 Mini**：處理器版跑完一輪判斷題。沒有標準答案、沒有重跑比對。
- **Qwen3.8-Flash-Next**：處理器版判斷題跑兩輪，150 題輸出相同；沒有第 1 層的標準答案可比。
- **Nemotron 3.5 Bolt、Nemotron 3.5 Super**：處理器版各跑完一輪判斷題，沒有標準答案、沒有重跑比對。
- **Qwen4-35B-A3B**：用第三方量化檔，處理器版跑完一輪判斷題。沒有標準答案、沒有重跑比對。
- **LFM3-1.7B、d1-2B**：只用判斷題跑過，沒有標準答案、沒有重跑比對。LFM3-1.7B 的 GPU 那輪
  跑到一部分就停了，紀錄還沒公開。LFM3-1.7B 用的是第三方轉的量化檔，不是官方檔。
- **其他 LFM**：全系列只查了公開資料上的[名單](lfm-model-inventory.md)，沒有照它跑過。
- **jina 向量**：處理器、PyTorch、llama.cpp 都沒做重跑比對。TensorFold 本機已跑過一批，公開
  紀錄還沒寫。
- **jina 重排**：llama.cpp 只編譯過，沒有載入模型。TensorFold 的程式修改還沒公開、也沒有第二方
  複審。
- **Qwen3 向量**：各實作都沒做重跑比對；NPU 兩條路的空字串輸入偏低。
- **Qwen3 重排**：只有處理器標準答案；GPU 對照沒做完。
- **GLM-OCR**：只有 1 張合成表單，5 欄對 4 欄（少回總額欄位）；沒有處理器參考。
- **dots.mocr**：只有 1 張合成表單，5 欄對 4 欄（總額值錯）；沒有處理器參考。

## 模型 × 執行路徑

| 模型 | GPU（HIP） | NPU：IRON＋XRT | NPU：HSA／ROCr | NPU：Artlite（只作對照） |
|---|---|---|---|---|
| Qwen3-Embedding-0.6B（向量） | 實驗性 | 實驗性 | 未實作 | 實驗性 |
| jina-embeddings-v5-omni-small（向量，只算文字部分） | 實驗性 | **已驗證** | 未實作 | **已驗證** |
| jina-reranker-v3.5（重排） | **已驗證** | **已驗證**（≤2,048 詞元） | 未實作 | 未實作（開發中，尚無結果） |
| OCR | 實驗性 | 未實作 | 未實作 | 未實作 |

## 各實作的驗收證據

這一節只列向量、重排、OCR；大模型和 LFM 文字款還沒逐項整理。

勾（✓）代表公開紀錄裡**量過**，不代表過了某個門檻；「—」是沒有。

| 欄位 | 打勾條件 |
|---|---|
| 輸出 | 和處理器標準答案比過輸出數值 |
| 排序／正確率 | 有檢索排序指標，或辨識正確率 |
| 延遲吞吐 | 有時間數字（單次也算，單次只能當紀錄、不是效能基準） |
| 記憶體 | 有任何一種記憶體量測（框架配置器、程序常駐、GTT） |
| 功耗 | 有功耗量測 |
| 指令 | 照公開紀錄的指令、只用公開拿得到的程式，就能重做出這個結果 |

**功耗目前沒有任何一列有**（NPU 功耗的[讀法](../results/linux-7.0.0-44/npu-power-telemetry/README.md)
和[量測工具](../scripts/system/README.md#measure)已經有了，還沒用在任何一列）。

### Qwen3-Embedding-0.6B

| 實作 | 狀態 | 重跑 | 輸出 | 排序／正確率 | 延遲吞吐 | 記憶體 | 功耗 | 指令 | 紀錄 |
|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|---|
| GPU：TensorFold HIP（BF16） | 實驗性 | 沒做 | ✓ | ✓ | ✓ | — | — | — | [TensorFold](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md) |
| GPU：PyTorch（FP32、BF16） | 實驗性 | 沒做 | ✓ | ✓ | ✓ | ✓ | — | — | [PyTorch](../results/pytorch-2.15.0-rocm10.2.0/qwen3-embedding-0.6b/README.md) |
| NPU：IRON＋XRT | 實驗性 | 沒做（只比一次） | ✓ | — | ✓ | — | — | — | [IRON](../results/iron-de1a549/npu2-embeddings/README.md) |
| NPU：Artlite（Q8_0） | 實驗性 | 沒做（有效比對一次） | ✓ | ✓ | ✓ | ✓ | — | — | [Artlite](../results/artlite-1b3b0be/npu2-embeddings/README.md) |

限制：PyTorch 的排序只有一個公開集有完整處理器對照；Artlite 的排序只有 8 題合成。

### jina-embeddings-v5-omni-small（文字）

| 實作 | 狀態 | 重跑 | 輸出 | 排序／正確率 | 延遲吞吐 | 記憶體 | 功耗 | 指令 | 紀錄 |
|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|---|
| GPU：PyTorch（FP32、BF16） | 實驗性 | 沒做 | ✓ | ✓ | ✓ | ✓ | — | — | [PyTorch](../results/pytorch-2.15.0-rocm10.2.0/jina-embeddings-v5-omni-small/README.md) |
| GPU：llama.cpp HIP 服務（F16） | 實驗性 | 沒做 | ✓ | — | ✓ | ✓ | — | — | [服務短測](../results/gpu-service-smoke/jina-and-glm-ocr/README.md) |
| GPU：TensorFold HIP | 實驗性（公開紀錄只到編譯） | — | — | — | — | — | — | — | [TensorFold](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md) |
| NPU：IRON＋XRT | **已驗證** | 同程序 3 輪逐位元相同 | ✓ | — | ✓ | — | — | — | [IRON](../results/iron-de1a549/npu2-embeddings/README.md) |
| NPU：Artlite（F16、Q8_0） | **已驗證** | 同程序 3 輪逐位元相同 | ✓ | — | ✓ | — | — | — | [Artlite](../results/artlite-1b3b0be/npu2-embeddings/README.md) |

IRON 那份紀錄的標準答案當時沒有為這個模型另訂門檻，本表套用上面的向量門檻
（實測中位數 0.999722、第五百分位 0.999620）。公開檢索集指標目前只有處理器與 PyTorch 有。

### jina-reranker-v3.5

| 實作 | 狀態 | 重跑 | 輸出 | 排序／正確率 | 延遲吞吐 | 記憶體 | 功耗 | 指令 | 紀錄 |
|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|---|
| GPU：PyTorch（FP32、BF16） | **已驗證** | 分兩次載入，27／27 分數相同 | ✓ | ✓ | ✓ | ✓ | — | — | [PyTorch](../results/pytorch-2.15.0-rocm10.2.0/jina-reranker-v3.5/README.md) |
| GPU：PyTorch 服務（BF16） | **已驗證** | 分數跟另一程序的 BF16 完全相同 | ✓ | ✓ | ✓ | ✓ | — | — | [服務短測](../results/gpu-service-smoke/jina-and-glm-ocr/README.md) |
| GPU：TensorFold HIP（BF16） | **已驗證** | 同程序 3 輪、兩個程序逐位元相同 | ✓ | ✓ | ✓ | ✓ | — | — | [TensorFold](../results/tensorfold-eb3c129b/jina-reranker-v3.5/README.md) |
| NPU：IRON＋XRT（高精度，≤2,048 詞元） | **已驗證** | 換一版伺服器重新載入，36／36 分數相同 | ✓ | ✓ | ✓ | ✓ | — | — | [NPU](../results/iron-de1a549/npu2-jina-reranker-v3.5/README.md) |
| GPU：llama.cpp HIP | 實驗性（只編譯） | — | — | — | — | — | — | — | [HIP 編譯](../results/llama.cpp-hip-gfx1151/embedding-rerank-ocr-build/README.md) |

重排分數會隨同一請求裡的候選清單而變（逐篇單送與整批送不同），比較時要用同一份清單。

### OCR

| 實作 | 狀態 | 重跑 | 輸出 | 排序／正確率 | 延遲吞吐 | 記憶體 | 功耗 | 指令 | 紀錄 |
|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|---|
| GPU：GLM-OCR，llama.cpp HIP 服務 | 實驗性 | 沒做 | — | ✓ | ✓ | ✓ | — | — | [服務短測](../results/gpu-service-smoke/jina-and-glm-ocr/README.md) |
| GPU：dots.mocr，PyTorch（BF16） | 實驗性 | 沒做 | — | ✓ | ✓ | ✓ | — | — | [dots.mocr](../results/pytorch-2.15.0-rocm10.2.0/dots.mocr/README.md) |
| GPU：MinerU 3.4.4（重裝系統前的環境） | 實驗性 | 沒做 | — | ✓ | ✓ | ✓ | — | ✓ | [完整評測](../results/mineru-3.4.4/omnidocbench/README.md)、[256 頁連續跑](../results/mineru-3.4.4/domain-256p/README.md) |

[硬體與軟體矩陣](hardware-matrix.md)裡舊系統 MinerU 列的 `validated-…` 字樣，指該工作當時
跑通並通過當時的檢查，跟本頁的「已驗證」不是同一把尺。MinerU 的「指令」只指完整評測那份。

## 平台基礎（不綁上表模型）

| 項目 | 狀態 | 紀錄 |
|---|---|---|
| GPU：HIP、PyTorch、Vulkan、ROCm 容器的小運算 | 實驗性（冒煙測試） | [硬體與軟體矩陣](hardware-matrix.md) |
| NPU：IRON＋XRT 的 XRT 內建驗證、向量加法、BF16 矩陣乘、AXPY、Granite 4.2 3B 推論一次 | 實驗性（冒煙測試；矩陣乘用較寬的容差，Granite 沒跟 CPU 比） | [XRT 與 IRON 紀錄](../results/xrt-2.21.75/npu2-iron-verification/README.md) |
| NPU：HSA／ROCr 執行路徑（核心 7.0） | 不支援（輸出正確，但每次執行都觸發核心 NPU 驅動錯誤） | [HSA 後端紀錄](../results/mlir-aie-78f56f0/npu2-hsa-backend/README.md) |

## 整合層

| 功能 | 狀態 |
|---|---|
| TensorFold 的 NPU 後端 | 實驗性：重排模型[在 NPU 上跑過](../results/iron-de1a549/npu2-jina-reranker-v3.5/README.md)；向量模型的公開紀錄只到[測試替身](../results/tensorfold-eb3c129b/npu-backend-test-double/README.md)；程式還沒公開 |
| 同一個介面選 GPU 或 NPU 執行，並記下哪些步驟退回 CPU | 未實作 |
