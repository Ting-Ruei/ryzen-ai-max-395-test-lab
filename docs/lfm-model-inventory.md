# Liquid AI LFM：向量、重排與視覺 OCR 型號盤點（2026-12-04）

## 結論

- 狀態：只做了盤點，**沒有下載權重、沒有執行推論**。以下規格與定位都是上游公開資料
  （`UPSTREAM_REPORTED`），不是本實驗室實測。
- 沒找到獨立命名的 LFM cross-encoder 重排模型；重排走 ColBERT 多向量模型，不能說成
  cross-encoder。

## 型號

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

純文字的抽取模型（`LFM2-350M-Extract`、`LFM2-1.2B-Extract`）不是影像 OCR，沒列。

## 授權與執行方式

- LFM Open License v1.0：商業使用有年營收 1,000 萬美元門檻，達門檻的商業使用不在授權
  範圍。使用或散布前要逐一讀各模型倉庫附的授權。
- 官方參考做法：向量用 Sentence Transformers；ColBERT 用 Sentence Transformers 的多向量
  編碼器或 PyLate；視覺模型用 Hugging Face Transformers。官方另列 GGUF、ONNX、MLX 等
  格式，是格式／量化變體，不是新的基礎型號。

## 下一步

四層實測還沒開始。先用處理器照官方參考做法建立標準答案，再決定 OCR 的幾種用途各取哪個
型號。
