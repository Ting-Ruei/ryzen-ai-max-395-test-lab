# 當機取證、記憶體准入與量測：gpurun、npurun、flightrec、measure

為了查 [2026-12-04 的整機重設](../../incidents/2026-12-04-data-fabric-sync-flood.md)
而寫、之後繼續用的幾支小程式。整台硬重開時，本機最後寫的檔和日誌常常沒落到硬碟；
這台又是 CPU、GPU、NPU 共用同一塊記憶體。所以：

- `gpurun`／`npurun`：用 GPU 或 NPU 之前先排隊、確認記憶體夠，把「誰、在做什麼」寫進硬碟。
- `flightrec_remote.sh`／`flightrec_receive.sh`：每秒把機器狀態送到另一台機器存檔。
- `measure`：包住一個指令，量時間、記憶體峰值與功耗。

測試環境見[硬體矩陣](../../docs/hardware-matrix.md)的 2026-12-04 環境。只在這一台
Linux 機器上測過。

## gpurun

```bash
MEM_GIB=24 ./gpurun <誰> <做什麼> -- <指令...>
MEM_GIB=8 ./gpurun alice "模型載入測試" -- ./llama-server -m <模型檔> --host 127.0.0.1
./gpurun --check     # 列出「有開始、沒結束」且不是這次開機的紀錄
./gpurun --mem       # 看目前登記的記憶體
```

依序做四件事：

1. 用 `flock` 排裝置鎖（GPU 一次一個）。
2. 記憶體准入：已登記工作的總和加上這件 ≤ `MEM_BUDGET_GIB`，而且系統可用記憶體扣掉
   這件還剩 ≥ `MEM_KEEP_GIB`；不夠就每 15 秒再查一次。
3. 指令開始前 `sync`。
4. 記開始與結束。紀錄是 TSV：時間、開機代號、狀態、誰、做什麼、程序、結束碼、指令
   （指令欄前面加註裝置、登記量、當時可用記憶體）。

| 環境變數 | 預設 |
|---|---|
| `MEM_GIB` | 沒填當 16 並提醒（整數） |
| `MEM_BUDGET_GIB`／`MEM_KEEP_GIB` | 100／12 |
| `GPURUN_DIR` | `${XDG_STATE_HOME:-$HOME/.local/state}/gpurun` |
| `GPURUN_LOG` | `$GPURUN_DIR/gpu-runs.tsv` |
| `GPURUN_LOCK` | `$GPURUN_DIR/gpu.lock` |
| `GPURUN_RES`／`GPURUN_ADMIT_LOCK` | `$GPURUN_DIR/mem-reserve.d`／`$GPURUN_DIR/mem-admit.lock` |

注意：

- **登記量是自己填的，`gpurun` 不會限制用量。**主記憶體要另外用
  `systemd-run --user --scope -p MemoryMax=<同 MEM_GIB>G -p MemorySwapMax=0` 寫死。
  這個限制**管不到 GPU 用的 GTT 記憶體**，GPU 工作的用量要另外看。
- 等記憶體時已經占著裝置鎖：登記太大的工作會把後面的小工作一起擋住。
- 登記者是否還在用 `kill -0` 判斷，只對同一帳號的程序可靠；多帳號共用不適用。
- 指令整行原樣寫進紀錄。指令裡不要放金鑰；紀錄檔本身不要公開。
- 長時間服務要放前景跑。用 `systemd-run` 啟動要加 `--scope`，否則指令馬上返回、
  鎖提早放掉。
- 「沒有結束」不一定是整機重開：`gpurun` 自己被 Ctrl-C 或 `kill` 中斷也會這樣。
  要配合開機紀錄判斷。
- 指令內含換行或 tab 會讓那一列格式跑掉。
- `--check` 沒有東西可列時，不會印任何字。

## npurun

```bash
MEM_GIB=4 ./npurun <誰> <做什麼> -- <指令...>
```

XRT 的映射需要較大的鎖定記憶體上限（這台一般帳號預設 8 MiB，會得到 EAGAIN）。
`npurun` 先用 `sudo -n prlimit` **只對這一次執行**提高上限（不改設定檔，程序結束就
失效），再交給同目錄的 `gpurun` 排 NPU 自己的鎖（`NPURUN_LOCK`，預設
`$GPURUN_DIR/npu.lock`）。GPU 和 NPU 各排各的隊，記憶體合併計算。需要免密碼 sudo。

## flightrec

在**另一台**機器上執行：

```bash
./flightrec_receive.sh <目標主機> <輸出資料夾>     # 斷線每 5 秒重連，每天一個檔
# 不要自動重連，只收一次：
ssh <目標主機> 'bash -s' < flightrec_remote.sh >> flightrec-$(date +%Y%m%d).log
# 改目標機上的設定：
FR_ENV='FR_NIC=<介面> FR_DISK=<裝置>' ./flightrec_receive.sh <目標主機> <輸出資料夾>
```

