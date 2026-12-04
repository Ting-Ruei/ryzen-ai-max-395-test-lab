# NPU 功耗怎麼讀，以及整顆晶片功耗的量法（2026-12-04）

## 結論

- 狀態：`experimental`
- 一句話結果：一般帳號可以從顯示晶片驅動的 `gpu_metrics` 讀到 NPU 功耗與各欄忙碌度；NPU 驅動
  `amdxdna` 的感測查詢在這台機器上讀不到任何值（`ENODEV`，找不到裝置）。
- 適用情境：在這個硬體與核心版本上，同一台機器比較 NPU 工作的相對功耗。
- 不適用情境：把讀數當成已校正的絕對功耗、整機插座功耗，或套到其他核心、機型而不重新確認。

## 固定環境

Ryzen AI Max+ 395／Radeon 8060S／NPU XDNA2；主機板 FEVM FAEX1、BIOS V1.11；Ubuntu 26.04.1、
核心 7.0.0-44-generic；XRT 2.21.75；Python 3.14.4（只用標準函式庫）。

## 讀得到的：`gpu_metrics` 3.0

`/sys/class/drm/card0/device/gpu_metrics` 一般帳號可讀（`card` 編號依機器而定）。這台回 264 位元組、
結構版本 3.0。欄位位置用上游 Linux v7.0 的 `kgd_pp_interface.h` 裡 `struct gpu_metrics_v3_0` 編譯算出，
算出的結構大小同為 264。

| 欄位 | 位移 | 型別 |
|---|---:|---|
| `average_ipu_activity`（NPU 各欄忙碌度，%） | 46 | u16 × 8 |
| `average_ipu_reads`／`average_ipu_writes`（MB/s） | 98／100 | u16 |
| `average_socket_power`（mW） | 112 | u32 |
| `average_ipu_power`（NPU 功耗，mW） | 116 | u16 |
| `average_ipuclk_frequency`（MHz） | 180 | u16 |

```python
import struct
blob = open("/sys/class/drm/card0/device/gpu_metrics", "rb").read()
assert len(blob) == 264 and struct.unpack_from("<HBB", blob) == (264, 3, 0)  # 版本不同就不要套這個位移
print(struct.unpack_from("<H", blob, 116)[0], "mW")
```

驗證方式：閒置 8 秒 → 重複跑 `xrt-smi validate -r gemm` 12 次（每次約 2.2 秒，結束碼都是 0）→ 再 8 秒，
每 0.2 秒讀一次。跑一輪；同時段另有別人的處理器工作。

| 項目 | 閒置（40 次取樣） | 負載（132 次，含兩次驗證之間的空檔） | 之後（40 次） |
|---|---:|---:|---:|
| NPU 功耗平均／最大（W） | 0／0 | 1.32／1.98 | 0.10／0.72 |
| NPU 欄忙碌度最大值（%） | 0 | 76 | 27 |
| NPU 時脈最大（MHz） | 0 | 1,800 | 1,799 |
| 整顆晶片功耗平均（W） | 38.7 | 45.1 | 40.2 |

- 讀這個檔不會喚醒 NPU：閒置段 40 次取樣，NPU 電源狀態全是休眠。
- 另一輪用量測包裝工具跑同一驗證 6 次，當時另一個工作讓顯示晶片 99% 忙、整顆晶片約 116 W：NPU 欄
  在指令開始前最大 0 W，執行中平均 1.28 W、最大 1.83 W。顯示晶片的負載沒有跑進這一欄。

## 讀不到的：`amdxdna` 感測查詢

用 `DRM_IOCTL_AMDXDNA_GET_INFO`、參數 `DRM_AMDXDNA_QUERY_SENSORS` 唯讀查詢，50 次全部回 `ENODEV`。
查詢會喚醒 NPU（電源狀態從休眠變成作用中）。

- 本機事實：`amdxdna` 引用 `amd_pmf` 模組的 `amd_pmf_get_npu_data`；`amd_pmf` 有載入，但系統沒有任何
  `AMDI01xx` ACPI 裝置，它沒有綁到任何裝置。
- 推論（讀上游 v7.0 原始碼，沒讀發行版核心原始碼）：`amd_pmf` 沒綁到裝置時這個函式回 `ENODEV`。
  也就是缺的是韌體對這個裝置的宣告；本實驗室沒有嘗試改韌體或核心。

## 整顆晶片功耗：短工作直接平均會偏低

`amdgpu` hwmon 的 `power1_average`（標籤 PPT）含處理器、顯示晶片與 NPU。處理器負載下它看起來是約
1 秒時間常數的平滑值。指令結束後多取幾秒、用「高於空閒的能量」換算可以補回。

8 條忙迴圈＋1 GiB 記憶體，約 10 秒，一次：

| 項目 | 值 |
|---|---:|
| 空閒平均（機器不完全空閒） | 41.8 W |
| 負載後半段穩定值 | 111.8 W |
| 執行期間直接平均 | 103.8 W |
| 加尾段能量換算的平均 | 109.7 W |
| 負載開始到峰值九成 | 2.8 秒 |

同一台另有其他處理器工作（忙碌約 6–8%）時，5 秒睡眠指令的換算平均跟空閒差到 4.2 W。

## 還沒驗到的

- 兩種功耗讀數都沒跟外接功率計比。NPU 欄只確認「會跟著 NPU 工作變動、停了就掉回去」。
- NPU 欄的平滑特性沒量過；整顆晶片的時間常數只從處理器負載曲線推得，沒查到韌體文件。
- NPU 負載只用過內建矩陣乘驗證，沒用實際模型推論；欄位沒寫進能力表任何一列。
- 重開機或換核心版本後是否相同，沒驗。量測包裝工具原始碼尚未放進本 repo。
