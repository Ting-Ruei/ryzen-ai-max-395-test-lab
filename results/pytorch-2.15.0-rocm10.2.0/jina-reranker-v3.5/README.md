# Jina Reranker v3.5：CPU／GPU 精度、排序與執行緒空轉對照（2026-12-04）

## 結論
- 狀態：`experimental`
- 一句話結果：9 組、27 篇合成候選的 listwise 推論已完成；CPU BF16、CPU 模擬 INT8 權重、GPU FP32、GPU BF16 對 CPU FP32 的第一名均為 9/9 一致；固定相同輸入重跑的分數逐位一致。
- 適用情境：固定模型版本與完整候選清單下，檢查 CPU／GPU 精度及排序回歸。
- 不適用情境：結果不代表公開資料集品質、量化整數核心效能、長時間服務或商業使用權。

## 固定環境與來源
| 項目 | 值 |
|---|---|
| 硬體 | AMD Ryzen AI Max+ 395；Radeon 8060S Graphics；32 個邏輯處理器 |
| ROCm／HIP | ROCm 10.2.0／HIP 7.17.26434 |
| Python／框架 | Python 3.14.10；PyTorch 2.15.0+rocm10.2.0；Transformers 5.1.0；NumPy 2.3.5 |
| Python 管理 | uv；PyTorch ROCm 由共享套件環境提供 |
| 模型／revision | `jinaai/jina-reranker-v3.5`／`e8a93f33f0b22108f8c2364f8484ce3422552fbc` |
| 授權 | CC BY-NC 4.0；非商用 |
| 權重 | 1,193,708,152 bytes；SHA-256 `50c684b703a1770389cd2992c6ca3c5f76ad0a270e975374c182cde3e5dfb6fe` |
| 介面 | 官方 `AutoModel.rerank(query, full_candidate_list)`；每次一個查詢及完整文件清單 |
| 分數 | 官方 API 回傳原始餘弦相似度（通常介於 −1 與 1）；越高越相關，不另做 sigmoid 或縮放 |

模型、程式與 tokenizer 相關檔案均以固定 revision 核對 SHA-256。模型卡 tokenizer 在 Transformers 5.1.0 載入時發出 regex 修正警告；保留官方 rerank 程式的預設 tokenizer 行為，`fix_mistral_regex=True` 的影響未量測。

## 測試資料
- 測試資料為自行撰寫的合成中英文醫學文字，CC0-1.0；沒有使用公開語料或私人資料。
- 基礎資料 8 個查詢組、24 篇候選；另加 1 組長文件壓力資料，共 9 組、27 篇候選。
- 長文件由固定 tokenizer 切出 4,681 個 token；基礎輸入 SHA-256 `8baea3e47bd5f5cb1146b2eba800671e9bcf33de5b520184430b45f1e56269d1`，長文件補充 SHA-256 `fed2f168dfcf10074f4666a37c41de8c2d20252c7a2d1a3e62b1c5328fe24aa6`。
- 重排依官方 listwise 分組；pairwise 沒有混入標準答案。

## 精度與排名
所有差值以 27 篇候選為分母，排名一致率以 9 個查詢組為分母。

| 比較（參照 CPU FP32） | 最大絕對分數差 | 第一名一致 | 完整排序一致 |
|---|---:|---:|---:|
| CPU BF16 | 0.003290 | 9/9 | 9/9 |
| CPU 模擬 INT8 權重 | 0.004467 | 9/9 | 9/9 |
| GPU FP32 | 0.004489 | 9/9 | 9/9 |
| GPU BF16 | 0.006595 | 9/9 | 9/9 |

CPU 模擬 INT8 使用每列對稱量化權重，再還原成 FP32 做推論；沒有使用 INT8 矩陣運算核心。長文件分數差最高為 0.006595。

同一個 listwise 請求重跑時，CPU FP32 及 GPU FP32 的分數最大差為 0，27/27 個分數完全一致，第一名及完整排序均為 9/9 一致。完整候選清單與逐篇單獨呼叫會改變模型上下文：分數最大差 0.220718、兩兩順序一致 25/27（92.59%）、第一名 9/9 相同、完整排序 7/9 相同。這只作診斷；Jina 是 listwise 模型，改變候選清單本來就會改變上下文，因此不作正確性門檻。

