# 硬體與軟體矩陣

狀態只描述已完成且有證據的實測，不推論其他 AMD architecture 也能使用。

| 平台 | Backend／workload | 軟體路徑 | 狀態 | 證據 |
|---|---|---|---|---|
| Linux `gfx1151`／Radeon 8060S | MinerU 3.4.4 VLM | PyTorch 2.12.0+rocm7.14，Transformers | `single-document-only` | 1 頁與 4 頁通過；多文件預設併發因 tensor shape error 失敗；單 worker 已驗證 8 頁 |
| Linux `gfx1151`／Radeon 8060S | MinerU pipeline | PyTorch ROCm 7.14 | `validated-fast-path` | 4 頁 39.50 秒 |
| Linux `gfx1151`／Radeon 8060S | MinerU VLM + AOTriton | PyTorch ROCm experimental SDPA | `experimental` | 1 頁較基準減少 18.69%，輸出完全一致 |
| Linux `gfx1151`／Radeon 8060S | MinerU VLM | vLLM 0.21 source build、localhost HTTP | `validated-optional` | 30 份／256 頁 soak；標準準確率 benchmark 尚待執行 |
| Linux `gfx1151`／Radeon 8060S | MinerU VLM | AMD vLLM 0.23.1.dev1 wheel | `rejected` | 三種 attention 設定皆輸出 8,192 個重複 `!` |
| Linux `gfx1151`／Radeon 8060S | 環境基線（運算 smoke test，2026-12-04） | Ubuntu 26.04.1、核心 7.0.0-44、ROCm 10.2.0（pip）、PyTorch 2.15.0+rocm10.2.0、Mesa 26.0.8、BIOS V1.11 | `smoke-only` | HIP 4,096 筆向量加法、PyTorch 512×512 矩陣、Vulkan compute 1,024 筆、ROCm 容器矩陣均通過；未測效能、模型品質與長時間穩定 |
| Linux `gfx1151`／Radeon 8060S | Qwen3-Embedding-0.6B（2026-12-04） | TensorFold `eb3c129b` 原生 HIP（BF16），ROCm SDK 10.2.0 | `experimental` | 單次；繁中衛教 120 查詢三項檢索指標與 CPU FP32 差 0.005 以內；[紀錄](../results/tensorfold-eb3c129b/qwen3-embedding-0.6b/README.md) |
| Linux `gfx1151`／Radeon 8060S | Qwen3-Embedding-0.6B（2026-12-04） | PyTorch 2.15.0+rocm10.2.0、Transformers 4.57.3，GPU FP32／BF16 | `experimental` | 單次載入；自編向量與繁中衛教組達門檻，另兩組公開集缺 CPU 對照；[紀錄](../results/pytorch-2.15.0-rocm10.2.0/qwen3-embedding-0.6b/README.md) |
| Linux NPU（XDNA2）／同一台 | XRT 驗證、小型運算、Granite 4.2 3B（2026-12-04） | Ubuntu 官方 XRT 2.21.75、IRON `de1a549` | `smoke-only` | 小運算與一次推論（只生成 1 詞元，未與 CPU 比對）；[紀錄](../results/xrt-2.21.75/npu2-iron-verification/README.md) |
| Linux `gfx1151`／Radeon 8060S | 固定格式判斷（150 題私有集，2026-12-04）：Qwen3.8-Flash-Next、Inkling 2 Mini、Qwen4-35B-A3B、Qwen3.8-27B、Nemotron 3.5 Super／Bolt／Lightning、d1-2B、LFM3-1.7B | llama.cpp b12957：官方壓縮檔（Vulkan／只用 CPU）與自行編譯的 HIP 版；Qwen4-35B-A3B 用自行編譯的 b12973 CPU 版 | `experimental` | 固定回答基準 79／150，高風險漏判上限 8／53。過關（都只用 CPU）：Flash-Next 114（漏 5）、Inkling 2 Mini 112（漏 4）。沒過：Qwen4-35B-A3B（CPU）108（漏 9）、Qwen3.8-27B（HIP）104（漏 11）、Super（CPU）101（漏 10）、Bolt（CPU）95（漏 9）、Lightning（Vulkan）70、d1-2B（CPU）70、LFM3（CPU）52；GPU 逐字生成中整機重設六次（原因未確認）；[紀錄](../results/llama.cpp-b12957/lfm3-1.7b-structured-decision/README.md) |
| Linux `gfx1151`／Radeon 8060S | 向量、重排、OCR 用的 HIP 編譯（2026-12-04） | llama.cpp `89a5c5f`、`491219a`、`f727eab`，ROCm SDK 10.2.0 | `experimental` | 只完成指定 target 的編譯，沒有載入模型；[紀錄](../results/llama.cpp-hip-gfx1151/embedding-rerank-ocr-build/README.md) |
| Linux NPU（XDNA2）／同一台 | Qwen3、Jina v5 omni-small 文字向量（2026-12-04） | IRON `de1a549`、XRT 2.21.75 | `experimental` | 合成輸入對 CPU 標準答案；未測檢索資料集與功耗；[紀錄](../results/iron-de1a549/npu2-embeddings/README.md) |
| Linux NPU（XDNA2）／同一台 | Qwen3、Jina v5 omni-small 文字向量（2026-12-04） | Artlite `1b3b0be` | `experimental` | 合成輸入；Jina 同程序三輪逐位元相同；[紀錄](../results/artlite-1b3b0be/npu2-embeddings/README.md) |
| Linux `gfx1151`／Radeon 8060S | Jina v5 omni-small 向量、Jina reranker v3.5（2026-12-04） | PyTorch 2.15.0+rocm10.2.0，GPU FP32／BF16 | `experimental` | 合成輸入對 CPU FP32；[向量](../results/pytorch-2.15.0-rocm10.2.0/jina-embeddings-v5-omni-small/README.md)、[重排](../results/pytorch-2.15.0-rocm10.2.0/jina-reranker-v3.5/README.md) |
| Linux `gfx1151`／Radeon 8060S | 向量、重排、GLM-OCR 服務短測（2026-12-04） | llama.cpp HIP、Transformers | `smoke-only` | 單次載入、合成輸入；[紀錄](../results/gpu-service-smoke/jina-and-glm-ocr/README.md) |
| Linux NPU（XDNA2）／同一台 | Jina reranker v3.5（2026-12-10） | IRON `de1a549` 匯出整圖、XRT 2.21.75、修改版 TensorFold 伺服器（未公開） | `experimental` | 12 組合成輸入排序與 CPU FP32 相同；單次請求上限 2,048 詞元；未測併發、長時間與功耗；[紀錄](../results/iron-de1a549/npu2-jina-reranker-v3.5/README.md) |
| Linux `gfx1151`／Radeon 8060S | PaddleOCR 3.8.0 PP-OCRv6 OCR（2026-12-17） | Paddle 3.5.0.dev 原始碼自建 ROCm wheel（`develop` `4f8d9d8`）、ROCm 7.2.4 容器、Python 3.12 | `experimental` | 稳態 0.5s/頁（1240×1754）；新解析度第一頁 ~55s（MIOpen 编译）；常駐 1.3 GiB；自製 14 項 ground-truth 14/14，未用官方 evaluator；[紀錄](../results/paddleocr-3.8.0/rocm-gfx1151-build/README.md) |

