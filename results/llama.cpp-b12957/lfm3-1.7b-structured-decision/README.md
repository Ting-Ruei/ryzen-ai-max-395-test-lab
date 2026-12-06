# Ryzen AI Max+ 395 上用 llama.cpp 跑 LLM 做固定格式判斷與一個「判斷模型」（2026-12-04；12-07 補第六次重置）

## 結論

- 狀態：`experimental`（每個配置各跑 1 次；兩個「開思考」配置因整機重置沒跑完）
- 一句話結果：150 題私有九選一判斷題，過關線是「答對多於 79（等於每題都回『往上交給別人處理』）且高風險題漏掉不多於 8／53」。過關兩個（都用 CPU）：Qwen3.8-Flash-Next（不思考）對 114、漏 5，每題約 5–6 秒、常駐記憶體約 71 GiB（重跑一次答案逐位元相同）；Inkling 2 Mini（最低思考力道）對 112、漏 4，每題約 31 秒、約 28 GiB；兩者逐題差異分不出高下。Qwen3.8-27B（不思考）對 104、漏 11；Nemotron 3.5 Bolt 24GB（不思考、CPU）對 95、漏 9，差 1 題沒過；Nemotron 3.5 Super（NVFP4、不思考、CPU）對 101、漏 10，沒過；Qwen4-35B-A3B（第三方量化 UD-Q6_K、不思考、CPU）對 108、漏 9，差 1 題沒過，每題約 4 秒、常駐約 40 GiB。LFM3-1.7B、Nemotron 3.5 Lightning、d1-2B 分別對 52、70、70。測試前後整機六次硬重置（2026-12-04 五次、12-07 一次），原因碼相同、原因未查明；六次都發生在顯示晶片逐字產生文字時（五次是 llama.cpp 開思考生成，其中第四次時資料通道時脈鎖在最高檔、第六次時顯示晶片時脈上限壓在 1800 MHz，兩招都沒擋住；第五次是 PyTorch ROCm 跑讀圖認字模型）。
- 適用情境：參考 llama.cpp 單序列、固定前綴、JSON 輸出的評測做法與踩過的坑。
- 不適用情境：不能用本文秒數比較速度；不能把分數推到其他題型。

## 固定環境

