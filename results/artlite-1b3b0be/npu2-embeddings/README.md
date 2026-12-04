# NPU（Artlite）文字向量：Qwen3 與 Jina v5 omni-small（2026-12-04）

## 結論
- 狀態：`experimental`
- 一句話結果：Qwen3 比對已完成；Jina v5 Omni 的 F16 與 Q8_0 各完成 36 筆標準向量比較及同一次載入三輪重跑。另有 IRON full-ELF 單筆試驗將 508 個算子步驟編成 1 個命令，與既有逐步輸出逐位元相同；僅一筆固定長度，不代表全批次效能。
- 適用情境：指定 Artlite 版本與量化模型下的小型向量回歸測試。
- 不適用情境：尚不能代表完整公開檢索集、長時間服務或其他模型的表現；每種權重只有一次載入的三輪測試，不代表長期穩定性。

## 固定環境

| 項目 | 值 |
|---|---|
| APU／GPU | AMD Ryzen AI Max 395 加速處理器（APU）；本次未使用圖形處理器（GPU） |
| architecture | Strix Halo；XDNA2 NPU |
| UMA／VRAM 設定 | BIOS UMA 未記錄；NPU 記憶體未量測 |
| OS／kernel | Ubuntu 26.04；Linux 7.0.0 |
| ROCm／HIP | 未使用 |
| Python | 3.14.4；uv 0.13.12 |
| framework | Artlite 0.1.0 |
| workload package | Artlite Qwen3 embedding readouts；未啟動 HTTP 服務 |
| model repository／revision | `Qwen/Qwen3-Embedding-0.6B-GGUF`／`370f27d7550e0def9b39c1f16d3fbaa13aa67728`；Q8_0，Apache-2.0 |
| source commit | `artlite-project/artlite`／`1b3b0befe03fa6f188c2d63f564cd9e4defcd995` |

## 安裝與執行

安裝前先保存套件清單；只安裝 Ubuntu 官方 `libdrm-dev` 及其相依套件，未更換驅動或修改系統設定。

```bash
dpkg --get-selections > dpkg-before.txt
sudo apt-get install -y --no-install-recommends libdrm-dev
uv venv --python 3.14 venv
uv sync --no-dev
```

單次前景程序載入模型，使用 512 個模型文字單位（token）的容量與讀題（prefill）；每個輸入單獨取最後 token 的向量，程序結束即釋放 NPU。測試經本機 NPU 排程器執行，未開服務、未占用埠號。內部測試程式引用固定評測資料，因此不在此公開其本機命令或程式路徑。

## 測試資料

