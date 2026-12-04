# Jina Embeddings v5 Omni Small Retrieval：文字向量 CPU／GPU 對照（2026-12-04）

## 結論
- 狀態：`experimental`
- 一句話結果：36 筆文字輸入（9 個查詢、27 篇文件）產生完整 1,024 維 CPU FP32 正本與 GPU FP32／BF16 輸出；GPU FP32 對 CPU FP32 的向量餘弦中位數為 0.999999999999，BF16 中位數為 0.999951。
- 適用情境：固定模型版本、文字模態、同一批輸入的 CPU／GPU embedding 數值回歸比對。
- 不適用情境：不能據此宣稱長時間穩定性、其他硬體效能或商用使用權；公開檢索集結果另見下一節。

## 固定模型與設定
| 項目 | 值 |
|---|---|
| 模型／版本 | `jinaai/jina-embeddings-v5-omni-small-retrieval`／`4455cbe8537dd9a474ca5b8a536e423ce476b580` |
| 授權 | CC BY-NC 4.0（非商用） |
| 任務／模態 | retrieval／文字 |
| 前綴 | 查詢 `Query: `；文件 `Document: ` |
| pooling／正規化 | 使用模型 `embed` 內建最後 token pooling 與 L2 正規化；不外加處理 |
| 輸出維度 | 完整 1,024 維，無 Matryoshka 截短 |
| 序列長度 | 模型卡上限 32,768；本次固定 512，padding 與 truncation 開啟 |
| 測試輸入 | 36 筆（9 query／27 document）；SHA-256 `f59c23bf74267c01d668d515c2b5bc15ffb03305f9da83b5e1ed15a753729b04` |
| source commit | 無；程式尚未併入公開版本 |

## 固定環境
| 項目 | 值 |
|---|---|
| GPU | AMD Radeon 8060S Graphics |
| ROCm／HIP | ROCm 10.2.0／HIP 7.17.26434 |
| Python／套件 | Python 3.14.10；PyTorch 2.15.0+rocm10.2.0；Transformers 5.1.0；NumPy 2.3.5；Pillow 13.0.0 |
| Python 管理 | uv；PyTorch 由共享 ROCm 套件環境提供 |

## 處理器相容性與回退
模型卡使用 `AutoProcessor`。Transformers 4.57.3 因缺少 torchvision 而無法建立其影片元件；升至 Transformers 5.1.0 後，未使用的影片處理器分支仍因 `NoneType` 錯誤而失敗。嘗試的 torchvision 0.29.2 wheel 與目前 ROCm PyTorch 不相容（匯入時缺少 `torchvision::nms`），因此已用 uv 移除。

成功執行仍在 GPU 排程程序內嘗試 `AutoProcessor`，然後改用 Transformers `TokenizersBackend` 的文字 tokenizer 路徑。文字輸入只會送至 tokenizer；模型 `embed`、前綴、池化與向量正規化均照模型卡保留。**完整 AutoProcessor 實例的逐筆輸出等值未直接量測**，因為本機無法建立該實例；結果不應描述為完整多模態處理器驗收。

## 結果
下列餘弦比對均以 36/36 筆、每筆 1,024 維為分母。

| 比較 | cosine min | P5 | median | max absolute difference |
|---|---:|---:|---:|---:|
| GPU FP32 對 CPU FP32 | 0.9999999999984555 | 0.9999999999985185 | 0.9999999999989968 | 2.8871×10⁻⁷ |
| GPU BF16 對 CPU FP32 | 0.9999202924475029 | 0.9999355326144066 | 0.9999513598308898 | 0.00230247 |

CPU 與 GPU FP32 輸出範數皆約為 1；BF16 輸出範數介於 0.996527–1.002192。BF16 僅呈現精度量化結果，沒有外加正規化。

單次 embedding 階段（36 筆、batch 4）耗時：CPU FP32 134.077 秒、GPU FP32 2.051 秒、GPU BF16 0.458 秒。這是載入模型後的一次執行，不是延遲／吞吐基準。PyTorch allocator 峰值 allocated/reserved：GPU FP32 3,023,901,696／3,122,659,328 bytes，BF16 1,554,484,224／3,435,134,976 bytes；未量測 CPU RSS、系統 GTT、功耗或重複執行分布。

## 失敗與限制
- 前兩次排程程序分別在 `AutoProcessor` 影片相依性載入及 Transformers 5.1.0 影片處理器映射處中止；兩次模型皆正常關閉。第三次在同一排程程序中改用文字 tokenizer，CPU、GPU FP32、GPU BF16 全部完成並關閉模型。
- 本節只有自編合成向量；公開檢索集指標見下一節。沒有長時間穩定性或其他設備對照。
- 模型載入為文字模態，程序中有 595,779,584 個 FP32 參數；不代表模型完整多模態架構的載入規模。
- 輸出共 9 個檔案（6 JSON、3 NPZ），全部可解析／讀取，零位元組 0/9；CPU FP32 與 GPU 輸出均保存，可供後續 TensorFold／NPU 比對。

