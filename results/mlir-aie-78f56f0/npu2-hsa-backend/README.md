# Ryzen AI Max+ 395：IRON 的 HSA 後端在 7.0 核心上會觸發 NPU 驅動錯誤（2026-12-04）

## 結論

- 狀態：`blocked`
- 一句話結果：`NPU_RUNTIME=hsa` 跑 IRON 官方向量加法和 BF16 GEMM 512³，輸出正確且與 XRT 逐位元相同，但每次執行都讓核心的 `amdxdna` 驅動印出 `Fault in page failed`，第一次還附一個核心警告；修正已進 Linux mainline（v7.4-rc1 起），v7.2、v7.3 仍是舊寫法。
- 適用情境：同一晶片（Strix Halo／XDNA 2）、使用核心內建 `amdxdna`、考慮改用 IRON 的 HSA 後端的人。
- 不適用情境：不能推論到外掛版驅動或 v7.4 之後的核心（本次沒測）；不能當作 HSA 與 XRT 的正式效能比較。

## 怎麼知道自己有沒有這個問題

```sh
# 有輸出＝驅動模組還是舊寫法（Ubuntu 的壓縮模組路徑）
zstdcat /lib/modules/$(uname -r)/kernel/drivers/accel/amdxdna/amdxdna.ko.zst | strings | grep "Fault in page failed"
# 跑過 HSA 之後看核心紀錄
journalctl -k | grep -E "amdxdna_insert_pages|WARNING: mm/memory.c"
```

## 原因

| 環節 | 依據 |
|---|---|
| ROCr 建虛擬記憶體映射時先建一個 `PROT_NONE` 的處理器端映射 | 上游原始碼（開發分支，非安裝版） |
| 觸發第一個警告的呼叫是 `mmap(addr, 0x4000, PROT_NONE, MAP_SHARED\|MAP_FIXED, <NPU 裝置檔>, offset)` | 警告附的暫存器值（實證） |
| 舊版 `amdxdna_insert_pages` 在 mmap 內逐頁呼叫 `handle_mm_fault(..., FAULT_FLAG_WRITE, ...)` | 呼叫鏈（實證）＋原始碼 |
| 對不可寫的共享映射做寫入式缺頁會觸發 `WARN_ON_ONCE` 並回 `VM_FAULT_SIGSEGV` | v7.0.14 `mm/memory.c`，行號與警告吻合 |
| 後續各筆訊息同一原因；XRT 也經過同一段程式、只是映射可寫所以安靜 | 推論 |

上游修正：Linux `df4d5352063a`（`accel/amdxdna: Fix unsafe use of handle_mm_fault()`），驅動專案 `amd/xdna-driver` 的 `72e64a6`。

## 固定環境

| 項目 | 值 |
|---|---|
| APU／GPU | AMD Ryzen AI Max+ 395 w/ Radeon 8060S；NPU（XDNA 2） |
| architecture | x86_64；NPU 編譯目標 `npu2` |
| UMA／VRAM 設定 | 128 GB 統一記憶體；沒有更動 |
| OS／kernel | Ubuntu 26.04.1 LTS／7.0.0-44-generic（基底 7.0.14），核心內建 `amdxdna`；NPU 韌體 1.1.2.65 |
| ROCm／HIP | ROCm 10.2.0 的 pip wheel（只用它的 `libhsa-runtime64.so`） |
| Python | 3.14.4；uv 0.13.12 |
| framework | mlir-aie `1.4.6.dev15+ge5a3fa1`；llvm-aie `22.0.0.2026102001+4f5df13d`；XRT 2.21.75（Ubuntu 套件） |
| workload package | 上游 programming_examples 的向量加法與矩陣乘法，加自寫計時腳本 |
| model repository／revision | 不適用 |
| source commit | mlir-aie 上游 `78f56f0`（範例） |

## 安裝與執行

沒有改驅動、核心、韌體或系統套件。HSA 後端要明確指定，ROCm 函式庫用 `ROCM_PATH` 指到 wheel 裡的 `_rocm_sdk_core`：

```sh
export NPU_RUNTIME=hsa
export ROCM_PATH=<venv>/lib/python3.14/site-packages/_rocm_sdk_core
```

矩陣乘法範例要拿掉一行 `tolerance=kernel.contract.tolerance,` 才能配上面這個 mlir-aie 版本。

## 測試資料

- 公開／私有：公開（合成矩陣與向量）
- 規模：向量加法 32 個 int32；矩陣乘法 BF16 512×512×512
- 比對：處理器參考實作；兩條路另比輸出雜湊（各 4 組輸入，逐位元相同）

## 效能

毫秒，中位數，兩輪。單次執行，同時有一件顯示晶片工作在跑；**HSA 是在驅動持續報錯的狀態下量的**。

| 項目 | XRT | HSA |
|---|---|---|
| 向量加法一次（寫入＋執行＋讀回，200 次） | 0.194、0.193 | 0.186、0.182 |
| 矩陣乘法一次（50 次） | 3.50、3.53 | 3.54、3.65 |
| 第一次開裝置＋載入（矩陣乘法） | 15.5、15.0 | 33.9、37.9 |
| 64 MiB 推到裝置（10 次） | 0.59–0.62 | 沒有這個動作 |

功耗、cold start 的細分、吞吐沒量。

## 品質與完整性

官方範例各 2 次全通過；計時腳本向量加法 400／400、矩陣乘法 100／100（兩條路各自）。沒有逾時、沒有當機。

## 已知限制與失敗

- HSA 後端只吃 PDI＋指令檔，不支援 full ELF 與執行時參數；mlir-aie 上層的圖形呼叫器要求 XRT（讀原始碼）。
- 沒有驗證顯示晶片與 NPU 共用緩衝區。
- 順帶觀察（實測）：ROCm 10.2.0 的一般 HIP 行程（沒載 XRT、沒設 `NPU_RUNTIME`）也開著 `/dev/accel/accel0`，並有一段 64 MiB 可讀寫映射；這類行程沒有造成上述訊息。
- 沒有在修正後的核心上重測。
- 約 21 分鐘後整機發生一次「資料通道同步洪水」硬體重置（當時在跑另一件顯示晶片推論，不是 NPU）。同一原因碼的重置在沒跑過 HSA 的開機也發生過；兩者有沒有關聯不明。時間線見[整機重設紀錄](../../../incidents/2026-12-04-data-fabric-sync-flood.md)。
- 決定：核心換版前不再用 HSA 後端上機。

## Provenance

- manifest：未製作
- result bundle SHA-256：未製作
- 執行日期／時區：2026-12-04／UTC+8
- 相關上游 Issue／PR：上述兩個提交
