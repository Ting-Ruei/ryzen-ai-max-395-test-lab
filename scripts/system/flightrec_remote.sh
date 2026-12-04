#!/usr/bin/env bash
# flightrec：每秒印一行機器狀態到標準輸出，核心訊息即時插入（前綴 K），記憶體偏低時加印 M 行。
# 用途：整台硬重開時，本機日誌最後一段常常沒寫進硬碟；把輸出經 SSH 串到「另一台機器」存檔就留得住。
# 用法（在另一台機器上執行）：
#   ssh <目標主機> 'bash -s' < flightrec_remote.sh >> flightrec-$(date +%Y%m%d).log
#   或用同目錄的 flightrec_receive.sh（斷線自動重連）。
# 說明、欄位、設定與限制見同目錄 README.md。
FR_DISK=${FR_DISK:-nvme0n1}
FR_NIC=${FR_NIC:-$(awk '$2=="00000000"{print $1; exit}' /proc/net/route)}
GPURUN_LOG=${GPURUN_LOG:-${GPURUN_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/gpurun}/gpu-runs.tsv}
GPURUN_BIN=${GPURUN_BIN:-gpurun}
LOW_KB=$(( ${FR_LOW_GIB:-12} * 1048576 ))
hw(){ for h in /sys/class/hwmon/hwmon*; do [ "$(cat "$h/name")" = "$1" ] && echo "$h" && return; done; }
K10=$(hw k10temp); GPU=$(hw amdgpu); NV=$(hw nvme)
[ -n "$GPU" ] || { echo "找不到 amdgpu 的感測器" >&2; exit 1; }
DEV=$(readlink -f "$GPU/device")
BOOT=$(cat /proc/sys/kernel/random/boot_id)
# val <檔案> <除數>：讀不到就印 -，不要用 0 冒充讀數
val(){ local v; v=$(cat "$1" 2>/dev/null) && [ -n "$v" ] && echo $((v / $2)) || echo -; }
# 這次開機有開始、沒有結束的 gpurun／npurun 工作（程序已不在的另外標明）。
# 硬重開後紀錄檔可能混進 NUL 位元組，先濾掉。
running_jobs(){
  tr -d '\000' < "$GPURUN_LOG" 2>/dev/null | awk -F'\t' -v boot="$BOOT" '
    $2==boot && NF>=6 { if ($3=="開始") s[$6]=$0; else delete s[$6] }
    END { for (p in s) { split(s[p], f, "\t"); c=f[8]
            dev = (substr(c,1,1)=="[") ? substr(c, 2, index(c,"]")-2) : "未標裝置"
            printf "%s\t[%s] %s %s（%s 開始）\n", p, dev, f[4], f[5], substr(f[1],12) } }' |
  while IFS=$'\t' read -r pid desc; do
    [ -d "/proc/$pid" ] || desc="$desc（程序已不在）"
    printf '%s；' "$desc"
  done
}
# 連線斷了或被停掉時，一併收掉背景的日誌程序
trap 'pkill -P $$ 2>/dev/null' EXIT
trap 'exit 0' HUP INT PIPE TERM
echo "# 開機代號 $BOOT 核心 $(uname -r) 開機於 $(uptime -s)"
echo "# 欄位：時間 Tctl GPU溫 PPT瓦 vddgfx_mV vddnb_mV GPU忙% GTT用GiB CPU% 可用記憶體GiB NVMe溫 讀MB/s 寫MB/s 收Mbit 送Mbit 負載1分"
journalctl -kf -n 0 -o short-precise 2>/dev/null | sed -u 's/^/K /' &
read_cpu(){ awk '/^cpu /{print $2+$3+$4+$5+$6+$7+$8+$9, $5+$6}' /proc/stat; }
read_disk(){ awk -v d="$FR_DISK" '$3==d{print $6, $10; f=1} END{if(!f) print 0, 0}' /proc/diskstats; }
read_net(){ sed 's/^ *//' /proc/net/dev | awk -F'[: ]+' -v n="$FR_NIC" '$1==n{print $2, $10; f=1} END{if(!f) print 0, 0}'; }
set -- $(read_cpu); ct=$1; ci=$2; set -- $(read_disk); dr=$1; dw=$2; set -- $(read_net); nr=$1; nt=$2; i=0; low_at=0
while :; do
  sleep 1
  set -- $(read_cpu); cpu=$(( ( ($1-ct) - ($2-ci) ) * 100 / ( ($1-ct) > 0 ? ($1-ct) : 1 ) )); ct=$1; ci=$2
  set -- $(read_disk); rd=$(( ($1-dr)*512/1000000 )); wr=$(( ($2-dw)*512/1000000 )); dr=$1; dw=$2
  set -- $(read_net); rx=$(( ($1-nr)*8/1000000 )); tx=$(( ($2-nt)*8/1000000 )); nr=$1; nt=$2
  watt=$GPU/power1_input; [ -r "$watt" ] || watt=$GPU/power1_average
  avail_kb=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo); avail=$(awk -v k="$avail_kb" 'BEGIN{printf "%.1f", k/1048576}')
  echo "$(date +%T) $(val "$K10/temp1_input" 1000) $(val "$GPU/temp1_input" 1000) $(val "$watt" 1000000) $(val "$GPU/in0_input" 1) $(val "$GPU/in1_input" 1) $(val "$DEV/gpu_busy_percent" 1) $(awk '{printf "%.1f", $1/1073741824}' "$DEV/mem_info_gtt_used") $cpu $avail $(val "$NV/temp1_input" 1000) $rd $wr $rx $tx $(cut -d' ' -f1 /proc/loadavg)"
  i=$((i+1))
  if [ "$avail_kb" -lt "$LOW_KB" ]; then
    if [ $low_at = 0 ] || [ $((i-low_at)) -ge 10 ]; then
      jobs_now=$(running_jobs); echo "M 低記憶體 $(date +%T) 可用 ${avail} GiB；在跑：${jobs_now:-沒有登記中的 GPU／NPU 工作}"; low_at=$i
    fi
  else low_at=0; fi
  if [ $((i%10)) = 0 ]; then
    booked=$("$GPURUN_BIN" --mem 2>/dev/null | sed -n '1s/^已登記 \([0-9]*\) GiB.*/\1/p')
    echo "P $(date +%T) $(ps -eo pcpu,rss,comm --sort=-pcpu --no-headers | head -4 | awk '{printf "%s(%s%%,%dM) ", $3, $1, $2/1024}') | 記憶體前三：$(ps -eo rss,comm --sort=-rss --no-headers | head -3 | awk '{r=$1; $1=""; printf "%s(%dM) ", substr($0,2), r/1024}')| swap用 $(awk '/^SwapTotal:/{t=$2} /^SwapFree:/{f=$2} END{printf "%.1f", (t-f)/1048576}' /proc/meminfo) GiB | 登記 ${booked:--} GiB | 最後一筆：$(tail -1 "$GPURUN_LOG" 2>/dev/null | cut -f1,3,4,5 | tr '\t' ' ')"
  fi
done
