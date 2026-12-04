#!/usr/bin/env bash
# 在「另一台機器」上執行：一直連著目標機收 flightrec，斷線每 5 秒重連，每天一個檔。
# 用法：flightrec_receive.sh <目標主機> [輸出資料夾]
# 要改目標機上的設定，用 FR_ENV，例：FR_ENV='FR_LOW_GIB=20 GPURUN_BIN=/opt/bin/gpurun' flightrec_receive.sh myhost logs
HOST=${1:?用法：flightrec_receive.sh <目標主機> [輸出資料夾]}
OUT=${2:-.}
SCRIPT=$(dirname "$0")/flightrec_remote.sh
mkdir -p "$OUT" || exit 1
while :; do
  f=$OUT/flightrec-$(date +%Y%m%d).log
  echo "# 連上 $(date '+%F %T')" >> "$f"
  ssh -o BatchMode=yes -o ServerAliveInterval=2 -o ServerAliveCountMax=3 -o ConnectTimeout=5 "$HOST" "${FR_ENV:-} bash -s" < "$SCRIPT" >> "$f" 2>&1
  echo "# 斷線 $(date '+%F %T')" >> "$f"
  sleep 5
done
