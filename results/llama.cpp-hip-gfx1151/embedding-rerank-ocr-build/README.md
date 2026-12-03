# HIP 後端編譯紀錄：多模態嵌入、重排與 OCR

## 結論
- 狀態：`experimental`
- 一句話結果：HIP 後端以 `gfx1151` 為目標，三個 llama.cpp source 版本都完成指定 target 的編譯；沒有載入或執行任何模型，所以不能據此宣稱推論可用或加速。
- 適用情境：為 Jina v5 omni 嵌入、Jina reranker v3.5，以及 GLM-OCR 的後續 GPU 測試準備執行檔。
- 不適用情境：品質、速度、記憶體、穩定性或 GPU runtime 驗收。

## 固定環境
| 項目 | 值 |
|---|---|
| APU／GPU | 未做裝置探測；只指定編譯目標 |
| architecture | `gfx1151` |
| UMA／VRAM 設定 | 未讀取、未更動 |
| OS／kernel | Linux；未做核心層測試 |
| ROCm／HIP | ROCm SDK 10.2.0；HIP 7.17.26434 |
| Python | 3.14.4（編譯工具環境） |
| framework | CMake 4.2；GNU 15.2；AMD Clang 24 |
| workload package | 不適用；未執行工作負載 |
| model repository／revision | 未載入模型 |
| source commit | Jina omni `89a5c5fc801995a07abbc925a2cdf3041c6c6f1a`；Jina reranker `491219a2bfa0a5a51acfc6a233bea911515b2134`；上游 llama.cpp `f727eab9afb29fbf6a8a0f1aed30c369a1949bbc` |

## 安裝與執行
以下是經驗證的設定方式，實際目錄以環境變數代替：

```bash
source "$ROCM_VENV/bin/activate"
SDK="$ROCM_VENV/lib/python3.14/site-packages/_rocm_sdk_devel"
cmake -S "$SRC" -B "$BUILD" \
  -DCMAKE_BUILD_TYPE=Release -DGGML_HIP=ON \
  -DGGML_CUDA=OFF -DGGML_VULKAN=OFF -DAMDGPU_TARGETS=gfx1151 \
  -Dhip_DIR="$SDK/lib/cmake/hip" \
  -DAMDDeviceLibs_DIR="$SDK/lib/llvm/lib/cmake/AMDDeviceLibs" \
  -DCMAKE_PREFIX_PATH="$SDK/lib/cmake;$SDK/lib/llvm/lib/cmake" \
  -DLLAMA_BUILD_TESTS=OFF
cmake --build "$BUILD" --config Release -j4 --target <TARGETS>
```

target 結果：Jina omni 編出 `llama-embedding`、`llama-server`；Jina reranker 編出 `llama-embedding`；上游 llama.cpp 編出 `llama-server`。上游建置關閉預編網頁介面下載。未安裝系統套件、未使用管理員權限；編譯 HIP 核心不等於執行 GPU 工作負載。

## 測試資料
- 公開／私有：未使用測試資料。
- 文件或 prompt 數：0；未載入模型。
- 規模、資料版本、checksum、seed：不適用。

## 效能
未測冷啟動、延遲、吞吐、RSS、GPU 記憶體、swap 或功耗。編譯完成不是加速證據。

## 品質與完整性
三個指定 CMake target 均建置成功；沒有呼叫模型執行檔，沒有測輸出品質、錯誤率或長時間穩定性。

## 已知限制與失敗
初次 CMake 設定未找到 HIP 套件設定檔；明確指定 `hip_DIR` 後又未找到 `AMDDeviceLibs` 設定檔。增加 `AMDDeviceLibs_DIR` 與 SDK CMake 搜尋前綴後，三份建置都成功。建置中另有非致命的 `ld.lld` loop-unroll 警告；伺服器也回報 OpenSSL 不存在，因此 HTTPS 支援未編入。這次只驗證到編譯，不代表執行時能載入裝置或模型；服務若使用，僅限本機迴圈位址。

## Provenance
- manifest：不適用，沒有測試資料。
- result bundle SHA-256：不適用。
- 執行日期：2026-12-04。
- 上游來源：`jina-ai/llama.cpp`、[ggml-org/llama.cpp PR #26286](https://github.com/ggml-org/llama.cpp/pull/26286)（來源分支在 `littlewine/llama.cpp`，2026-12-04 仍未合併）、`ggml-org/llama.cpp`；commit 如上。
