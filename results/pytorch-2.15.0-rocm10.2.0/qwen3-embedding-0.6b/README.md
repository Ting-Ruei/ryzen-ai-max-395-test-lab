# Qwen3-Embedding-0.6B：PyTorch ROCm 上的 GPU FP32／BF16 對照（gfx1151，2026-12-04）

## 結論
- 狀態：`experimental`
- 一句話結果：同一個模型載入中完成 GPU FP32 與 BF16；兩種精度的自編向量和繁中衛教組均達到本次採用的數值門檻，但兩個其餘公開集缺完整 CPU 正本，不能宣稱 CPU/GPU 等效。
- 適用情境：固定版本模型在同一硬體上做 CPU FP32、GPU FP32、GPU BF16 數值與檢索回歸比較。
- 不適用情境：不能據此宣稱不同硬體、不同輸入長度、不同資料集或長時間服務負載下的品質、速度、穩定性。

## 固定環境

| 項目 | 值 |
|---|---|
| APU／GPU | Ryzen AI Max+ 395；AMD Radeon 8060S Graphics |
| architecture | Strix Halo |
| UMA／VRAM 設定 | PyTorch 回報裝置記憶體 110 GiB；程序記憶體比例上限設為 70%；未檢查 BIOS UMA 設定 |
| OS／kernel | 未記錄 |
| ROCm／HIP | ROCm 10.2.0；HIP 7.17.26434 |
| Python（推論） | 3.14.4 |
| framework | PyTorch 2.15.0+rocm10.2.0；Transformers 4.57.3；NumPy 2.5.5 |
| workload package | Qwen3-Embedding-0.6B |
| model repository／revision | `Qwen/Qwen3-Embedding-0.6B`／`97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3` |
| model license | Apache-2.0 |
| source commit | 無；測試程式尚未公開 |

推論完成後另以 uv 建立並切換到 Python 3.14.10 的環境；NumPy 2.3.5、Transformers 4.57.3 與 PyTorch 匯入及 CPU 張量互通檢查通過。該環境透過共享 ROCm 套件環境取得 PyTorch；尚未在此新環境執行 GPU 模型，因此新環境的 GPU 路徑未驗證。

## 安裝與執行
模型權重在執行前已存在本機快取；沒有在測試期間下載模型。推論程式以前景程序執行，固定一個模型載入，先跑 FP32，再將同一模型轉為 BF16；完整命令中的目錄參數以 `<工作目錄>` 代替：

測試程式尚未公開，這份紀錄目前不能單靠本 repository 重現。

後續 Python 環境管理指令：

```bash
uv venv --python 3.14.10 <工作目錄>/venv
uv pip install --python <工作目錄>/venv/bin/python numpy==2.3.5 transformers==4.57.3
```

首次 GPU 程序啟動時，因 NumPy 缺失在模型載入前中止；套件盤點也發現 Transformers 缺失。補足後重試成功。較早一輪曾回報的「invalid kernel file」本次沒有重現；現有證據無法確定是哪項環境變更解決它。

## 測試資料
- 公開／私有：僅使用自編合成句與可再散布的公開檢索資料；不含私人資料。
- 文件或 prompt 數：自編向量 36 筆（每筆 1,024 維）；逐層比較 3 句、29 層、3,045 個 token hidden-state 向量；公開檢索 702 個查詢、5,830 篇文件，另有 21 筆邊界案例。
- 公開子集：繁中衛教 120 查詢／1,264 篇文件；MIRACL 中文 393／3,786；MEDIQA 英文醫學 189／780。
- dataset revision／checksum：公開測試集來源 manifest（清單檔本身尚未公開）SHA-256：`64c8a808533de2d58c73626433436f3e37e6414ac0206214fa3ab91ea54c9b20`。MIRACL 查詢 revision `5be20db`、段落 revision `d921ec7`；MEDIQA 2019 revision `32311a1`；衛教資料為政府資料 2026-12-03 快照。
- 選樣 seed 與規則：合成資料 seed `39506`；公開資料依各來源標註與固定測試集 manifest，不再抽樣。
- 資料來源：MIRACL https://huggingface.co/datasets/miracl/miracl 、MEDIQA 2019 https://github.com/abachaa/MEDIQA2019 、政府衛教資料 https://data.gov.tw/dataset/17148 與 https://data.gov.tw/dataset/43338 。

## 效能
公開三組資料的單次完整推論與評分階段耗時：FP32 344.3 秒、BF16 169.3 秒；每次各處理 702 個查詢與 5,830 篇文件。此為載入模型後的單次整體時間，包含批次推論與評分，不是暖機延遲、每查詢延遲或可重現的吞吐比較。

