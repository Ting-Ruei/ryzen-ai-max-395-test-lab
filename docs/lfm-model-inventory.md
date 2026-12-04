# Liquid AI LFM：全系列型號盤點（2026-12-04）

## 結論

- 帶權重的直接 LFM 型號共 **58 款**：文字生成 35、視覺 9、編碼器與分類 6、音訊與多模態 5、
  向量與多向量 3。
- 狀態：只做了盤點，**盤點本身沒有下載權重、沒有執行推論**。規格、定位、執行方式都是上游公開
  資料（`UPSTREAM_REPORTED`），不是本實驗室實測。
- 沒找到獨立命名的 LFM cross-encoder 重排模型；重排走 ColBERT 多向量模型，不能說成
  cross-encoder。也沒找到專用的 OCR 模型；視覺款是影像文字模型。
- 實驗機上的兩個 LFM 量化檔是**第三方轉檔，不是 Liquid AI 官方 GGUF 倉庫的檔**（見下）。

## 怎麼盤的

向公開模型庫列出 Liquid AI 組織的全部倉庫（245 個），名稱以 LFM 開頭的 222 個；扣掉只是
轉檔／量化格式（GGUF、MLX、ONNX 等）和 LoRA 外掛權重後 59 個＝58 款模型＋1 個斷詞器資產。
`d1-*` 是同一家公司的另一個系列，不算在內。58 款的修訂碼、safetensors 權重大小、參數量都再
查過一次，全部相符。下面各表的 GiB 是官方原始權重，不是量化後大小。

## 向量、多向量、視覺與多模態（13 款，附上游說明）

下表型號名與修訂碼於 2026-12-04 向公開模型庫查過存在；授權欄都是 LFM Open License v1.0。

