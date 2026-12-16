#!/usr/bin/env bash
# 盤中循環（由 GitHub Actions 在台灣時間 08:50 啟動一次，之後在同一個工作裡每輪重算）：
#   抓全市場現價 → 組成今日暫時日 K → 重新分析 → 發布到 deploy 分支；輪與輪之間休息 90 秒。
# 這樣不用依賴 GitHub 的「每 10 分鐘排程」（那種排程常被延遲或直接略過）。
# 休市日（開盤後一直抓不到今日資料）會自動結束。
cd "$(dirname "$0")/.."
export TZ=Asia/Taipei
end=$(date -d "today 13:50" +%s)
open=$(date -d "today 09:02" +%s)
cycle=0
tested=""; good=""
fails=0          # 連續沒抓到今日資料的輪數（休市判斷）
afails=0         # 連續分析失敗的輪數
bad=0            # 曾經連續 3 輪分析失敗 → 結束時讓工作失敗
while [ "$(date +%s)" -lt "$end" ]; do
  now=$(date +%s)
  if [ "$now" -lt "$open" ]; then sleep $((open - now)); continue; fi
  cycle=$((cycle + 1))
  echo "=== 第 $cycle 輪 $(date +%T) ==="
  # 每輪先取最新的網頁與程式（避免長時間運行的舊版覆蓋掉之後的修改）；不更新本檔案自己
  git fetch -q origin main 2>/dev/null && git checkout -q origin/main -- site/index.html site/rotation.html site/worker.js site/wrangler.jsonc site/.assetsignore $(git ls-tree -r --name-only origin/main scripts | grep '\.py$') 2>/dev/null
  git checkout -q origin/main -- $(git ls-tree -r --name-only origin/main data/rev data/eps_cum.json data/eps_fm.json data/margin_cum.json data/margin_fm.json data/fin_meta.json data/hist_etf data/etf_class.csv data/funds.json data/sentiment.json) 2>/dev/null   # 11/16 月營收／EPS 資料跟著 main（盤中才不會用到舊的、洗掉標籤）
  # 11/26 Opus 架構檢查：程式有更新時先跑固定檢查，沒過就沿用上一版程式（避免有人推了壞規則，盤中循環照樣發布）
  cur=$(git rev-parse origin/main:scripts origin/main:site/index.html origin/main:site/worker.js 2>/dev/null | tr '\n' ' ')     # 12/10 Opus 建議：網頁與 Worker 有改也要先檢查
  if [ -n "$cur" ] && [ "$cur" != "$tested" ]; then
    if python3 -m unittest discover -s scripts/tests > /tmp/ut.log 2>&1; then tested=$cur; good=$(git rev-parse origin/main)
    else tail -8 /tmp/ut.log; echo "::warning::固定檢查失敗，這輪沿用上一版程式"; git checkout -q "${good:-HEAD}" -- scripts site/index.html site/worker.js || true; fi
  fi
  if python3 scripts/intraday.py; then
    fails=0
    if python3 scripts/build_prices.py && python3 scripts/analyze.py all; then
      afails=0
      [ -d site/m ] || python3 scripts/build_wm.py || echo '週月K舊段產生失敗（略過）'     # 10 年週K／月K 舊段：每個盤中工作只在第一輪產生一次（除權息還原係數盤中不會變）
      python3 scripts/etf.py build || echo 'ETF 清單產生失敗（略過）'
      python3 scripts/sentiment.py || true            # 市場情緒（VIX、CNN）：2 小時內抓過就只複製檔案
      python3 scripts/cftc_funds.py || true          # 專業資金期貨部位：今天抓過就只複製檔案（盤中循環要把它一起發布，否則會被蓋掉）

      if ! python3 scripts/check_output.py; then echo "::warning::產出資料檢查沒過，這輪不發布"; sleep 90; continue; fi     # 11/26：上游只抓到一部分時不上線
      rm -rf /tmp/pub && mkdir /tmp/pub && cp -r site/. /tmp/pub/
      rm -f /tmp/pub/preview.html /tmp/pub/index_v1.html
      ( cd /tmp/pub && git init -q -b deploy && git config user.name github-actions && git config user.email actions@users.noreply.github.com \
        && git add -A && git commit -q -m "intraday $(date -u +%FT%TZ)" \
        && git push -f "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" deploy ) || echo "發布失敗，下一輪再試"
    else
      # 11/19 Opus 審查：分析連續失敗以前沒人知道（網站整天停在舊資料）；連續 3 輪就標記，結束時讓工作失敗（GitHub 會寄 email）
      afails=$((afails + 1)); echo "::warning::分析失敗（連續 $afails 輪）"
      if [ "$afails" -ge 3 ]; then bad=1; fi
    fi
  else
    fails=$((fails + 1))   # 11/17 Fable：原本「第 1 輪且過 09:20」永遠不成立（第 1 輪在 09:02），休市日會空轉到 13:50；改成連續 10 輪沒資料且過 09:20 就結束
    if [ "$fails" -ge 10 ] && [ "$(date +%s)" -gt $(date -d "today 09:20" +%s) ]; then echo "開盤後連續沒有今日資料，視為休市"; exit 0; fi
  fi
  sleep 90
done
echo "盤中循環結束 $(date +%T)"
if [ "$bad" = 1 ]; then echo "::error::今天盤中分析曾連續 3 輪失敗，網站可能停在舊資料"; exit 1; fi
