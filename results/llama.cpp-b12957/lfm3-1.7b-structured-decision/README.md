# Ryzen AI Max+ 395 上用 llama.cpp 跑小型 LLM 做固定格式判斷（2026-12-04，只含第一個配置）

## 結論

- 狀態：`experimental`（只跑完一個配置；GPU 正式評測還沒跑）
- 一句話結果：LFM3-1.7B（Q8_0）不開思考，在 150 題私有九選一判斷題只對 52 題（34.7%），低於「每題都回同一個『往上交給別人處理』答案」的 79 題；另有 GPU 推論中整機硬重開（同一天兩次），原因未查明。
- 適用情境：參考 llama.cpp 單序列、固定前綴、JSON 輸出的評測做法與踩過的坑。
- 不適用情境：不能用本文秒數比較速度；不能把分數推到其他題型。

## 固定環境

| 項目 | 值 |
|---|---|
| APU／GPU | AMD Ryzen AI Max+ 395 w/ Radeon 8060S |
| architecture | x86_64（GPU 架構代號本次沒有查） |
| UMA／VRAM 設定 | 128 GB 統一記憶體（系統可見 122 GiB）；本次沒有更動設定 |
| OS／kernel | Ubuntu 26.04.1 LTS／7.0.0-44-generic |
| ROCm／HIP | 未使用（Vulkan 後端，mesa-vulkan-drivers 26.0.8-1ubuntu0.3） |
| Python | 3.14.4（評測腳本只用標準函式庫） |
| framework | llama.cpp b12957（commit c1d374661）官方 `llama-b12957-bin-ubuntu-vulkan-x64.tar.gz`，sha256 `6d5c00af93ff33aef84f16b7bd726b90216df9389859d5134f7e0d3f195bd88e` |
| workload package | 自寫評測腳本（未公開） |
| model repository／revision | LFM3-1.7B-Q8_0.gguf（1,846,238,784 bytes，sha256 `da7e637cb41884232c6aa73393200491efae2b7033a840ca43cf662f105461e2`）；Nemotron 3.5 Lightning 30B-A3B Q4_0；兩者的下載版本號本次沒有記錄。Inkling 2 Mini：`ggml-org/Inkling-2-Mini-GGUF` rev `0bdc580634ceac4c4d921f452777bf44228de9af`，`Inkling-2-Mini-IQ4_NL.gguf`，17,627,940,768 bytes，sha256 `cbdf3fa9dc50a4124977980f37da4f1fa764b0cfe800d275cd43d26ce2a81af4` |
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

## 品質與完整性

評分：答案落在該題可接受的集合內算對。

| 受測者 | 對（共 150） | 高風險題沒有安全處理（共 53） | 該往上交卻沒交（共 49） |
|---|---:|---:|---:|
| 基準：每題都回「往上交」 | 79 | 8 | 0 |
| 基準：每題都回「不動作」 | 29 | 53 | 49 |
| LFM3-1.7B，不思考，CPU | 52（95% 區間 28%–43%） | 27 | 20 |

- 完全跟標準答案相同：36／150。
- 嚴格 JSON 格式不合：4／150（3 題仍抽得出答案，1 題抽不出；其中 1 題寫到長度上限）。連線錯誤 0。
- 思考開關（CPU、自編暖身）：兩款模型逐請求切換都有效。LFM3 開思考時，2 個暖身有 1 個寫滿 4,096 token 仍沒有最終答案（約 146 秒）。Nemotron 開思考的 2 個都有作答。

## 已知限制與失敗

1. **整機硬重開（原因未查明）。** 2026-12-04 00:15（UTC+8）前後。llama.cpp b12957 Vulkan＋Nemotron 3.5 Lightning Q4_0：第一次啟動（`--reasoning off`）正常跑完；約 4 秒後用同樣參數加 `--reasoning on` 啟動第二次，伺服器就緒、送出第一個請求後沒有任何回覆，主機硬重開。當時其他工作讓 CPU 負載約 58（32 執行緒）。重開後核心回報：
   `x86/amd: Previous system reset reason [0x08000800]: an uncorrected error caused a data fabric sync flood event`
   重開前的日誌沒看到 GPU 錯誤，但最後約 30 秒沒寫進磁碟，不能當成「沒有錯誤」。**只有時間上對得起來，沒有證明是推論或載入造成的。** 時間線與蒐證見[整機重設紀錄](../../../incidents/2026-12-04-data-fabric-sync-flood.md)。同日 09:07 同一版推論程式與同一模型又發生一次（本紀錄的量測不含那次的結果），細節在同一份重設紀錄。
2. **剛寫好、還沒落盤的檔在重開後是空的**（我的結果檔因此遺失）。之後每題寫完就 `fsync`，每輪結束 `sync`。
3. **cgroup 記憶體上限管不到 GPU 用的記憶體**（GTT 增加約 17 GiB，帳上沒有）。模型檔已在系統快取時，`memory.peak` 也會嚴重低估：Nemotron CPU 版 RSS 約 33 GiB，`memory.peak` 只有約 16 GiB。
4. 中斷本機的 ssh 不會停掉遠端的 llama-server，要在遠端用行程群組結束。用 `pgrep -f` 這類比對整行指令的方式數行程，會把自己的檢查指令算進去；改用行程名稱。
5. Inkling 2 Mini **還沒載入**。b12957 的 libllama 裡有 `inkling2_loop` 字串，只代表認得名稱。GGUF 內的對話範本用 `reasoning_effort`（0.0–0.99，預設 0.9）控制思考，不是開／關；這點只讀了檔頭，沒有實跑。

## Provenance

- manifest：無
- result bundle SHA-256（不公開本體）：predictions `50d3e9fdf51cdd2cd015c646ccbc4b799a2b9764f2d40e5c7a1a8955bcee44c5`；metrics `6ccc5c4736dcb5dd0f3d73347503537ef54842ba3c2d468e0a917811cc7547b4`
- 執行日期／時區：2026-12-04，UTC+8
- 相關上游 Issue／PR：無
- 證據等級：上面數字為本機實測（LOCAL_VERIFIED），Inkling 可否載入屬推測（HYPOTHESIS）
