# XRT 2.21.75 與 IRON：NPU（XDNA2）上機驗證（2026-12-04）

## 結論

- 狀態：`smoke-only`（裝得起來、小運算與一次推論跑得完；沒有重跑與長時間測試）
- 一句話結果：XRT 與基礎運算驗證通過；IRON 原生 Granite 4.2 3B 也在 NPU2 完成一次逐步模式推論。整體載入模式因控制碼空間不足失敗；沒有逾時、切換驅動或改系統設定。
- 適用情境：重現 Ubuntu 官方 XRT 2.21.75、Python 3.14 的 IRON 環境，以及 NPU2 的基本運算驗證。
- 不適用情境：宣稱長時間穩定、正式效能排名。（同日稍後的向量模型結果另見 [NPU 文字向量](../../iron-de1a549/npu2-embeddings/README.md)。）

## 固定環境

| 項目 | 值 |
|---|---|
| 處理器／加速器 | AMD Ryzen AI Max+ 395；RyzenAI-npu5 |
| 系統架構 | x86_64；NPU2 第二代目標 |
| 記憶體設定 | 未改 UMA／VRAM；一般程序鎖定記憶體上限仍為 8 MiB |
| 作業系統／核心 | Ubuntu 26.04.1 LTS；Linux 7.0.0-44-generic |
| XRT／韌體 | Ubuntu 官方 XRT 2.21.75；裝置回報韌體 1.1.2.65 |
| Python | uv 0.13.12；Python 3.14.4；system-site-packages 可見系統 pyxrt |
| IRON／MLIR-AIE | IRON `de1a5497c290df8cfa6acc1ecb123482ed391e1e`；mlir-aie `1.4.6.dev15+ge5a3fa1` |
| Peano 編譯器 | llvm-aie `22.0.0.2026102001+4f5df13d` |
| 外掛驅動 | xdna-driver `18e8cede729d7e7602df9b0587e45f12bb924565` 只編譯，未載入 |
| 模型／資料集 | IBM Granite 4.2 3B，公開 Apache-2.0 權重；未使用私人資料 |

## 安裝與執行方式

以管理員權限從 Ubuntu 官方套件庫安裝：新增 6 個套件、升級 0 個、移除 0 個。核心驅動、韌體、群組與系統鎖定記憶體設定均未更動。IRON 環境以 uv 建立：

```sh
uv venv --python /usr/bin/python3.14 --system-site-packages <工作目錄>/venv-iron-py314
uv pip install -r requirements.txt
```

一般執行程序的鎖定記憶體限制是 8 MiB；XRT 嘗試建立 64 MiB 的鎖定映射時得到 EAGAIN（資源暫時不可用）。改成只對單一程序放寬上限後，裝置測試成功。放寬需要管理員權限，做法是在包裝腳本裡先對自己這個程序執行下面這行，再接著執行 NPU 指令；不改任何系統設定檔，程序結束就失效，一般程序仍是 8 MiB。

```sh
sudo prlimit --pid $$ --memlock=unlimited:unlimited
```

XRT 驗證要求一個外部測試封存檔。只從 XRT 錯誤訊息提供的官方 Xilinx/VTD 網址下載一次，放入使用者資料快取；這是驗證資料，不是韌體或核心模組：
`https://raw.githubusercontent.com/Xilinx/VTD/2.21.75/archive/strx/xrt_smi_strx.a`

## 測試資料與正確性

- 向量加法：32 個 int32 元素；處理器以兩個輸入相加作參考；NPU 結果全數通過。
- BF16（腦浮點 16 位元）矩陣乘法：512×512×512，tile 為 32×32×32；使用範例固定種子，輸入與輸出皆為 BF16。NumPy 處理器參考比對通過。
- AXPY（`y = a × x + y`）測試：12 個案例被選取；NPU2 6/6 通過，另 6 個跳過；另外 433 個案例未選取。
- 資料私有性：使用公開範例與合成輸入，不含私人資料。

矩陣範例原本的比較呼叫與安裝的 MLIR-AIE tolerance API 不相容：界限式 tolerance 需要輸入參數，原範例沒有提供。為完成比對，在測試紀錄目錄的範例副本中只移除該 tolerance 參數，使用 helper 文件記載的 C++ 測試預設 `rtol=0.05`、`atol=0.5`；原始上游程式碼沒有修改。此結果不等同更嚴格的 kernel-specific bound 比對。

## Granite 4.2 3B 模型推論