| 精度 | PyTorch peak allocated | PyTorch peak reserved |
|---|---:|---:|
| FP32 | 7.95／110 GiB 裝置記憶體 | 8.68／110 GiB 裝置記憶體 |
| BF16 | 4.82／110 GiB 裝置記憶體 | 8.68／110 GiB 裝置記憶體 |

未量測 client/server RSS、實際系統 GTT、swap、功耗、冷載入時間、p50/p95 或重複重跑差異。PyTorch allocator 數字不等同完整系統 GTT。

## 品質與完整性
同一套評分器與相同輸入比較；下表指標分母是該列查詢數。

| 測試 | GPU FP32 | GPU BF16 | CPU FP32 參考與差值 |
|---|---|---|---|
| 自編 36 向量 | 對 CPU 餘弦中位數 1.000000、P5 1.000000；最大絕對差 1.26×10⁻⁶ | 中位數 0.999765、P5 0.999684、最低 0.999470 | 36/36 筆、每筆 1,024 維 |
| 逐層 hidden state | 3,045 個 token 向量的餘弦中位數 1.000000、P5 1.000000 | 中位數 0.999901、P5 0.999136、最低 0.996932 | 三句輸入逐層對照；FP32 第 0 層手工拆解與原生層最大絕對差 0 |
| 繁中衛教 | Recall@10 0.9583、nDCG@10 0.8862、MRR@10 0.8618；缺失 0/120 | 0.9583、0.8837、0.8583；缺失 0/120 | CPU 為 0.9583、0.8862、0.8618；BF16 差值 0、−0.0025、−0.0035 |
| MIRACL 中文 | Recall@10 0.9735、nDCG@10 0.7876、MRR@10 0.7668；缺失 0/393 | 0.9747、0.7876、0.7672；缺失 0/393 | CPU 正本不完整，不作 A/B 判定 |
| MEDIQA 英文醫學 | 0.9782、0.8380、0.8349；缺失 0/189 | 0.9776、0.8335、0.8287；缺失 0/189 | CPU 正本未完成，不作 A/B 判定 |

本輪採用的建議門檻為 embedding cosine median ≥0.99、P5 ≥0.98，檢索指標相對 CPU 正本下降不超過 0.02。自編向量及繁中衛教組的 FP32、BF16 數字均符合；此結論只涵蓋已列的輸入。繁中衛教組的多數反例未經人工判定，故其分數只作同模型裝置回歸，不作模型優劣比較。MIRACL 與 MEDIQA 雖有 GPU 分數，沒有 CPU 對照。

完整性檢查：本次 GPU 執行工作集 75 個檔案中，36 個 JSON、6 個 JSONL、29 個 NPZ 全部可讀；零位元組檔 0/75。最後再檢查整份標準答案目錄，共 88 個檔案（36 JSON、7 JSONL、44 NPZ、1 README），全部可讀，零位元組 0/88。GPU FP32 第 0 層 24 個浮點運算輸出與 CPU 的最大絕對差為 4.43×10⁻⁴；全目錄 SHA-256 清單驗證成功。

## 已知限制與失敗
- 首次啟動因缺少 NumPy 在載入模型前失敗，沒有產生模型輸出；依賴補足後，正式推論以單次模型載入成功完成。較早的「invalid kernel file」錯誤本次未重現，但無法把成功歸因於特定套件變更。
- 建立後續 uv 環境時，uv 0.13.12 拒絕了一個舊設定欄位；改以明確環境變數停用設定檔並指定快取目錄後完成建立。新環境只做套件匯入及 CPU 張量互通檢查，尚未在此環境執行 GPU 推論。
- 新建立的 uv 環境尚未執行 GPU 模型；其 PyTorch 由共享 ROCm 套件環境提供，環境不是完全獨立封裝。
- MIRACL 與 MEDIQA 的 CPU 正本未完成；21 筆邊界案例沒有 CPU 向量正本。
- 未做長時間穩定性、能耗、延遲分布或多程序測試。公開衛教集並非完整人工相關性標註。

## Provenance
- manifest：公開測試集來源清單 SHA-256 `64c8a808533de2d58c73626433436f3e37e6414ac0206214fa3ab91ea54c9b20`。
- result bundle SHA-256：FP32 摘要 `890aee331277b8374ad1c17028fa3a58faaf1729321699b52e6ab8f3894c7ee4`；BF16 摘要 `cdb71972e8c6cc2c45afb052e55cbbe36c2cf65a23204019059910dde0ded521`。
- 執行日期／時區：2026-12-04，UTC+08:00。
- 相關上游 Issue／PR：無。