| 用途 | 型號（連到官方模型頁） | 修訂 | 上游說明摘要 |
|---|---|---|---|
| 向量 | [LFM2.5-Embedding-350M](https://huggingface.co/LiquidAI/LFM2.5-Embedding-350M) | `f35ae2c91d687658dbf1f2b449382f0b019b9808` | 約 3.54 億參數、BF16 權重約 0.709 GB；查詢與文件用不同提示 |
| 多向量檢索／重排 | [LFM2-ColBERT-350M](https://huggingface.co/LiquidAI/LFM2-ColBERT-350M) | `9d727d7964d3e4fd093a0f01c7287ae814264e31` | 約 3.53 億參數 |
| 多向量檢索／重排 | [LFM2.5-ColBERT-350M](https://huggingface.co/LiquidAI/LFM2.5-ColBERT-350M) | `9772bdf797255d8693b83e84aa98e9b2d36dd0be` | 約 3.53 億參數 |
| 視覺（前一代） | [LFM2-VL-450M](https://huggingface.co/LiquidAI/LFM2-VL-450M) | `d355d88bf86e5c7054230232120e573ca2238286` | 有 OCR 評測，建議窄任務微調 |
| 視覺（前一代） | [LFM2-VL-1.6B](https://huggingface.co/LiquidAI/LFM2-VL-1.6B) | `2c2e7f9b0f48a478d7d497ef1864519dfd3994cd` | 同上 |
| 視覺（前一代） | [LFM2-VL-3B](https://huggingface.co/LiquidAI/LFM2-VL-3B) | `97a81f5c18b73352134099952a4856e2553d42d7` | 同上 |
| 視覺 | [LFM2.5-VL-450M](https://huggingface.co/LiquidAI/LFM2.5-VL-450M) | `fc6221ca597f3315e4f82fc2df606783267b34ba` | 模型卡指出不適合細緻 OCR |
| 視覺 | [LFM2.5-VL-1.6B](https://huggingface.co/LiquidAI/LFM2.5-VL-1.6B) | `919fde3d022e3f90a4716006f993938ee8c2eb97` | 一般 OCR／文件理解 |
| 視覺 | [LFM2.5-VL-3B](https://huggingface.co/LiquidAI/LFM2.5-VL-3B) | `35a118d938ce6d123ac2d371649f24a8efb69058` | 主打整頁 OCR 與版面標註 |
| 圖片欄位抽取 | [LFM2.5-VL-450M-Extract](https://huggingface.co/LiquidAI/LFM2.5-VL-450M-Extract) | `7d5a831d8daf814b68020df161b4b026a836564d` | 依欄位規格把單張圖抽成 JSON，不等於整頁 OCR |
| 圖片欄位抽取 | [LFM2.5-VL-1.6B-Extract](https://huggingface.co/LiquidAI/LFM2.5-VL-1.6B-Extract) | `21073aa65b326c125ceb07d80fa08900bc2eb0d9` | 同上 |
| 視覺（新一代） | [LFM3-VL-2B](https://huggingface.co/LiquidAI/LFM3-VL-2B) | `2c4698d322e04fd09df81e41d9a21dbe88b438ea` | 約 19.2 億參數、BF16 權重約 3.836 GB；可讀文件、圖表、介面 |
| 泛用多模態 | [LFM3-Omni-2B](https://huggingface.co/LiquidAI/LFM3-Omni-2B) | `8a1db8d1217a2d50931d2b2e65038c9b362e2a83` | 讀影像、影片、音訊；不是專用 OCR |

純文字的抽取模型（`LFM2-350M-Extract`、`LFM2-1.2B-Extract`）不是影像 OCR，列在下面的文字生成。

## 文字生成（35 款）

官方參考做法：Transformers。

| 型號 | 參數 | 權重（GiB） | 修訂 |
|---|---:|---:|---|
| [LFM2-1.2B](https://huggingface.co/LiquidAI/LFM2-1.2B) | 1.170B | 2.18 | `40f3da0d0164` |
| [LFM2-1.2B-Extract](https://huggingface.co/LiquidAI/LFM2-1.2B-Extract) | 1.170B | 2.18 | `e68bdd9af162` |
| [LFM2-1.2B-Longevity](https://huggingface.co/LiquidAI/LFM2-1.2B-Longevity) | 1.170B | 2.18 | `9b4926c163b8` |
| [LFM2-1.2B-RAG](https://huggingface.co/LiquidAI/LFM2-1.2B-RAG) | 1.170B | 2.18 | `cdbd46d305e6` |
| [LFM2-1.2B-Tool](https://huggingface.co/LiquidAI/LFM2-1.2B-Tool) | 1.170B | 2.18 | `6d24c6b7471f` |
| [LFM2-2.6B](https://huggingface.co/LiquidAI/LFM2-2.6B) | 2.569B | 4.79 | `36ed799f7024` |
| [LFM2-2.6B-Exp](https://huggingface.co/LiquidAI/LFM2-2.6B-Exp) | 2.569B | 4.79 | `2251c8653426` |
| [LFM2-2.6B-Longevity](https://huggingface.co/LiquidAI/LFM2-2.6B-Longevity) | 2.569B | 4.79 | `05b12a8dc8a1` |
| [LFM2-2.6B-Transcript](https://huggingface.co/LiquidAI/LFM2-2.6B-Transcript) | 2.569B | 4.79 | `1b607be3f244` |
| [LFM2-24B-A2B](https://huggingface.co/LiquidAI/LFM2-24B-A2B) | 23.844B | 44.41 | `20052c41d2a7` |
| [LFM2-350M](https://huggingface.co/LiquidAI/LFM2-350M) | 0.354B | 0.66 | `f37d3f5c8c54` |
| [LFM2-350M-ENJP-MT](https://huggingface.co/LiquidAI/LFM2-350M-ENJP-MT)（翻譯） | 0.354B | 0.66 | `80367784d525` |
| [LFM2-350M-Extract](https://huggingface.co/LiquidAI/LFM2-350M-Extract) | 0.354B | 1.32 | `d99a6f06ea16` |
| [LFM2-350M-Math](https://huggingface.co/LiquidAI/LFM2-350M-Math) | 0.354B | 0.66 | `8eb8b7082859` |
| [LFM2-350M-PII-Extract-JP](https://huggingface.co/LiquidAI/LFM2-350M-PII-Extract-JP) | 0.354B | 0.66 | `c9d135815653` |
| [LFM2-700M](https://huggingface.co/LiquidAI/LFM2-700M) | 0.742B | 1.38 | `86f49fc9a380` |
| [LFM2-8B-A1B](https://huggingface.co/LiquidAI/LFM2-8B-A1B) | 8.340B | 15.53 | `7ed1404fdf50` |
| [LFM2.5-1.2B-Base](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Base) | 1.170B | 2.18 | `7453bca97ca1` |
| [LFM2.5-1.2B-Instruct](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct) | 1.170B | 2.18 | `b9d816ab510f` |
| [LFM2.5-1.2B-JP](https://huggingface.co/LiquidAI/LFM2.5-1.2B-JP) | 1.170B | 2.18 | `58ef35ca21bb` |
| [LFM2.5-1.2B-JP-202606](https://huggingface.co/LiquidAI/LFM2.5-1.2B-JP-202606) | 1.170B | 2.18 | `52b8b4475311` |
| [LFM2.5-1.2B-Thinking](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Thinking) | 1.170B | 2.18 | `fa4681e33c27` |
| [LFM2.5-2.6B](https://huggingface.co/LiquidAI/LFM2.5-2.6B) | 2.697B | 5.02 | `7141b56cd465` |
| [LFM2.5-2.6B-Base](https://huggingface.co/LiquidAI/LFM2.5-2.6B-Base) | 2.697B | 5.02 | `c57bdaed1ef1` |
| [LFM2.5-230M](https://huggingface.co/LiquidAI/LFM2.5-230M) | 0.230B | 0.43 | `40cb2ad3b304` |
| [LFM2.5-230M-Base](https://huggingface.co/LiquidAI/LFM2.5-230M-Base) | 0.230B | 0.43 | `9d2be5519834` |
| [LFM2.5-24B-A2B](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B) | 23.972B | 44.65 | `3dc4cd09c9a2` |
| [LFM2.5-24B-A2B-Base](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B-Base) | 23.972B | 44.65 | `9156f24f4a22` |
| [LFM2.5-350M](https://huggingface.co/LiquidAI/LFM2.5-350M) | 0.354B | 0.66 | `9921cd4d82c0` |
| [LFM2.5-350M-Base](https://huggingface.co/LiquidAI/LFM2.5-350M-Base) | 0.354B | 0.66 | `9960764e3089` |
| [LFM2.5-8B-A1B](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B) | 8.468B | 15.77 | `dd83f5cb02aa` |
| [LFM2.5-8B-A1B-Base](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B-Base) | 8.468B | 15.77 | `6cfb83b04b0f` |
| [LFM2.5-Encoder-350M-Diffusion](https://huggingface.co/LiquidAI/LFM2.5-Encoder-350M-Diffusion) | 0.354B | 1.32 | `5bb1c16fd598` |
| [LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B) | 1.729B | 3.22 | `f382538cba9c` |
| [LFM3-1.7B-Base](https://huggingface.co/LiquidAI/LFM3-1.7B-Base) | 1.729B | 3.22 | `52affabf8b04` |

## 編碼器與分類（6 款）

官方參考做法：Transformers（各自的任務類別）。

| 型號 | 參數 | 權重（GiB） | 修訂 |
|---|---:|---:|---|
| [LFM2.5-Encoder-230M](https://huggingface.co/LiquidAI/LFM2.5-Encoder-230M) | 0.230B | 0.86 | `0b649ad0c684` |
| [LFM2.5-Encoder-350M](https://huggingface.co/LiquidAI/LFM2.5-Encoder-350M) | 0.354B | 1.32 | `b886781f7c6f` |
| [LFM2.5-Encoder-350M-PII-Detector](https://huggingface.co/LiquidAI/LFM2.5-Encoder-350M-PII-Detector) | 0.355B | 1.32 | `b8c9cf3d2d6a` |
| [LFM2.5-Encoder-350M-Policy-Linter](https://huggingface.co/LiquidAI/LFM2.5-Encoder-350M-Policy-Linter) | 0.355B | 1.32 | `2a56cb94a708` |
| [LFM2.5-Encoder-350M-Prompt-Router](https://huggingface.co/LiquidAI/LFM2.5-Encoder-350M-Prompt-Router) | 0.355B | 1.32 | `35ca4a0469f1` |
| [LFM2.5-Encoder-350M-Spellchecker](https://huggingface.co/LiquidAI/LFM2.5-Encoder-350M-Spellchecker) | 0.357B | 0.66 | `4e2f724c1098` |

## 音訊（4 款）

官方參考做法：LFM2／2.5 用 `liquid-audio`；LFM3 用 Transformers 多模態介面。

| 型號 | 參數 | 權重（GiB） | 修訂 |
|---|---:|---:|---|
| [LFM2-Audio-1.5B](https://huggingface.co/LiquidAI/LFM2-Audio-1.5B) | 1.470B | 3.10 | `c798aad30dc3` |
| [LFM2.5-Audio-1.5B](https://huggingface.co/LiquidAI/LFM2.5-Audio-1.5B) | 1.470B | 3.39 | `95d7e5a0ca70` |
| [LFM2.5-Audio-1.5B-JP](https://huggingface.co/LiquidAI/LFM2.5-Audio-1.5B-JP) | 1.470B | 3.39 | `6c34b4d590f8` |
| [LFM3-Audio-2B](https://huggingface.co/LiquidAI/LFM3-Audio-2B) | 2.002B | 3.87 | `58b8831d765f` |

## 輔助倉庫（不算獨立模型）

| 倉庫 | 內容 | 授權 |
|---|---|---|
| [LFM2.5-1.2B-Instruct-smoltalk-LoRA](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-smoltalk-LoRA) | LoRA 外掛權重，22 MB，修訂 `decd00e34100` | Apache-2.0 |
| [LFM2-8B-A1B-smoltalk-LoRA](https://huggingface.co/LiquidAI/LFM2-8B-A1B-smoltalk-LoRA) | LoRA 外掛權重，273 MB，修訂 `b6bb2e6f6cda` | Apache-2.0 |
| [LFM2-Tokenizer](https://huggingface.co/LiquidAI/LFM2-Tokenizer) | 只有斷詞器，沒有權重 | 模型卡沒標 |

## 實驗機上兩個量化檔的來源

這兩個檔沒有留下來源紀錄；2026-12-04 用大小與 SHA-256 比對公開模型庫查出。

| 檔名 | bytes | SHA-256 | 逐位元組相同的公開來源 |
|---|---:|---|---|
| `LFM3-1.7B-Q8_0.gguf` | 1,846,238,784 | `da7e637cb41884232c6aa73393200491efae2b7033a840ca43cf662f105461e2` | [bartowski/LFM3-1.7B-GGUF](https://huggingface.co/bartowski/LFM3-1.7B-GGUF)，查核時版本 `9693095706f0` |
| `LFM2.5-1.2B-Instruct-Q8_0.gguf` | 1,246,254,304 | `b808eead8d6061f71990ab7b144c5ca6650fad219aa7acc407fe5fb26abf3dc2` | [unsloth/LFM2.5-1.2B-Instruct-GGUF](https://huggingface.co/unsloth/LFM2.5-1.2B-Instruct-GGUF)，查核時版本 `b01cc872e591`（檔頭也寫明由 Unsloth 量化） |

跟 Liquid AI 官方 GGUF 倉庫的同名檔不同（主分支歷史上每個有這個檔的版本都是同一個官方檔）：

| 官方倉庫 | bytes | SHA-256 |
|---|---:|---|
| `LiquidAI/LFM3-1.7B-GGUF` | 1,846,238,496 | `8f6b24182258205e9e01e21f1f24a1f208c1e8115578825d202ce39976af20b6` |
| `LiquidAI/LFM2.5-1.2B-Instruct-GGUF` | 1,246,253,888 | `f6b981dcb86917fa463f78a362320bd5e2dc45445df147287eedb85e5a30d26a` |

兩邊的權重內容是否一樣沒有比（只比了整個檔）。用這兩個檔量到的結果只代表這兩個第三方檔。

## 授權與執行方式

- 58 款中 57 款的倉庫附 LFM Open License v1.0 全文；`LFM2.5-24B-A2B-Base` 只有模型卡欄位
  標 `lfm1.0`，倉庫裡沒有授權全文檔。
- LFM Open License v1.0：商業使用有年營收 1,000 萬美元門檻，達門檻的商業使用不在授權
  範圍。使用或散布前要逐一讀各模型倉庫附的授權。
- 官方參考做法：向量用 Sentence Transformers；ColBERT 用 Sentence Transformers 的多向量
  編碼器或 PyLate；視覺模型用 Hugging Face Transformers。官方另列 GGUF、ONNX、MLX 等
  格式，是格式／量化變體，不是新的基礎型號。
- NPU：社群引擎 Artlite（版本 `1b3b0be`）的原始碼有 `lfm3` 架構，列出 LFM3-1.7B、
  LFM3-VL-2B、LFM3-Audio-2B、LFM3-Omni-2B 的 GGUF；沒有 LFM2／LFM2.5 的模型架構。這是讀
  原始碼得到的，本實驗室還沒在 NPU 上跑任何 LFM。

## 下一步

四層實測還沒開始（LFM3-1.7B 只在判斷題上跑過）。先用處理器照官方參考做法建立標準答案，再
決定各用途取哪個型號。
