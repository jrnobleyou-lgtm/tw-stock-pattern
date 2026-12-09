#!/bin/bash
# 美股相關步驟專用（使用者 12/3 鐵則）：所有輸出丟掉，只印成功／失敗，美股代號不會進公開的 GitHub 紀錄。
# 用法：bash scripts/quiet.sh 指令 參數…
if "$@" > /dev/null 2>&1; then echo "成功"; else echo "失敗"; exit 1; fi
