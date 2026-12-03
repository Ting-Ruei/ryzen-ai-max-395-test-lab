#!/usr/bin/env bash
# flightrec：每秒印一行機器狀態到標準輸出，核心訊息即時插入（前綴 K）。
# 用途：整台硬重開時，本機日誌最後一段常常沒寫進硬碟；把輸出經 SSH 串到「另一台機器」存檔就留得住。
# 用法（在另一台機器上執行）：
#   ssh <目標主機> 'bash -s' < flightrec_remote.sh >> flightrec-$(date +%Y%m%d).log
# 說明、欄位、設定與限制見同目錄 README.md。
FR_DISK=${FR_DISK:-nvme0n1}
FR_NIC=${FR_NIC:-$(awk '$2=="00000000"{print $1; exit}' /proc/net/route)}
GPURUN_LOG=${GPURUN_LOG:-${GPURUN_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/gpurun}/gpu-runs.tsv}
hw(){ for h in /sys/class/hwmon/hwmon*; do [ "$(cat "$h/name")" = "$1" ] && echo "$h" && return; done; }
K10=$(hw k10temp); GPU=$(hw amdgpu); NV=$(hw nvme)
[ -n "$GPU" ] || { echo "找不到 amdgpu 的感測器" >&2; exit 1; }
DEV=$(readlink -f "$GPU/device")
# val <檔案> <除數>：讀不到就印 -，不要用 0 冒充讀數
val(){ local v; v=$(cat "$1" 2>/dev/null) && [ -n "$v" ] && echo $((v / $2)) || echo -; }
# 連線斷了或被停掉時，一併收掉背景的日誌程序
trap 'pkill -P $$ 2>/dev/null' EXIT
trap 'exit 0' HUP INT PIPE TERM
echo "# 開機代號 $(cat /proc/sys/kernel/random/boot_id) 核心 $(uname -r) 開機於 $(uptime -s)"
echo "# 欄位：時間 Tctl GPU溫 PPT瓦 vddgfx_mV vddnb_mV GPU忙% GTT用GiB CPU% 可用記憶體GiB NVMe溫 讀MB/s 寫MB/s 收Mbit 送Mbit 負載1分"
journalctl -kf -n 0 -o short-precise 2>/dev/null | sed -u 's/^/K /' &
read_cpu(){ awk '/^cpu /{print $2+$3+$4+$5+$6+$7+$8+$9, $5+$6}' /proc/stat; }
read_disk(){ awk -v d="$FR_DISK" '$3==d{print $6, $10; f=1} END{if(!f) print 0, 0}' /proc/diskstats; }
read_net(){ sed 's/^ *//' /proc/net/dev | awk -F'[: ]+' -v n="$FR_NIC" '$1==n{print $2, $10; f=1} END{if(!f) print 0, 0}'; }
set -- $(read_cpu); ct=$1; ci=$2; set -- $(read_disk); dr=$1; dw=$2; set -- $(read_net); nr=$1; nt=$2; i=0
while :; do
  sleep 1
  set -- $(read_cpu); cpu=$(( ( ($1-ct) - ($2-ci) ) * 100 / ( ($1-ct) > 0 ? ($1-ct) : 1 ) )); ct=$1; ci=$2
  set -- $(read_disk); rd=$(( ($1-dr)*512/1000000 )); wr=$(( ($2-dw)*512/1000000 )); dr=$1; dw=$2
  set -- $(read_net); rx=$(( ($1-nr)*8/1000000 )); tx=$(( ($2-nt)*8/1000000 )); nr=$1; nt=$2
  watt=$GPU/power1_input; [ -r "$watt" ] || watt=$GPU/power1_average
  echo "$(date +%T) $(val "$K10/temp1_input" 1000) $(val "$GPU/temp1_input" 1000) $(val "$watt" 1000000) $(val "$GPU/in0_input" 1) $(val "$GPU/in1_input" 1) $(val "$DEV/gpu_busy_percent" 1) $(awk '{printf "%.1f", $1/1073741824}' "$DEV/mem_info_gtt_used") $cpu $(awk '/MemAvailable/{printf "%.1f", $2/1048576}' /proc/meminfo) $(val "$NV/temp1_input" 1000) $rd $wr $rx $tx $(cut -d' ' -f1 /proc/loadavg)"
  i=$((i+1)); if [ $((i%10)) = 0 ]; then echo "P $(date +%T) $(ps -eo pcpu,rss,comm --sort=-pcpu --no-headers | head -4 | awk '{printf "%s(%s%%,%dM) ", $3, $1, $2/1024}') | GPU鎖：$(tail -1 "$GPURUN_LOG" 2>/dev/null | cut -f1,3,4,5 | tr '\t' ' ')"; fi
done