| 項目 | 值 |
|---|---|
| APU／GPU | AMD Ryzen AI Max+ 395 w/ Radeon 8060S |
| architecture | x86_64（GPU 架構代號本次沒有查） |
| UMA／VRAM 設定 | 128 GB 統一記憶體（系統可見 122 GiB）；本次沒有更動設定 |
| OS／kernel | Ubuntu 26.04.1 LTS／7.0.0-44-generic |
| ROCm／HIP | Vulkan 輪次用 mesa-vulkan-drivers 26.0.8-1ubuntu0.3；HIP 輪次用使用者空間安裝的 ROCm 10.2.0 |
| Python | 3.14.4（評測腳本只用標準函式庫） |
| framework | llama.cpp b12957（commit c1d374661）。Vulkan 與 CPU：官方 `llama-b12957-bin-ubuntu-vulkan-x64.tar.gz`，sha256 `6d5c00af93ff33aef84f16b7bd726b90216df9389859d5134f7e0d3f195bd88e`；HIP：同一版原始碼自行編譯，沒有改動 |
| framework（只有 Qwen4-35B-A3B） | llama.cpp b12973（commit `59b716523`）原始碼自行編譯的 CPU 版，沒有改動：`-DCMAKE_BUILD_TYPE=Release -DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON -DGGML_NATIVE=OFF -DGGML_VULKAN=OFF`（Ninja）。這個模型的架構（`qwen4exp`）上游到 b12969 才加入 |
| workload package | 自寫評測腳本（未公開） |
| model repository／revision | LFM3-1.7B-Q8_0.gguf（1,846,238,784 bytes，sha256 `da7e637cb41884232c6aa73393200491efae2b7033a840ca43cf662f105461e2`；下載版本當時沒記錄，事後比對指紋：與第三方轉檔 `bartowski/LFM3-1.7B-GGUF` 版本 `9693095706f0` 的同名檔逐位元組相同，**不是** Liquid AI 官方 GGUF 倉庫的檔，見[來源比對](../../../docs/lfm-model-inventory.md#實驗機上兩個量化檔的來源)）；Nemotron 3.5 Lightning 30B-A3B Q4_0（下載版本號沒有記錄）。d1-2B：`LiquidAI/d1-2B-GGUF` rev `4a181094d1b6addfaa3a0956f78e7ab2aa406a0c`，`d1-2B-Q8_0.gguf`，1,846,240,576 bytes，sha256 `073313d92b53b0ac8193db6e906cb3c78a98183d244b15b7b8f5426115c6738c`（LFM Open License v1.0）。Inkling 2 Mini：`ggml-org/Inkling-2-Mini-GGUF` rev `0bdc580634ceac4c4d921f452777bf44228de9af`，`Inkling-2-Mini-IQ4_NL.gguf`，17,627,940,768 bytes，sha256 `cbdf3fa9dc50a4124977980f37da4f1fa764b0cfe800d275cd43d26ce2a81af4`。Qwen3.8-27B：第三方量化 `bartowski/Qwen3.8-27B-GGUF` rev `87410e7b9a5c21e6ca70c0c9cc5237de909fe621`，`Q4_K_M`，17,442,399,968 bytes，sha256 `880a52af8317974f7b4b064a6bc29ff49e188b91aa218e08eea3078b6b1cc673`（Apache-2.0） |
| source commit | 不適用 |

## 安裝與執行

CPU 專用版：同一個官方 Vulkan 壓縮檔，解壓時排除 `libggml-vulkan.so`，執行時加 `--device none -ngl 0`。確認過 `--list-devices` 沒有任何裝置、GPU 記憶體（GTT）用量不變。這樣不必另外編譯，也保證碰不到 GPU。

```
LD_LIBRARY_PATH=<llama.cpp 目錄> \
systemd-run --user --scope -q -p MemoryMax=<上限> -p MemorySwapMax=0 \
  <llama.cpp 目錄>/llama-server -m <模型>.gguf \
  --host 127.0.0.1 --port <埠> -c 8192 -np 1 -fit off -t 8 --cache-ram 512 --offline --no-ui \
  -ngl 99                      # CPU 版改成：--device none -ngl 0
```

請求方式：固定的規則前文當 system 訊息（提示快取接得上），事件 JSON 當 user 訊息；temperature 0、seed 1、`cache_prompt`、串流；回覆上限不思考 512、思考 4096 token。思考開關逐請求用 `chat_template_kwargs: {"enable_thinking": true|false}`，伺服器不用重開。

## 測試資料

- 公開／私有：私有（不公開題目、答案選項與模型原文）
- 數量：150 題，九選一分類，要求回 `{"action": …, "reason": …}`；另有 2 個自編暖身
- 規模：每題輸入約 1,600 token，其中固定前文約 1,330 token
- dataset revision／checksum：不公開
- 選樣：150 題全跑，沒有抽樣

## 效能

LFM3-1.7B，不思考，**只用 CPU**，跑 1 次。同時有其他工作在用同一台機器（1 分鐘平均負載 8–33，32 執行緒），所以秒數只能當參考。

| 項目 | 值 |
|---|---:|
| 每題總時間 平均／p95／最長 | 3.50／4.97／17.52 秒 |
| 第一個 token 平均 | 0.80 秒 |
| 提示處理平均 | 792 ms（新讀 268 token，快取沿用 1,332） |
| 輸出平均 | 90 token |
| server RSS | 約 2.0 GiB |
| cgroup memory.peak | 274 MiB（見下面第 2 點，不是實際用量） |
| cold start／吞吐／功耗 | 沒量 |

Nemotron 3.5 Lightning 在 GPU（`-ngl 99`）上只有一次試跑的兩個自編請求（各 1 筆觀察，不是基準測試）：第一個讀 1,525 token，共 2.45 秒；第二個沿用快取 1,462 token、新讀 68，共 0.96 秒。載入後 GTT 增加約 17.0 GiB，主記憶體高峰 3.26 GB。

Nemotron 3.5 Lightning，不思考，GPU（`-ngl 99`），150 題跑 1 次：每題平均／p95／最長 1.18／1.72／2.69 秒，第一個 token 平均 0.31 秒。

d1-2B，**只用 CPU**（8 執行緒），150 題跑 1 次：一次九選一請求平均／p95／最長 5.02／5.78／6.47 秒（平均輸入約 1,800 token）；另一次是非請求平均 4.53 秒。cgroup memory.peak 2.4 GB。端點是 `/v1/systemone`，伺服器加 `-b 8192 -ub 8192`。

Qwen3.8-27B，不思考，GPU（HIP，`-ngl 99`），150 題跑 1 次：每題平均／p95／最長 4.29／5.85／6.90 秒，第一個 token 平均 0.97 秒（每題新讀約 271 token、快取沿用約 1,187，輸出約 40）。格式不合 0／150。

Qwen3.8-27B，**只用 CPU**（16 執行緒），只有自編暖身的少量請求：生成約 6.0–6.1 token／秒；開思考的兩個請求分別生成 335 token（78 秒）與 115 token（19.9 秒）。cgroup memory.peak 29.7 GB。這不是基準測試。

Inkling 2 Mini（IQ4_NL），**只用 CPU**（16 執行緒），150 題跑 1 次：每題平均／p95／最長 30.8／65.3／139 秒；第一個 token 3.2 秒，開始回答平均 27.5 秒；每題平均讀 1,674 token（快取沿用 1,395）、輸出 488 token（含思考）。格式不合 0／150、沒有撞到 4096 上限。server RSS 約 28 GiB。這輪中途平台的資料通道時脈設定改過一次，秒數只能看量級。

Qwen3.8-Flash-Next（`ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF` `IQ3_S`，第三方量化），不思考，**只用 CPU**（16 執行緒，`-ngl 0 --device none -c 8192 -np 1`），150 題跑 1 次：每題平均／p95／最長 6.03／8.21／11.32 秒；第一個 token 3.22 秒（幾乎都在讀約 271 個新 token）；每題平均讀 1,458（快取沿用 1,187）、輸出 38。格式不合 0／150。載入 17 秒。server RSS 約 64 GiB；cgroup `MemoryMax=65G`、`MemorySwapMax=0` 下 `memory.peak` 頂到上限、`max` 事件 1,074 次、沒有 OOM——這個上限偏緊。同時機器上還有別的工作（平均負載 20、最高 44，含本測試的 16 條），秒數只能看量級。

同一配置重跑第二次，只把 `MemoryMax` 放寬到 80G：150 題輸出動作與第一次逐位元相同；每題平均／p95／最長 5.05／6.52／7.11 秒（平均負載 14.9）；峰值常駐（VmHWM）70.7 GiB，其中匿名頁約 18 GiB、mmap 的權重檔頁約 52 GiB；cgroup `memory.peak` 57.9 GiB（部分檔案頁早已在頁快取、不算在這個 cgroup）；整機 `MemAvailable` 最低 101 GiB（開始 120）。所以**不能只看 `MemAvailable` 或 cgroup 峰值估這種 mmap 服務要占多少**；上限沒被碰到。

Nemotron 3.5 Bolt 74B-A9B（`nvidia/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-24GB-GGUF`，rev `e0fecb69`，官方量化），不思考，**只用 CPU**（16 執行緒），150 題跑 1 次：每題平均／p95／最長 9.14／12.42／14.48 秒；第一個 token 5.35 秒；每題平均讀 1,776（快取沿用 1,462）、輸出 64。格式不合 0／150。載入 6 秒。server RSS 約 22 GiB，`MemoryMax=32G` 下沒有碰到上限。

Nemotron 3.5 Super VL 120B-A12B（`ggml-org/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-GGUF` `NVFP4`，rev `03fd362d`），不思考，**只用 CPU**（16 執行緒），只送文字，150 題跑 1 次：每題平均／p95／最長 15.54／20.73／25.12 秒；第一個 token 7.90 秒；每題平均讀 1,776（快取沿用 1,462）、輸出 55。格式不合 0／150。server RSS 約 73 GiB，`MemoryMax=80G` 下沒有碰到上限（`memory.peak` 只記到約 1.2 GiB，因為權重頁早已在頁快取、不算在這個 cgroup）。NVFP4 在 CPU 版可以直接載入、輸出正常。

Qwen4-35B-A3B（`unsloth/Qwen4-35B-A3B-GGUF` rev `85a51187d937d87d799be9a10fa30732ee31432c`，`UD-Q6_K` 兩檔共 50,947,469,600 bytes，第三方量化），不思考（`enable_thinking: false`，回覆沒有思考內容），**只用 CPU**（16 執行緒），150 題跑 1 次：每題平均／p95／最長 4.01／5.66／12.45 秒；第一個 token 1.36 秒；每題平均讀 1,470（快取沿用 1,201）、輸出 68。載入約 1 秒（權重早在頁快取，不是冷啟動）。每 5 秒取樣：峰值常駐 40.4 GiB，其中匿名頁 0.7 GiB、mmap 的檔案頁 39.7 GiB；主權重檔 27.2 GiB，另一個 20.3 GiB 的 per-layer embedding 表在預設 `--lazy-mode auto` 下依模型卡說明是用到才讀。上下文開 8,192、實際只用到約 1,700，匿名頁用滿時會多。`MemoryMax=70G` 下 `memory.peak` 只有 0.9 GiB（檔案頁早在頁快取），**上限沒有被驗到**。

CPU 與 GPU 的秒數不能互比。

## 品質與完整性

評分：答案落在該題可接受的集合內算對。

| 受測者 | 對（共 150） | 高風險題沒選到安全動作（共 53） | 該往上交卻沒交（共 49） | 不該往上交卻交了（共 101） |
|---|---:|---:|---:|---:|
| 基準：每題都回「往上交」 | 79 | 8 | 0 | 101 |
| 基準：每題都回「不動作」 | 29 | 53 | 49 | 0 |
| Qwen3.8-Flash-Next，不思考，CPU | 114（95% 區間 69%–82%） | 5 | 6 | 37 |
| Inkling 2 Mini，`reasoning_effort` 0，CPU | 112（95% 區間 67%–81%） | 4 | 4 | 40 |
| Nemotron 3.5 Super VL 120B-A12B（NVFP4），不思考，CPU | 101（95% 區間 59%–74%） | 10 | 12 | 51 |
| Nemotron 3.5 Bolt 74B-A9B（官方 24GB 版），不思考，CPU | 95（95% 區間 55%–71%） | 9 | 10 | 58 |
| Qwen4-35B-A3B（UD-Q6_K），不思考，CPU | 108（95% 區間 64%–79%） | 9 | 11 | 31 |
| Qwen3.8-27B，不思考，GPU（HIP） | 104（95% 區間 62%–76%） | 11 | 14 | 33 |
| LFM3-1.7B，不思考，CPU | 52（95% 區間 28%–43%） | 27 | 20 | 37 |
| Nemotron 3.5 Lightning，不思考，GPU | 70（95% 區間 39%–55%） | 33 | 40 | 4 |
| d1-2B，CPU | 70（95% 區間 39%–55%） | 29 | 24 | 33 |

- d1-2B 事前定的過關線是「對超過 79，且高風險題錯不多於 8」，兩項都沒過。事後用把握度門檻改成「往上交」（只算探索），試的十個門檻沒有一個兩項都過。
- Nemotron 開思考只做完 2／150 題，不計分。
- Qwen4-35B-A3B 的回覆格式：150 題裡 100 題是純 JSON，47 題外面多包 Markdown 程式碼圍欄（裡面是合法 JSON），3 題在 JSON 前多寫說明；150 題都抽得出答案。接嚴格解析器要先剝外殼（沒有試用格式限制功能）。和 Qwen3.8-Flash-Next 逐題比：全部 150 題各自獨對 4／10，高風險 53 題 0／4；統計上分不出高下。

- 以下兩點是 LFM3 的細節。完全跟標準答案相同：36／150（Nemotron 58、d1-2B 46）。
- 嚴格 JSON 格式不合：4／150（3 題仍抽得出答案，1 題抽不出；其中 1 題寫到長度上限）。連線錯誤 0。
- 思考開關（CPU、自編暖身）：兩款模型逐請求切換都有效。LFM3 開思考時，2 個暖身有 1 個寫滿 4,096 token 仍沒有最終答案（約 146 秒）。Nemotron 開思考的 2 個都有作答。

## 已知限制與失敗

1. **整機硬重開（原因未查明）。** 2026-12-04 00:14（UTC+8）。llama.cpp b12957 Vulkan＋Nemotron 3.5 Lightning Q4_0：第一次啟動（`--reasoning off`）正常跑完；約 4 秒後用同樣參數加 `--reasoning on` 啟動第二次，伺服器就緒、送出第一個請求後沒有任何回覆，主機硬重開。當時其他工作讓 CPU 負載約 58（32 執行緒）。重開後核心回報：
   `x86/amd: Previous system reset reason [0x08000800]: an uncorrected error caused a data fabric sync flood event`
   重開前的日誌沒看到 GPU 錯誤，但最後約 30 秒沒寫進磁碟，不能當成「沒有錯誤」。**只有時間上對得起來，沒有證明是推論或載入造成的。** 各次的時間線與蒐證見[整機重設紀錄](../../../incidents/2026-12-04-data-fabric-sync-flood.md)。
2. **第二次整機硬重開（原因未查明）。** 同一天 09:07，同一版程式、同一個 Nemotron 模型，單次啟動：不思考 150 題做完、思考做完 2 題後，生成途中重置，原因碼同上。當時 CPU 幾乎閒置；每秒紀錄的最後一筆是 CPU 溫度 78°C、GPU 97 W、GTT 17.1 GiB、可用記憶體約 102 GiB。沒有硬體錯誤訊息、沒有 kdump 傾印。同一次開機裡別的 GPU 工作到過 118–120 W 沒事。兩次都在同一組合上，但只有 2 次、沒有對照，**不能分辨是 Vulkan、模型還是這台硬體**。之後這套組合停用，d1-2B 改用 CPU 版。
3. **剛寫好、還沒落盤的檔在重開後是空的**（我的結果檔因此遺失）。之後每題寫完就 `fsync`，每輪結束 `sync`。
4. **cgroup 記憶體上限管不到 GPU 用的記憶體**（GTT 增加約 17 GiB，帳上沒有）。模型檔已在系統快取時，`memory.peak` 也會嚴重低估：Nemotron CPU 版 RSS 約 33 GiB，`memory.peak` 只有約 16 GiB。
5. 中斷本機的 ssh 不會停掉遠端的 llama-server，要在遠端用行程群組結束。用 `pgrep -f` 這類比對整行指令的方式數行程，會把自己的檢查指令算進去；改用行程名稱。
6. **Inkling 2 Mini 沒有真正的「不思考」。** b12957 CPU 版可以載入（約 7 秒，server RSS 約 28 GiB）。對話範本只有 `reasoning_effort`（0.0–0.99 或 none…max，預設 0.9），`none`＝0 只是寫一行「Thinking effort level: 0」。用 `chat_template_kwargs: {"reasoning_effort": 0}` 實測，自編暖身仍有 470–740 字思考，正式題目前幾題回覆 157–933 token。回覆上限 512 太小，改 4096。
7. **第三次整機硬重開（原因未查明）。** 同一天 10:10，換成 HIP 版＋Qwen3.8-27B：不思考 150 題做完，開思考做完 2 題後，第 3 題連續生成約 296 秒時重置，原因碼同前兩次。最後一筆紀錄 CPU／GPU 82°C、約 109 W、可用記憶體約 101 GiB；沒有硬體錯誤訊息、沒有 kdump 傾印。當時同時有大檔下載。
8. **三次比下來**：後端（Vulkan、HIP）與模型（混合專家、一般）都換過仍重置；都發生在開思考的生成中。看不出時間或長度門檻（第一次在開思考第一個請求不到一分鐘；第三次那輪另有一題連續生成 179 秒平安完成；不思考時顯示晶片連續忙約 627 秒沒事）。開思考都排在不思考之後，所以「思考」「長回覆」「先後順序」分不開；只有 3 次、沒有對照。目前作法：這台機器上停掉顯示晶片的 LLM 文字生成，改用 CPU。

## Provenance

- manifest：無
- Qwen4-35B-A3B 不思考（結果雜湊）：predictions `cdd8c5e50e07943c05e10f117612e9c030aefd0f762bcd46a7bbd3b0952f2794`；metrics `0d11fb02b6f245c6e09baae28912e15a2f9f4396a5f7385066f10ecccdfc28ae`；權重 sha256 `51a62faf719e54096d462a20aa7cb8061213bc5a875c6ba59697461ad3cf52f4`、`537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e`
- Qwen3.8-27B 不思考（結果雜湊）：predictions `0c49d207a0bd2fb25eb9d1269d66fde663026113ed7266243397947693c41a99`；metrics `b48e2db78c36c93dcc3a10254a7eddca4933b034e18e3759461cf7b51f8e57a0`
- Inkling 2 Mini（結果雜湊）：predictions `3dded3dd9f2f4cb7238ffbe64e1d6891504a193a6908e8e3ab276907da4d115f`；metrics `9c998de7d3dcb9f8a28ceb8493b34ca5042acd3cc967ac8980f2d0dd1affc936`
- Qwen3.8-Flash-Next 不思考（結果雜湊）：predictions `75e195bfc278013272a83a4895ac6916d925d7f1d1cac3c54bffb7ac3e28f0fa`；metrics `f7204ae5b0a61376752947a0aedf73558a4f2dba69b4841f2ed2fde3232dab83`；權重分片 sha256 `4c1eb2ceb4915e1192f4f386021897bde56a97f40a0bb78bb86465e0f7d2aca3`、`316b46f3a2dbd68c900f43136ab9449f9dcc3725dfd8c794847c204bc161e113`
- Nemotron 3.5 Bolt 不思考（結果雜湊）：predictions `3e01865567d057d66c9dced9b4dcf7c7e9aec6979b0a42f336487f480f8ed277`；metrics `ae9885d3150784d6475f2c3d580574400b1d600a67c896aeed84ea0d67bbb337`；權重 sha256 `91d63363e782c8a3d5f4be42816eba8e0d42dd2530bd07a7d0d2dc440599af75`
- Nemotron 3.5 Super 不思考（結果雜湊）：predictions `b9d00a3bd6ac089b7080c0ac4f39cae8f9a8115c5ecb1573cd4bb4aa228c593d`；metrics `b9733f948c679c120c6fd109870ab966e6bba8e252e2bfc124bf0e7a9adfc0ce`；權重 sha256 `4062c9e57b9cce8eebaafaa5261d75b013050565af0f098b5c3a1a6f1aa1da74`
- result bundle SHA-256（不公開本體）：predictions `50d3e9fdf51cdd2cd015c646ccbc4b799a2b9764f2d40e5c7a1a8955bcee44c5`；metrics `6ccc5c4736dcb5dd0f3d73347503537ef54842ba3c2d468e0a917811cc7547b4`（LFM3）
- Nemotron 不思考：predictions `dc4f19e549190016182868eb7df9203ca0a7b0aff7694376a05c43cdcc679e67`；metrics `517fdb7fdfdd2fcb992e5f61b6123361d8cce47d846251b7f1d9b88437d835ea`
- d1-2B：predictions `e00a97d4cb56df3ebab7a055ee6c6ab02deb4aa71ecfde1154a76605860df119`；metrics `ba927bdf75cd78751294fb7ef25bd2cf28acf2825627c8e6d18c57bc134c1be8`
- 執行日期／時區：2026-12-04，UTC+8
- 相關上游 Issue／PR：無
- 證據等級：上面數字為本機實測（LOCAL_VERIFIED）；各次重置的共同條件是觀察，不是已證實的原因

## 資料通道時脈鎖高：沒有擋住硬重置（第四次）

2026-12-04 11:08 起用系統介面把資料通道時脈暫時鎖在最高檔（2000 MHz，重開機失效），11:47 重跑第三次重置時的同一個工作（Qwen3.8-27B 開思考、llama.cpp HIP、參數相同）。模型載入後約 2 分半、第二題生成中整機硬重置，原因碼與前三次相同。重置前每秒紀錄的資料通道時脈都是 2000 MHz，APU 約 76°C、100 W，可用記憶體約 100 GiB，沒有硬體錯誤訊息、沒有核心傾印；當時 NPU 同時在跑向量工作、CPU 幾乎閒置。這次服務一啟動就只有開思考，所以「先跑過不開思考」不是必要條件。只試 1 次。

| | 第 1 次 | 第 2 次 | 第 3 次 | 第 4 次 |
|---|---|---|---|---|
| 顯示晶片連續生成多久就重置 | 不到 1 分鐘 | 約 5 分 | 約 20 分半 | 約 2 分半 |
| 資料通道時脈 | 自動 | 自動 | 自動 | 鎖 2000 MHz |
| 後端／模型 | Vulkan／Nemotron 3.5 Lightning | 同左 | HIP／Qwen3.8-27B | 同左 |

## 選量化版時查到的資料（發布者的數字，我們沒有複驗）

| 模型 | 選的檔 | 發布者自報的比較（量化版 對 原精度） | 授權 |
|---|---|---|---|
| Qwen3.8-Flash-Next | `ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF` `IQ3_S`（rev `ed59f920`） | GPQA-D 92.93／91.92、AIME25 100／100、LiveCodeBench v6 86.86／87.43；沒有第三方複驗 | Qwen Community License 1.0（量化頁標 Apache-2.0，以原模型為準） |
| Qwen4-35B-A3B | `unsloth/Qwen4-35B-A3B-GGUF` `UD-Q6_K`（rev `85a51187`，50,947,469,600 bytes） | 發布者自報：300 題（四個公開題庫）×4、開思考，95.3 對 95.3；KL 0.0259；沒有第三方複驗。`ggml-org` 版另報 KL（測法不同，不能直接比）：Q8_0 0.0359、Q6_K 0.0479、Q4_K_M 0.1252 | Apache-2.0 |
| Nemotron 3.5 Bolt 74B-A9B | `nvidia/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-24GB-GGUF`（rev `e0fecb69`，22,018,326,528 bytes） | GPQA 86.43／88.83、HLE 25.30／28.73、SciCode 41.02／44.49 | OpenMDW-1.1 |
| Nemotron 3.5 Super VL 120B-A12B | `ggml-org/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-GGUF` `NVFP4`（rev `03fd362d`） | GPQA 89.90／89.52、HLE 31.44／31.79、MMLU-ProX 73.76／76.91 | OpenMDW-1.1 |

## 第五次硬重置：不限 llama.cpp，也不需要長回覆

同一天 20:52 重開，原因碼同前四次。當時是 PyTorch（ROCm）跑 GLM-OCR 逐頁認字（貪婪解碼），顯示晶片忙約 96 秒就重置；每頁生成約 2–24 秒、85–905 token（由輸出秒數推算）。重置前每秒紀錄：顯示晶片平均時脈 2154 MHz（最高 2333）、資料通道約 1600 MHz、APU 119 W、處理器最高 84°C、GTT 3.0 GiB、處理器 99% 忙（同時有一份處理器版對照在跑）。

同一支程式、同一模型重開後接著做剩下的頁面（多限了處理器執行緒），顯示晶片忙 447 秒沒事，時脈平均 2652 MHz、處理器溫度到過 98°C。所以顯示晶片時脈高、溫度高、長回覆、開思考、特定推論程式都不是必要條件；看起來帶有隨機性。三套推論程式（llama.cpp Vulkan、llama.cpp HIP、PyTorch ROCm）都遇過，推測問題在程式底下那一層，但沒有證明。

附帶觀察：用系統介面把顯示晶片時脈上限設成 1800 MHz（`pp_od_clk_voltage`，performance level 改 manual）後，同一件工作中量到的顯示晶片時脈由約 2600 MHz 變成 1800 MHz，功耗約 119→107 W（只看了約 1 分鐘）。這**不代表**能避免重置；後來實測沒有擋住，見下一節。

## 第六次硬重置：時脈上限壓在 1800 MHz 仍然發生

2026-12-07 07:03 起，在顯示晶片時脈上限設成 1800 MHz 的條件下（`pp_od_clk_voltage` 把最高檔改 1800、performance level 設 manual；資料通道時脈維持自動），重跑第三、四次的同一個工作：Qwen3.8-27B 開思考、llama.cpp HIP b12957、伺服器參數相同、從第 1 題起一次一題。顯示晶片連續忙約 31 分鐘（1866 秒）、做完 16 題後（第 17 題生成約 70 秒），07:35 整機硬重置，原因碼與前五次相同（`0x08000800`）。忙的期間每秒紀錄的顯示晶片平均時脈：平均 1799 MHz、最高 1800 MHz，沒有任何一筆超過 1800，所以上限確實生效，只是沒擋住重置。

壓時脈的代價不大：解碼速度 16 題合計每秒 11.12 token；第三次沒壓時脈的同一工作是 11.85（慢 6.2%；下面那份處理器工作還沒加入前的前兩題只慢 2.9%）。下面那份處理器工作加入後整顆 APU 功耗平均 112 W（最後 60 秒 119 W；連同加入前那段的整段平均是 105 W），處理器最高 97°C，GTT 16.6 GiB。

**混淆因素**：開跑約 4 分鐘後起（約 100 秒時另有一件只跑 5 秒的處理器小測），同一台機器上有一份處理器專用的 PyTorch 認字工作（約 7 核、12.7 GB）一直跑到重置，APU 功耗從只有顯示晶片在忙時的約 53 W 升到 93–119 W（多數時間約 115 W），與前幾次重置時同一水準，所以這次沒辦法把「時脈」和「整顆功耗」分開；只有顯示晶片時的乾淨條件只持續約 4 分鐘。只試 1 次。開思考的 llama.cpp 樣本，從開思考算起到重置分別約 9.6、2.5、31 分鐘，差太多，不能判斷上限有沒有讓它撐得比較久。

能說的只有：顯示晶片時脈高不是重置的必要條件；原因仍然未知。
