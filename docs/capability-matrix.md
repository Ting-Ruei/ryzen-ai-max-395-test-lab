# 能力表：GPU（HIP）與 NPU（XDNA2）

快照時間：2026-12-04 上午（UTC+8）。裝置：AMD Ryzen AI Max+ 395，GPU `gfx1151`／Radeon 8060S，
NPU XDNA2。**只依本 repo 已有的紀錄**，有新紀錄再更新。各框架的環境與版本見
[硬體與軟體矩陣](hardware-matrix.md)。

## 三種狀態怎麼判

| 狀態 | 判定 |
|---|---|
| 已驗證 | 本 repo 同時有：① 輸出與官方實作的標準答案一致 ② 公開資料上的檢索排序（向量、重排）或辨識正確率（OCR） ③ 延遲與吞吐 ④ 記憶體峰值 ⑤ 功耗 ⑥ 可重現的版本與指令 |
| 實驗性 | 有跑過或能編譯的實作，但上面的項目不齊（含只編譯、只跑一次、只做冒煙測試） |
| 未實作 | 本實驗室沒有可執行的實作，也沒有跑過。**不代表上游做不到** |

**目前沒有任何一格是「已驗證」**：本 repo 還沒有任何功耗量測。

## 模型 × 後端

| 模型 | GPU（HIP） | NPU：IRON＋XRT | NPU：HSA／ROCr | NPU：Artlite（只作對照） |
|---|---|---|---|---|
| Qwen3-Embedding-0.6B（向量） | **實驗性**：[TensorFold](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md)、[PyTorch](../results/pytorch-2.15.0-rocm10.2.0/qwen3-embedding-0.6b/README.md) | **實驗性**（紀錄待補） | **未實作** | **實驗性**（紀錄待補） |
| jina-embeddings-v5-omni-small（向量，只算文字部分） | **實驗性**，公開紀錄只到編譯：[TensorFold](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md)、[llama.cpp](../results/llama.cpp-hip-gfx1151/embedding-rerank-ocr-build/README.md) | **實驗性**（紀錄待補） | **未實作** | **實驗性**（紀錄待補） |
| jina-reranker-v3.5（重排） | **實驗性**，公開紀錄只到編譯：[llama.cpp](../results/llama.cpp-hip-gfx1151/embedding-rerank-ocr-build/README.md) | **未實作** | **未實作** | **未實作**（開發中，尚無結果） |
| OCR | **實驗性**。GLM-OCR 公開紀錄只到編譯：[llama.cpp](../results/llama.cpp-hip-gfx1151/embedding-rerank-ocr-build/README.md)。MinerU 3.4.4（重裝系統前的環境）：[完整評測](../results/mineru-3.4.4/omnidocbench/README.md)、[256 頁連續跑](../results/mineru-3.4.4/domain-256p/README.md) | **未實作** | **未實作** | **未實作** |

「紀錄待補」：本實驗室跑過，但紀錄還沒收進本 repo；補上前本頁不列數字，也請不要引用。
GPU 欄的 jina 向量、jina 重排與 OCR 另有較新的推論短測，同樣紀錄待補。

## 有公開紀錄的部分做到哪

| 模型／框架 | 對標準答案 | 排序／正確率 | 延遲與吞吐 | 記憶體 | 功耗 |
|---|---|---|---|---|---|
| Qwen3 向量／TensorFold HIP（BF16） | 對 CPU FP32，cosine 中位數 0.999912 | 繁中衛教 120 查詢，三項指標差 0.005 內 | 只記單次總時間 | 沒量 | 沒量 |
| Qwen3 向量／PyTorch ROCm（FP32、BF16） | 自編 36 向量達門檻 | 繁中衛教組達門檻；另兩組公開集缺 CPU 對照 | 只記單次整體時間 | 只有 PyTorch 配置器的數字 | 沒量 |
| jina 向量／TensorFold HIP | 沒跑推論（主機端測試 16/16、HIP 編譯通過） | 沒量 | 沒量 | 沒量 | 沒量 |
| jina 向量、jina 重排、GLM-OCR／llama.cpp HIP | 只編譯 | 沒量 | 沒量 | 沒量 | 沒量 |
| OCR／MinerU 3.4.4 | 沒有另做後端間的輸出對照 | OmniDocBench 1,651／1,651 頁完成，Overall 95.59 | 整批時間；256 頁平均每頁 4.101 秒（私有資料，無法由本 repo 重現）；沒有單頁延遲分布 | 只有用戶端 RSS 與伺服器紀錄的載入量 | 沒量 |

[硬體與軟體矩陣](hardware-matrix.md)裡舊系統 MinerU 列的 `validated-…` 字樣，指該工作當時
跑通並通過當時的檢查；本頁的「已驗證」多要求功耗等項目，兩者不是同一把尺。

## 平台基礎（不綁上表模型）

| 項目 | 狀態 | 紀錄 |
|---|---|---|
| GPU：HIP、PyTorch、Vulkan、ROCm 容器的小運算 | **實驗性**（冒煙測試） | [硬體與軟體矩陣](hardware-matrix.md) |
| NPU：IRON＋XRT 的 XRT 內建驗證、向量加法、BF16 矩陣乘、AXPY、Granite 4.2 3B 推論一次 | **實驗性**（冒煙測試；矩陣乘用較寬的容差，Granite 沒跟 CPU 比） | [XRT 與 IRON 紀錄](../results/xrt-2.21.75/npu2-iron-verification/README.md) |
| NPU：HSA／ROCr 執行路徑 | **未實作**（上機對照還沒跑，本 repo 沒有紀錄） | — |

## 整合層

| 功能 | 狀態 |
|---|---|
| TensorFold 的 NPU 後端 | **未實作** |
| 同一個介面選 GPU 或 NPU 執行，並記下哪些步驟退回 CPU | **未實作** |