採用 Gufo 對另一款 reranker 提出的分數差與排序數字作暫定黃線後，本批精度比較均未觸及黃線；該黃線尚未驗證適用於 Jina，不宣稱是 Jina 正式驗收門檻。

## 執行緒空轉開／關比較
兩種設定固定 `OPENBLAS_NUM_THREADS=1`、`OMP_NUM_THREADS=16`、`MKL_NUM_THREADS=16`、PyTorch 執行緒數 16，僅切換 `OMP_WAIT_POLICY=ACTIVE/PASSIVE`。每種設定各跑一次，ACTIVE 先跑；各有一次未計分暖機，先後順序與快取影響未排除。

| 階段 | ACTIVE：耗時／程序忙碌核心 | PASSIVE：耗時／程序忙碌核心 | PASSIVE 耗時變化 |
|---|---:|---:|---:|
| CPU FP32 listwise | 123.589 秒／31.96 | 28.143 秒／2.53 | −77.2% |
| CPU BF16 listwise | 281.060 秒／31.95 | 81.445 秒／14.99 | −71.0% |
| CPU 模擬 INT8 listwise | 117.786 秒／31.93 | 28.360 秒／2.41 | −75.9% |
| GPU FP32 listwise | 8.478 秒／31.92 | 5.786 秒／1.01 | −31.7% |
| GPU BF16 listwise | 1.489 秒／31.97 | 1.087 秒／1.01 | −27.0% |

ACTIVE／PASSIVE 在 CPU、GPU 五種精度的分數均為 27/27 相同。PASSIVE 在這次單次觀察中降低了等待時的處理器忙碌度與耗時；仍需重複量測排除順序效應。程序記錄的系統執行緒數為 114，PyTorch 與環境變數所設計的執行緒上限仍固定為 16。PyTorch allocator 峰值 allocated／reserved：GPU FP32 為 6,751,702,528／6,903,824,384 bytes，GPU BF16 為 1,682,914,304／6,903,824,384 bytes；未量測系統 GTT、CPU RSS 或功耗，allocator 數字不代表完整系統 GPU 記憶體。

## 失敗與修正
首次 GPU 排程工作在模型載入後 63 分鐘沒有進度，執行時被停止，結束碼 143；沒有重排分數，只有部分 token 長度資料。當時觀察到 226 個程序執行緒、CPU 使用 3,184%、系統負載 125、84°C／106 W，紀錄檔 106,583 行主要是 OpenBLAS 在 OpenMP 迴圈內再開執行緒的警告。診斷為 OpenBLAS pthread 執行緒互搶；當時亦占用共用加速器排程約一小時。

修正後使用上述執行緒環境，先以 CPU 跑單一查詢組（3 篇候選），10.516 秒完成並產生 3 個有限分數；隨後 ACTIVE 與 PASSIVE 完整測試皆完成、模型正常關閉並同步，OpenBLAS 警告未再出現。

官方 API 的 `relevance_score` 是原始餘弦分數。第一輪輸出中額外欄位 `raw_score` 曾錯誤套用線性轉換，但官方分數欄位未改；模型關閉後離線更正該欄與比較資料，重新驗證 18 個輸出，沒有重跑模型。

## 完整性與重現
- 共 31 個檔案（30 個輸出與說明檔，加 SHA-256 清單），零位元組 0/31；清單中的 30 項雜湊全部核對成功。CPU FP32 正本、CPU 低精度結果、GPU FP32／BF16、tokenizer token IDs、分數差與執行緒比較均已保存。
- 每個 OMP 設定各載入模型一次；兩次不重疊，完成後各自關閉並同步。
- 執行程式與比對程式、固定測資及檔案 SHA-256 清單保存在實驗封存資料夾；沒有公開程式庫 commit。
- 執行日期：2026-12-04（CST）。

重現命令形式（權重、輸入與輸出目錄均以佔位路徑表示）：

```bash
for policy in ACTIVE PASSIVE; do
  OMP_WAIT_POLICY="$policy" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 \
    python run_jina_reranker_bundle.py \
      --input <synthetic_fixture> --long-input <long_fixture> \
      --output-root <工作目錄> --model-dir <pinned_model_directory> \
      --condition "$(printf '%s' "$policy" | tr '[:upper:]' '[:lower:]')"
  sync
 done
```

每個精度程序須呼叫 `torch.set_num_threads(16)` 並設定 inter-op 執行緒為 1；兩個環境變數設定應分別啟動新程序，以免共用同一個執行緒池。
