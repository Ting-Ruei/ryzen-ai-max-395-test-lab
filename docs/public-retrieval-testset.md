# 公開授權的中英小型檢索測試集（2026-12-04）

## 結論

- 狀態：`validated`（只指資料建置與算分。寫這份時還沒有跑任何模型；同日稍後用它做的向量比較見 [TensorFold HIP](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md) 與 [PyTorch](../results/pytorch-2.15.0-rocm10.2.0/qwen3-embedding-0.6b/README.md) 紀錄；重排還沒有）
- 一句話結果：用可再散布且可商用的公開資料組出 702 個查詢（中文 513、英文 189），重建一次 17 個資料檔逐位元相同。
- 適用情境：比較**同一個**向量或重排模型換硬體／後端後，檢索品質有沒有掉。
- 不適用情境：比哪個模型比較好（反例多數沒人判過，題數有限）。

## 固定環境

| 項目 | 值 |
|---|---|
| APU／GPU | AMD Ryzen AI Max+ 395（只用 CPU） |
| OS／kernel | Ubuntu 26.04.1 LTS／7.0.0-44-generic |
| Python | 3.14，只用標準函式庫 |
| ROCm／HIP、framework、model | 不適用 |

## 安裝與執行

建置與算分腳本和 `manifest.json` 在 [scripts/testsets/public-retrieval/](../scripts/testsets/public-retrieval/)；資料檔沒放進本 repo，用腳本重建。
原始下載快照不放（含沒收進測試集的篇目）。

```
python3 -I scripts/testsets/public-retrieval/build.py --raw <下載目錄> --out <輸出目錄> [--snapshot <快照目錄>]
python3 -I scripts/testsets/public-retrieval/score.py --subset-dir <子集> --run run.jsonl --mode retrieval|rerank
```

下載檔的 sha256 釘在 [source_pins.json](../scripts/testsets/public-retrieval/source_pins.json)。抽樣亂數種子 20261203，每個子集用「種子:子集名」初始化。

## 測試資料

公開。每個查詢另附 30 個重排候選（順序打亂），另有 21 筆自編邊界輸入（CC0-1.0）。

| 子集 | 查詢 | 語料篇數 | 來源與授權 |
|---|---:|---:|---|
| zh_tw_health（繁中衛生闢謠） | 120 | 1,264 | 臺灣政府開放資料 17148、43338（政府資料開放授權條款第 1 版），2026-12-03 快照 |
| zh_miracl（中文維基段落） | 393 | 3,786 | MIRACL 中文開發集 Apache-2.0（`5be20db`、語料 `d921ec7`）；段落本集子依 CC BY-SA 3.0 處理 |
| en_mediqa（英文民眾醫學提問） | 189 | 780 | MEDIQA 2019 第 3 項，CC BY 4.0（`32311a1`）；只收美國聯邦政府網站的回答 |

沒有採用（授權不清、互相矛盾或限非商用）：NFCorpus（原作者只寫學術用途免費使用，轉載版的開放授權標示跟原站不一致）、cMedQA2（README 限非商業研究，授權檔卻是 GPL-3.0）、C-MTEB 的幾個中文醫學檢索與重排集（沒有授權或標未知）、CMedTEB（CC BY-NC-SA；論文寫文件爬自商業醫療問答網站）、Multi-CPR 醫療組（沒有授權檔）、T2Ranking（段落權利來源不清）、SciFact（兩處授權標示不一致）、TREC-COVID（文件逐篇授權不同，沒有逐篇查）、PublicHealthQA（限非商用）。MedQuAD（CC BY 4.0）可用但這次沒收。以上是照發布者公開條款判讀，不是法律意見。

## 效能

不適用（沒有跑模型）。

## 品質與完整性

只用關鍵字比對（BM25）的基準線，確認集子沒壞、也沒有簡單到分不出好壞：

| 子集 | 查詢 | Recall@10 | nDCG@10 | MRR@10 |
|---|---:|---:|---:|---:|
| zh_tw_health | 120 | 0.900 | 0.802 | 0.772 |
| zh_miracl | 393 | 0.755 | 0.500 | 0.451 |
| en_mediqa | 189 | 0.678 | 0.496 | 0.488 |

算分腳本用隨機分數跟 trec_eval 對過三組，差距在小數第四位的四捨五入內。重建（英文檔重新下載、闢謠用快照）17 個輸出檔逐位元相同。

## 已知限制與失敗

- 重排模式**不能拿 BM25 當基準線**：30 個候選本來就是用 BM25 挑的。
- 英文組 4,890 個程式挑的候選裡有 401 個（8%）跟正解講同一個病，189 題中 93 題碰到。
- 繁中闢謠沒有人工相關性判斷，一題只認 1 篇正解；兩個來源裡提到商業媒體或轉載的 24 篇整篇拿掉，其餘沒有逐篇核對。
- 闢謠來源是持續更新的線上資料。原始快照含沒收進來的轉載篇目，**不可公開**；上游改版後要用已建好的檔，不能重建。
- MIRACL 的健康＋生物題只有 13 題，不能單獨判門檻；120 題的子集 1 題就是 0.8 個百分點。
- 英文組 780 篇有 300 篇超過 2,000 字元、最長 55,130。跨硬體比較時，最大長度與截斷方向必須完全一樣。
- 查授權時打 GitHub 匿名 API 碰到次數上限。

## Provenance

- manifest：[manifest.json](../scripts/testsets/public-retrieval/manifest.json)，sha256 `64c8a808533de2d58c73626433436f3e37e6414ac0206214fa3ab91ea54c9b20`
- result bundle SHA-256：`SHA256SUMS` 檔本身 `460697429ca5f1d8dd03219290cd180e17d5bce2c714c61935d19df3c6aa4df5`
- 執行日期／時區：2026-12-04，UTC+8
- 相關上游 Issue／PR：無