- 公開／私有：本實驗室的 CPU FP32 標準向量組36 筆固定合成案例；本紀錄不附原始輸入文字或推論向量。
- 文件或 prompt 數：36 筆輸入，包含 8 個查詢、24 篇文件、4 筆邊界案例；輸出每筆 1,024 維。
- 規模：截斷後共 1,311 tokens，單一輸入上限 512 tokens。
- dataset revision／checksum：標準向量檔 SHA-256 `f76dfc5befc75a5ec84e1451f0d00027a0e24defeeab8b6dca65f9226e59f838`；CPU 參考模型 revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`。
- 選樣 seed 與規則：固定全量 36 筆，不抽樣；無隨機 seed。

## 效能

| 指標 | 結果 | 重跑次數與限制 |
|---|---:|---|
| 首次冷載入 | 22.083 秒 | 1 次；首次建立 Artlite 編譯快取 |
| 修正後快取載入 | 1.667 秒 | 1 次；不能當作中位數 |
| 修正後 36 筆推論 | 0.922 秒；NPU 回報 0.908 秒 | 1 次有效比對；1,311 tokens，約 1,422 tokens/秒 |
| 程序常駐記憶體（RSS）峰值 | 1,160,788 KiB（約 1.11 GiB） | 單一程序；不等於 NPU 記憶體 |
| 第 95 百分位（p95）／功耗／交換記憶體（swap）／GPU 記憶體 | 未量測 | 無資料 |

## 品質與完整性

- 36/36 向量皆為有限值；Artlite tokenizer 與 標準答案端 Transformers 4.57.3 的 token ID 對照為 36/36 完全一致。
- 全體 36 筆餘弦相似度平均 0.996023、中位數 0.998269、第 5 百分位 0.997484、最低 0.918319；35/36 筆達 0.997。
- 34 筆一般查詢、文件與重複案例平均 0.998236，最低 0.997189；長邊界輸入為 0.998480。空輸入為 0.918319，原因未確認。
- 8/8 合成查詢都把相關文件排第一（top-1），且 8/8 第一名與 CPU FP32 標準向量相同；兩筆重複輸入最大絕對差為 0。
- 未執行公開檢索集官方評分器，以上 top-1 僅是小型合成案例檢查；沒有缺輸出或非有限值。

## Jina v5 Omni Small Retrieval：36 筆比對與三輪位元一致性

- 固定測試集共 36 筆（9 個查詢、27 篇文件），輸入 SHA-256：`f59c23bf74267c01d668d515c2b5bc15ffb03305f9da83b5e1ed15a753729b04`；採用 `Query: ` 與 `Document: ` 前綴、512 token 上限，截斷後共 1,234 個 token。模型 revision 為 `4455cbe8537dd9a474ca5b8a536e423ce476b580`，GGUF revision 為 `6bcd03c40b56717ec02ca4a26e9746da505b9ccf`。
- Artlite GGUF tokenizer 與標準答案端 `TokenizersBackend` 產生的 token ID（模型 token 編號）為 36/36 完全一致；此為 CPU tokenizer 對照，不是模型推論。
- F16（16 位元浮點）GGUF 權重為 1,197,638,976 bytes，SHA-256 `cddb89cc38388d70792a2c788e2f472c7df7ac1d0c44b6145a02dcb6d0758e24`。由 F16 以 CPU 轉出的 Q8_0（8 位元量化）權重為 639,157,056 bytes，SHA-256 `e6e47e927c2cfb57b50f08f4d66aca4c7dc927985d6aad69573a97da25e3c64a`；使用 llama.cpp commit `8c9895f1b54f712dcb8b06c4b0d80415952fa8a2`，模型授權 CC BY-NC 4.0。
- F16：對 CPU FP32 標準答案，36/36 筆餘弦相似度 ≥0.997，平均 0.999520、中位數 0.999529、最低 0.999328。三輪各 36 筆，共 108 筆輸出；三組成對比較皆 36/36 位元相同，最大絕對差為 0。
- Q8_0：對 CPU FP32 標準答案，36/36 筆餘弦相似度 ≥0.997，平均 0.999405、中位數 0.999430、最低 0.999088。三輪各 36 筆，共 108 筆輸出；三組成對比較皆 36/36 位元相同，最大絕對差為 0。兩種格式對 GPU FP32 與 BF16 參考向量亦各 36/36 ≥0.997。
- 每輪均有 36 次 NPU 指令派送；F16 三輪推論耗時 0.907／0.859／0.862 秒，Q8_0 為 1.559／0.864／0.868 秒。每種格式只有一次程序，僅供本次測試記錄，不作穩定吞吐基準。

## Artlite／IRON 派送與 TensorFold NPU 層評估

- Artlite Linux 預設經 `libdrm`／`amdxdna` DRM 介面派送，不需 XRT；亦有可選 XRT 後端。`FusedOperator` 可將一串算子編入一個 ELF，一次提交；既有 Jina F16 測試一輪 36 筆、36 次派送，約 0.86 秒。IRON 逐步模式是每筆 508 次派送，一輪 36 筆 18,288 次。
- IRON full-ELF 單筆測試以固定 23 個有效詞元、256 列圖容量，將 508 個算子步驟編成一個命令。圖呼叫 0.386507 秒，與同一筆逐步基準 0.823732 秒相比少 53.1%；輸出與 IRON 逐步結果 1,024/1,024 個座標逐位元相同，對 CPU FP32 cosine 0.999659。容量由 512 降至 256、只有一筆，另需 7.464 秒載入／編譯／上傳，故這不是隔離派送效益或全批次速度結論。編譯有 1,497 條警告（含 1,357 條 DMA 描述子重用），執行無 NPU 錯誤或逾時。
- 動態列數 full-ELF 版本因目前 `pyxrt.run` 缺少參數緩衝區方法而在 NPU 派送前失敗；以固定列數與 256 列補齊後才完成。結果只限單筆，不證明動態長度、批次或長期穩定。
- TensorFold 建議兩者保留、分工：Artlite 作為 Qwen3 embedding／rerank 的模型執行候選；IRON 用於運算合約、BF16 核驗與 kernel 編譯。兩者目前都沒有已驗證的 TensorFold Zig 引擎介面；Artlite 還需 C ABI、權重轉排與 batching/window 驗收，IRON 還需動態 full-ELF 參數相容與完整批次驗收。Artlite 文件有 Qwen3 reranker 支援，本輪沒有執行 rerank；IRON 現有適配只輸出向量。
- Artlite 套件宣告是組合授權：`LGPL-2.1-or-later AND Apache-2.0 AND GPL-2.0-only WITH Linux-syscall-note`。接入前應依實際連結檔案逐一確認 SPDX 與相依授權。建議 LGPL 核心放入可替換動態共享函式庫，以薄 C ABI 供 TensorFold 使用；提供授權／著作權告知、LGPL 文字、對應原始碼與本地修改及建置／替換方式。靜態連結需可重新連結的應用程式物件檔與說明；Apache、GPL-with-syscall-note 檔案與模型權重另行盤點。這是工程建議，不替代正式授權審查。
- Artlite Linux 裝置程式碼／PDI 的 DEV heap 受驅動版本與 64 MiB／最多 512 MiB 範圍限制，並非模型權重或 UMA 總上限；程式可回收部分快取，耗盡時可能回報 `HeapFullError`。NPU 逾時工作無法取消，driver hang detection 可能中止其他硬體 context。TensorFold 實作時還需統一 Artlite 與外部 NPU 排程器的鎖。

## 已知限制與失敗

- Qwen3 首次測試程式在截斷長輸入時漏掉 EOS（句尾結束標記），導致該筆 token 序列與標準答案不同；修正後長輸入相似度由 0.296023 變為 0.998480。首次數字不採用。
- Qwen3 空輸入的 token ID 已一致，但向量相似度仍為 0.918319；原因尚未釐清。
- Qwen3 的有效品質比較只有一輪；Jina 兩種格式各在單一程序中跑三輪，但未做多次重新載入、延遲分布、功耗、swap 或 NPU 記憶體量測；仍未跑 120 查詢、1,264 文件的公開檢索集。
- F16／Q8_0 權重與 FP32 CPU 參考精度不同；向量差異不能單獨歸因於 NPU。
- 套件檢查曾指出 `llvm-aie` wheel（Python 套件）的平台標記不符；本次 F16 與 Q8_0 均成功載入並完成三輪推論。
- F16 第一次三輪推論完成後，結果整理程式在比對時因遺漏輸入 ID 參數而中止；該次未保存結果、不採用。修正整理程式後重新載入並完整完成三輪，採用修正後數據。

## Provenance

- manifest：Artlite source commit 與 Qwen GGUF revision 如上；參考資料 checksum 見「測試資料」。
- result bundle SHA-256：推論向量與詳細結果未公開，僅保留在私有測試紀錄。
- 執行日期／時區：2026-12-04，台灣時間。
- 相關上游 Issue／PR：無。