## 主環境

```text
Ubuntu 26.04
Linux 7.0.0-29-generic
ROCm 7.14 / HIP 7.14.60850
Python 3.12.12
MinerU 3.4.4
PyTorch 2.12.0+rocm7.14.0
GPU gfx1151 / AMD Radeon 8060S Graphics
```

## 2026-12-04 環境（系統重裝後）

表格中的 `smoke-only` 環境基線與標 2026-12-04 的列屬於這個環境；其他列與「主環境」是
重裝前的舊系統，保留不改。各列用到的套件版本以各自的紀錄為準。

```text
Ubuntu 26.04.1 LTS
Linux 7.0.0-44-generic
BIOS FEVM FAEX1 V1.11（2026-11-23），CPU 微碼 0x0b70003e
GPU gfx1151 / AMD Radeon 8060S Graphics
TTM pages_limit=28835840（GTT 上限 110 GiB），VRAM 保留 1 GiB
ROCm 10.2.0（pip 版，裝在獨立 venv；主機沒有裝 ROCm 套件或 DKMS 驅動）
HIP 7.17.26434
PyTorch 2.15.0+rocm10.2.0
Python 3.14.4
Mesa 26.0.8-1ubuntu0.3（RADV）
linux-firmware 20260319.git217ca6e4.1ubuntu
```

- ROCm 與 PyTorch 來自 AMD 的穩定套件索引
  `https://stable.repo.amd.com/rocm/whl-next/`，套件指定 `device-gfx1151`。
- `smoke-only` 只代表「裝得起來、小運算結果正確」。
- Vulkan 測試要明確選 Radeon 8060S；同一台還會列出 llvmpipe（CPU 軟體裝置）。
- PyTorch 的 `reset_peak_memory_stats` 在這個組合回報 `Invalid device argument`；
  移除該呼叫後矩陣運算通過。
- 這個環境到 2026-12-07 為止發生過六次
  [未確認原因的整機重設](../incidents/2026-12-04-data-fabric-sync-flood.md)，
  不能解讀為長時間穩定。GPU 上逐字產生文字的工作（含讀圖認字）目前暫停。

## 2026-12-17 環境（容器 ROCm，PaddleOCR）

PaddleOCR 列屬於這個環境；核心比 2026-12-04 環境更新，ROCm userspace 全部在容器內：

```text
Ubuntu 26.04.1
Linux 7.0.0-48-generic
ROCm 7.2.4（容器 rocm/dev-ubuntu-24.04:7.2.4-complete；主機未裝 ROCm 套件）
HIP 7.2.53211
Python 3.12.3（容器內）
PaddlePaddle 3.5.0.dev20261216+4f8d9d864ae（原始碼自建，develop 分支）
PaddleOCR 3.8.0（PP-OCRv6_medium det＋rec）
```

## vLLM worker

```text
Python 3.13.13
vLLM 0.21.0
source commit ad7125a431e176d4161099480a66f0169609a690
PyTorch 2.11.0+rocm7.14.0
Transformers 4.57.6
bind 127.0.0.1:18080
```

MinerU 主環境與 vLLM worker 使用不同 venv，透過 OpenAI-compatible localhost
HTTP 連接。這不是 Python 版本混裝，也不修改系統 `/opt/rocm`。

## Transformers 批次限制

MinerU 3.4.4 temporary API 的預設 request concurrency 為 3。同時送出 5 份
Transformers VLM 任務時，4 份出現 Qwen2-VL position tensor shape error。
設定 `MINERU_API_MAX_CONCURRENT_REQUESTS=1` 後前兩份／8 頁完整通過。其後的
執行被獨立追蹤的系統重新開機事件中斷；該事件不納入 MinerU／ROCm 相容性
判定，也不作為本段批次限制的證據。

因此目前不使用 ROCm Transformers 執行多文件批次；它只保留為小型單文件
診斷路徑。詳細時間線見
[Transformers concurrency 結果](../results/mineru-3.4.4/transformers-concurrency/README.md)。
獨立系統事件見
[2026-08-08 主機重新開機事件](../incidents/2026-08-08-unexplained-host-restart.md)。