| 目標機上的環境變數 | 預設 |
|---|---|
| `FR_NIC` | 預設路由所在的網路介面 |
| `FR_DISK` | `nvme0n1` |
| `FR_LOW_GIB` | 12（可用記憶體低於這個就印 `M` 行） |
| `GPURUN_LOG` | 與 `gpurun` 相同 |
| `GPURUN_BIN` | `PATH` 上的 `gpurun`；非互動 SSH 常常找不到，要給完整路徑，否則登記量印 `-` |

輸出有五種行：

- `#`：開機代號、核心版本、欄位名。開機代號換了就代表重開過。
- 數字開頭：每秒一行，共 16 欄（時間加 15 個讀數）。
- `K`：核心訊息即時轉送。
- `M`：可用記憶體低於門檻時印，附這次開機還沒結束的 `gpurun`／`npurun` 工作；持續偏低
  時約每 10 秒一行。
- `P`：每 10 秒一行：吃 CPU 的程序、記憶體前三名、swap 用量、登記的記憶體總量、
  `gpurun` 紀錄最後一筆。

需要：Linux、`k10temp`／`amdgpu`／`nvme` 感測器、`pkill`，以及讀得到核心日誌的
帳號（否則沒有 `K` 行）。

注意：

- 這台機器的 `vddgfx`、`vddnb` 兩個電壓一直回報 0，**不能用來判斷供電**。
- `PPT瓦` 是 `amdgpu` 回報的整顆晶片功耗，不是只有 GPU。
- `P` 行的 CPU 百分比來自 `ps`，是程序啟動以來的平均，不是那一秒的用量。
- `P`、`M` 行會帶出 `gpurun` 紀錄裡的「誰、做什麼」；要分享紀錄前先看過。
- 硬重開後紀錄檔可能混進 NUL 位元組，讀紀錄的程式要先濾掉。
- 每秒一筆抓不到毫秒級的尖峰。目標機當掉時，最後不到一秒的資料可能沒送出來。

## measure

```bash
MEM_GIB=8 ./gpurun <誰> <做什麼> -- ./measure --out <輸出資料夾> -- <指令...>
./measure --selftest --out <輸出資料夾>      # 只用處理器
```

放在 `gpurun`／`npurun` 裡面，排隊時間才不會算進去。只用 Python 標準函式庫、只讀系統檔
（第一行指定 `/usr/bin/python3.14`，其他版本請自行指定直譯器）。輸出原始取樣
`power_samples.csv`、`summary.json`、`summary.txt`；結束碼是被包指令的結束碼。

- 功耗是**整顆晶片封裝**（處理器、GPU、NPU 一起），不是整機插座功耗。讀數經過平滑，
  短工作的「執行中平均」會偏低，要引用就用摘要裡的校正平均與扣空閒能量；不到 5 秒的
  工作誤差大。
- 記憶體是程序樹 RSS 相加（共用頁重複算、取樣間的尖峰會漏）；GPU 的 GTT／VRAM 另記
  整機增量。
- NPU 功耗欄的讀法與限制見[NPU 功耗紀錄](../../results/linux-7.0.0-44/npu-power-telemetry/README.md)。

## 驗過什麼

**公開版（本目錄）**：在目標機上用暫存目錄跑過，沒有用 GPU 或 NPU，27／27 項通過：
腳本語法；成功、失敗、參數錯誤的結束碼；同一個鎖會排隊；合計超過記憶體上限會等、
前一件結束才放行；死掉程序的登記會清掉；`--check`；`npurun` 的參數與紀錄（**用假的
`sudo`，沒有實際提權**）；`flightrec` 的 16 欄、`P` 行、`M` 行、停掉後沒有殘留日誌
程序；`measure` 的說明與結束碼。`flightrec_receive.sh` 另從另一台機器實際連了約 9 秒
（8 筆每秒資料、1 行 `M`），沒有測斷線重連。

**實際在用的版本**：`measure` 公開版只改了說明文字裡的一行用法，改之前那支的自我
測試 13／13 通過（當時另有一件處理器工作占約 7 條執行緒）。其他幾支公開版是由實際
使用的版本改成路徑、介面可設定，**沒有取代現場正在用的版本**。

實際在用的 `flightrec` 在[第二次硬重開](../../incidents/2026-12-04-data-fabric-sync-flood.md)時，
另一台機器上留下了當掉前的每秒紀錄。

還沒驗：`K` 行（測試期間沒有新的核心訊息）、真的記憶體不足時的 `M` 行（只靠調高門檻
逼出來）、公開版遇到真的硬重開、其他機器或發行版。
