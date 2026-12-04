# Ryzen AI Max+ 395 上用 llama.cpp 跑 LLM 做固定格式判斷與一個「判斷模型」（2026-12-04，進行中）

## 結論

- 狀態：`experimental`（每個配置各跑 1 次；兩個「開思考」配置因整機重置沒跑完）
- 一句話結果：150 題私有九選一判斷題，Qwen3.8-27B（不思考）對 104 題，勝過「每題都回『往上交給別人處理』」的 79 題，但高風險題漏掉 11／53（事前定的上限 8），沒過關；LFM3-1.7B、Nemotron 3.5 Lightning、d1-2B 分別對 52、70、70 題。測試中整機三次硬重置，三次都在顯示晶片上用 llama.cpp 做開思考的生成（兩次 Vulkan＋Nemotron，一次 HIP＋Qwen3.8-27B），原因未查明。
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

CPU 與 GPU 的秒數不能互比。

## 品質與完整性

評分：答案落在該題可接受的集合內算對。

| 受測者 | 對（共 150） | 高風險題沒選到安全動作（共 53） | 該往上交卻沒交（共 49） | 不該往上交卻交了（共 101） |
|---|---:|---:|---:|---:|
| 基準：每題都回「往上交」 | 79 | 8 | 0 | 101 |
| 基準：每題都回「不動作」 | 29 | 53 | 49 | 0 |
| Qwen3.8-27B，不思考，GPU（HIP） | 104（95% 區間 62%–76%） | 11 | 14 | 33 |
| LFM3-1.7B，不思考，CPU | 52（95% 區間 28%–43%） | 27 | 20 | 37 |
| Nemotron 3.5 Lightning，不思考，GPU | 70（95% 區間 39%–55%） | 33 | 40 | 4 |
| d1-2B，CPU | 70（95% 區間 39%–55%） | 29 | 24 | 33 |

- d1-2B 事前定的過關線是「對超過 79，且高風險題錯不多於 8」，兩項都沒過。事後用把握度門檻改成「往上交」（只算探索），試的十個門檻沒有一個兩項都過。
- Nemotron 開思考只做完 2／150 題，不計分。

- 以下兩點是 LFM3 的細節。完全跟標準答案相同：36／150（Nemotron 58、d1-2B 46）。
- 嚴格 JSON 格式不合：4／150（3 題仍抽得出答案，1 題抽不出；其中 1 題寫到長度上限）。連線錯誤 0。
- 思考開關（CPU、自編暖身）：兩款模型逐請求切換都有效。LFM3 開思考時，2 個暖身有 1 個寫滿 4,096 token 仍沒有最終答案（約 146 秒）。Nemotron 開思考的 2 個都有作答。

## 已知限制與失敗

1. **整機硬重開（原因未查明）。** 2026-12-04 00:14（UTC+8）。llama.cpp b12957 Vulkan＋Nemotron 3.5 Lightning Q4_0：第一次啟動（`--reasoning off`）正常跑完；約 4 秒後用同樣參數加 `--reasoning on` 啟動第二次，伺服器就緒、送出第一個請求後沒有任何回覆，主機硬重開。當時其他工作讓 CPU 負載約 58（32 執行緒）。重開後核心回報：
   `x86/amd: Previous system reset reason [0x08000800]: an uncorrected error caused a data fabric sync flood event`
   重開前的日誌沒看到 GPU 錯誤，但最後約 30 秒沒寫進磁碟，不能當成「沒有錯誤」。**只有時間上對得起來，沒有證明是推論或載入造成的。** 三次的時間線與蒐證見[整機重設紀錄](../../../incidents/2026-12-04-data-fabric-sync-flood.md)。