## 重現方式與來源
成功工作在一個前景排程程序中依序跑 CPU FP32、GPU FP32、GPU BF16；本機保存的程式介面為 `run_jina_embedding_bundle.py`，輸入固定 SHA-256 如上。官方來源：[模型頁](https://huggingface.co/jinaai/jina-embeddings-v5-omni-small-retrieval)。執行日期：2026-12-04（CST）。

## Jina Embeddings v5 Omni Small Retrieval：公開檢索集 CPU／GPU 對照

### 結論
- 狀態：`experimental`
- 一句話結果：702 個查詢、5,830 篇公開文件均取得 CPU FP32、GPU FP32、GPU BF16 的完整檢索分數；GPU FP32 三組指標四位小數均與 CPU FP32 相同，BF16 最大指標差為 −0.0027。
- 適用情境：同一固定模型、同一公開測試集、同一文字前處理設定下比較 CPU FP32 與 GPU FP32／BF16 檢索回歸。
- 不適用情境：不能據此宣稱不同模型孰優、服務吞吐、其他硬體速度或商用使用權。

### 固定設定與資料
| 項目 | 值 |
|---|---|
| 模型／revision | `jinaai/jina-embeddings-v5-omni-small-retrieval`／`4455cbe8537dd9a474ca5b8a536e423ce476b580` |
| 授權 | CC BY-NC 4.0（非商用） |
| 公開集 | 繁中衛教 120 查詢／1,264 文件；MIRACL 中文 393／3,786；MEDIQA 英文醫學 189／780 |
| 來源 manifest SHA-256 | `64c8a808533de2d58c73626433436f3e37e6414ac0206214fa3ab91ea54c9b20` |
| 前綴與文件 | 查詢 `Query: `；文件 `Document: `；文件為標題、換行、內文，無標題時只有內文 |
| pooling／正規化 | 官方 `model.embed` 最後 token pooling 與 L2 正規化；不外加正規化 |
| 向量維度 | 完整 1,024 維 |
| 長度規則 | `max_length=8192` token，從右側截斷、保留文件開頭與標題；未來跨後端應沿用 |

本次執行固定 `OPENBLAS_NUM_THREADS=1`、`OMP_NUM_THREADS=16`、`MKL_NUM_THREADS=16`、`OMP_WAIT_POLICY=PASSIVE`；PyTorch 執行緒 16、inter-op 執行緒 1。三組依序完成，每組輸出與評分寫檔、sync 後才進下一組；一個模型程序載入一次並於結束時關閉。

### 檢索指標
分母為每列查詢數，使用[公開檢索測試集](../../../docs/public-retrieval-testset.md)的算分腳本 `score.py`；三組 CPU／GPU 各精度缺失查詢均為 0。

| 子集 | 查詢數 | CPU FP32 Recall／nDCG／MRR | GPU FP32 | GPU BF16 | BF16 相對 CPU 最大差 |
|---|---:|---|---|---|---:|
| 繁中衛教 | 120 | 0.9833／0.8960／0.8671 | 0.9833／0.8960／0.8671 | 0.9833／0.8959／0.8670 | −0.0001 |
| MIRACL 中文 | 393 | 0.9796／0.8152／0.8047 | 0.9796／0.8152／0.8047 | 0.9796／0.8150／0.8039 | −0.0008 |
| MEDIQA 英文醫學 | 189 | 0.9816／0.8620／0.8692 | 0.9816／0.8620／0.8692 | 0.9816／0.8596／0.8665 | −0.0027 |

GPU FP32 三組三項指標與 CPU FP32 在 702/702 個查詢上四位小數相同。這些是固定資料上的一次檢索評估，不是模型間品質比較；來源資料的人工標註限制見測試集 README。

### 長文件、時間與記憶體
MEDIQA 文件最長為 11,042 token，780 篇中有 4 篇超過固定的 8,192-token 上限，故由右側截斷；其餘兩組沒有文件被截斷。各組單次 embedding 階段（查詢加文件，不含完整服務吞吐測試）耗時：繁中衛教 CPU／GPU FP32／GPU BF16 為 1,612／116／37 秒；MIRACL 為 2,817／199／67 秒；MEDIQA 為 3,015／383／81 秒。單次樣本，不作跨設備通用速度結論。

PyTorch allocator 全程峰值：GPU FP32 allocated／reserved 最高 14,572,357,120／26,027,753,472 bytes；GPU BF16 最高 2,387,409,920／2,891,970,608 bytes。這不是完整系統 GTT 或程序 RSS；未量測功耗與長期穩定性。

### tokenizer regex 警告檢查
先前的警告屬於 **Jina reranker tokenizer**，不是本次向量模型使用的 embedding tokenizer。以 reranker tokenizer、只比較 token IDs（不載入模型、不重跑推論），在三組實際查詢／文件字串共 6,532 筆中，修正 regex 後有 21 筆 token 序列改變：繁中衛教 10/1,384、MIRACL 8/4,179、MEDIQA 3/969。因此它會影響該 reranker tokenizer 的分詞；這項診斷未改變本次向量模型的 tokenization 或檢索分數。Transformers 5.1.0 的 `AutoTokenizer.from_pretrained(..., fix_mistral_regex=True)` 在此 tokenizer 回報重複關鍵字錯誤；改依同版 Transformers 的 regex 修正邏輯，作用於 tokenizer 副本完成 ID 比較。

### 重現與限制
模型版本、輸入 checksums、CPU／GPU 向量、完整 retrieval `run.jsonl`、評分結果與每組進度摘要已保存；所有 702 個查詢均有分數。完整多模態 `AutoProcessor` 的未用影片分支仍未驗證，本次使用先前驗收的文字 tokenizer 路徑。執行推論的程式尚未公開；資料來源及各自授權見[公開檢索測試集](../../../docs/public-retrieval-testset.md)。