- 使用 IRON 原生 Granite 支援及公開免登入權重，在 NPU2 完成一次 40 層模型推論；短提示後生成 1 個詞元（token），輸出 `Paris`。首詞元 1.772 秒，單次程序總時間 28.70 秒。
- 權重來自固定的公開版本，兩個分片雜湊核對一致。該版本公開的索引檔（`model.safetensors.index.json`，git blob `5e127e12c87466fd80b0296d9c7017313af1cc7e`）有兩處對不上：363 個張量裡有 101 個指向不含它的分片，索引記的總大小比分片實際資料少 513,802,240 bytes；本機索引檔與公開檔雜湊相同，兩個分片的 SHA-256 與模型庫公布值相符。因此測試用依分片標頭重建的暫時索引；模型庫的檔案與 IRON 原始碼未改。這個問題尚未回報上游。
- NPU2 整體載入模式因控制碼空間不足而未能建立執行緩衝區；改用逐步模式完成推論。編譯器仍有 DMA 描述子重用及未等待傳輸警告，尚未測重跑穩定性。沒有 `ERT_CMD_STATE_TIMEOUT`。本次未與處理器正解比較，也未測原生 131072 個詞元上下文；使用 256 個詞元上限。

## 效能與 XRT 驗證

| 測項 | 結果 | 次數／條件 |
|---|---:|---|
| XRT 內建 GEMM 驗證 | 51.0 TOPS | 一次驗證；Default 電源模式 |
| XRT 內建延遲驗證 | 平均 54.0 µs | 一次驗證；Default 電源模式 |
| XRT 內建吞吐驗證 | 平均 70,859 次／秒 | 一次驗證；Default 電源模式 |
| IRON BF16 矩陣 | NPU 3,135.2 µs；85.62 GFLOPS | 1 次暖機、1 次計時；端到端 3,885.5 µs |

XRT 內建驗證指標與 IRON 矩陣單次執行數字來自不同測試，不應直接當成同一基準比較。這些數字也不是多次重跑或長時間穩定性結果。

## 限制與失敗紀錄

- 初期在一般 8 MiB 上限下，3 次裝置查詢與 2 次驗證都因 64 MiB `MAP_LOCKED` 映射失敗。之後單次程序限制方案使查詢與驗證成功。
- `xrt-smi validate` 第一次遇到測試封存檔缺漏；補上一次官方測試封存檔後，GEMM、延遲、吞吐 3/3 通過。一般使用者權限無法設定效能模式，因此使用 Default 模式。
- 曾有兩次 `xrt-smi` 指令意外未經單次限制包裝，分別是初步版本查詢，以及測試完成後寫紀錄時的未加引號 shell 展開；兩次都因預設 8 MiB 上限失敗，沒有修改系統或執行運算。這是操作錯誤。
- BF16 編譯器對 DMA 描述子重用發出警告。這次單次輸出比對通過，但仍未驗證該警告下的重跑穩定性。
- `uv pip check` 指出 llvm-aie wheel 標記為 CPython 3.10；clang 可執行，IRON 匯入及本次 NPU 測試可執行，尚未調整套件。
- 完整 requirements 安裝時 uv 又下載一份同版本 llvm-aie 142.7 MiB 套件；已記錄，沒有再重試。
- 外掛驅動只編譯、未載入；實際裝置使用 `17f0_11/npu_7.sbin`，現有韌體連結與裝置回報都是 1.1.2.65。本次沒有韌體更新、核心參數修改或 `ERT_CMD_STATE_TIMEOUT`。
- 先前純編譯的 BDs 初始化向量 xclbin 沒有直接載入；本次上機的是另一個官方 IRON 向量 JIT 範例。

## 來源紀錄

- 模型：[`ibm-granite/granite-4.2-3b`](https://huggingface.co/ibm-granite/granite-4.2-3b)，revision `e459acceac81e5fe67c07d9cfc72329a332e7eb1`，Apache-2.0。分片 SHA-256：`db39eb2776b5404dbfd0696cf7fe5ec671f0dad0e0918c62c5aea9e2eb5825d7`、`8fba6ea17551d5d129eac519dbd70237139221c7fd0b89623ef54d9711062505`（以模型庫頁面為準）。
- 向量純編譯 xclbin SHA-256：`a566f74413f45c438f1941dc7817bf0682c273fd3a184734ae610e962c584d12`
- BF16 純編譯 xclbin SHA-256：`06d286f3dfb16080827da3da97ab376c3a92a5b63b6a0b6672bc73b6a40b7d6d`
- XRT 驗證封存檔 SHA-256：`57384f0d5cf3fc604b00540ed9b7542826cd961c30a2f3207357c972cc3ef32c`
- 日期／時區：2026-12-04，UTC+08:00

相關：[NPU 軟體盤點](../../../docs/related-work.md#ai-加速晶片npuxdna2)。