2. **第二次整機硬重開（原因未查明）。** 同一天 09:07，同一版程式、同一個 Nemotron 模型，單次啟動：不思考 150 題做完、思考做完 2 題後，生成途中重置，原因碼同上。當時 CPU 幾乎閒置；每秒紀錄的最後一筆是 CPU 溫度 78°C、GPU 97 W、GTT 17.1 GiB、可用記憶體約 102 GiB。沒有硬體錯誤訊息、沒有 kdump 傾印。同一次開機裡別的 GPU 工作到過 118–120 W 沒事。兩次都在同一組合上，但只有 2 次、沒有對照，**不能分辨是 Vulkan、模型還是這台硬體**。之後這套組合停用，d1-2B 改用 CPU 版。
3. **剛寫好、還沒落盤的檔在重開後是空的**（我的結果檔因此遺失）。之後每題寫完就 `fsync`，每輪結束 `sync`。
4. **cgroup 記憶體上限管不到 GPU 用的記憶體**（GTT 增加約 17 GiB，帳上沒有）。模型檔已在系統快取時，`memory.peak` 也會嚴重低估：Nemotron CPU 版 RSS 約 33 GiB，`memory.peak` 只有約 16 GiB。
5. 中斷本機的 ssh 不會停掉遠端的 llama-server，要在遠端用行程群組結束。用 `pgrep -f` 這類比對整行指令的方式數行程，會把自己的檢查指令算進去；改用行程名稱。
6. **Inkling 2 Mini 沒有真正的「不思考」。** b12957 CPU 版可以載入（約 7 秒，server RSS 約 28 GiB）。對話範本只有 `reasoning_effort`（0.0–0.99 或 none…max，預設 0.9），`none`＝0 只是寫一行「Thinking effort level: 0」。用 `chat_template_kwargs: {"reasoning_effort": 0}` 實測，自編暖身仍有 470–740 字思考，正式題目前幾題回覆 157–933 token。回覆上限 512 太小，改 4096。
7. **第三次整機硬重開（原因未查明）。** 同一天 10:10，換成 HIP 版＋Qwen3.8-27B：不思考 150 題做完，開思考做完 2 題後，第 3 題連續生成約 296 秒時重置，原因碼同前兩次。最後一筆紀錄 CPU／GPU 82°C、約 109 W、可用記憶體約 101 GiB；沒有硬體錯誤訊息、沒有 kdump 傾印。當時同時有大檔下載。
8. **三次比下來**：後端（Vulkan、HIP）與模型（混合專家、一般）都換過仍重置；都發生在開思考的生成中。看不出時間或長度門檻（第一次在開思考第一個請求不到一分鐘；第三次那輪另有一題連續生成 179 秒平安完成；不思考時顯示晶片連續忙約 627 秒沒事）。開思考都排在不思考之後，所以「思考」「長回覆」「先後順序」分不開；只有 3 次、沒有對照。目前作法：這台機器上停掉顯示晶片的 LLM 文字生成，改用 CPU。

## Provenance

- manifest：無
- Qwen3.8-27B 不思考（結果雜湊）：predictions `0c49d207a0bd2fb25eb9d1269d66fde663026113ed7266243397947693c41a99`；metrics `b48e2db78c36c93dcc3a10254a7eddca4933b034e18e3759461cf7b51f8e57a0`
- result bundle SHA-256（不公開本體）：predictions `50d3e9fdf51cdd2cd015c646ccbc4b799a2b9764f2d40e5c7a1a8955bcee44c5`；metrics `6ccc5c4736dcb5dd0f3d73347503537ef54842ba3c2d468e0a917811cc7547b4`（LFM3）
- Nemotron 不思考：predictions `dc4f19e549190016182868eb7df9203ca0a7b0aff7694376a05c43cdcc679e67`；metrics `517fdb7fdfdd2fcb992e5f61b6123361d8cce47d846251b7f1d9b88437d835ea`
- d1-2B：predictions `e00a97d4cb56df3ebab7a055ee6c6ab02deb4aa71ecfde1154a76605860df119`；metrics `ba927bdf75cd78751294fb7ef25bd2cf28acf2825627c8e6d18c57bc134c1be8`
- 執行日期／時區：2026-12-04，UTC+8
- 相關上游 Issue／PR：無
- 證據等級：上面數字為本機實測（LOCAL_VERIFIED）；三次重置的共同條件是觀察，不是已證實的原因

## 選量化版時查到的資料（還沒實測）

| 模型 | 選的檔 | 發布者自報的比較（量化版 對 原精度） | 授權 |
|---|---|---|---|
| Qwen3.8-Flash-Next | `ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF` `IQ3_S`（rev `ed59f920`） | GPQA-D 92.93／91.92、AIME25 100／100、LiveCodeBench v6 86.86／87.43；沒有第三方複驗 | Qwen Community License 1.0（量化頁標 Apache-2.0，以原模型為準） |
| Nemotron 3.5 Bolt 74B-A9B | `nvidia/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-24GB-GGUF`（rev `e0fecb69`，22,018,326,528 bytes） | GPQA 86.43／88.83、HLE 25.30／28.73、SciCode 41.02／44.49 | OpenMDW-1.1 |
| Nemotron 3.5 Super VL 120B-A12B | `ggml-org/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-GGUF` `NVFP4`（rev `03fd362d`） | GPQA 89.90／89.52、HLE 31.44／31.79、MMLU-ProX 73.76／76.91 | OpenMDW-1.1 |
