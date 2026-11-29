// 機器人大盤走勢固定檢查（11/28）：5 組假 K 線的階段判斷＋整份輸出不能出現預測／建議字眼。用法：node scripts/tests/bot_trend_check.mjs（由 test_bot_trend.py 呼叫）
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const tmp = path.join(os.tmpdir(), 'bot_trend_w.mjs');
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nexport {botIdx,botTrend,botWeek};');
const m = await import(tmp);
function mk(closes, startDate = '2026-01-05') { let d = new Date(startDate + 'T00:00:00Z'); const out = []; let prev = closes[0];
  for (const c of closes) { while ([0, 6].includes(d.getUTCDay())) d = new Date(d.getTime() + 86400000); out.push([d.toISOString().slice(0, 10), prev, Math.max(prev, c) * 1.004, Math.min(prev, c) * 0.996, c, 1000, 1]); prev = c; d = new Date(d.getTime() + 86400000); } return out; }
const lin = (a, b, n) => Array.from({ length: n }, (_, i) => a + (b - a) * i / (n - 1));
const cases = {
  up: [lin(10000, 14000, 120), '上漲中，接近前高'],
  down: [lin(14000, 9000, 120), '下跌中'],
  bounce: [[...lin(12000, 15000, 70), ...lin(15000, 10000, 15), ...lin(10000, 10900, 10)], '空頭排列中的反彈'],
  flat: [Array.from({ length: 120 }, (_, i) => 10000 + (i % 2 ? 30 : -30)), '盤整'],
};
const BAD = ['止跌', '落底', '見底', '反轉', '看漲', '看跌', '可望', '預期', '建議', '買進', '賣出', '支撐', '壓力', '將會'];
let fail = 0; const say = (...a) => console.log(...a);
for (const [k, [cl, want]] of Object.entries(cases)) {
  const bars = mk(cl), T = m.botTrend(bars, 0.05);
  if (!T || T.stage !== want) { fail++; say('FAIL', k, '階段', T && T.stage, '應為', want); }
  if (!T.near || !(T.near.n >= 5)) { fail++; say('FAIL', k, '沒有最靠近的均線'); }
  const r = m.botIdx({ asof: bars[bars.length - 1][0] }, '測試', 'TWII', bars, false, 0.05), txt = r.lines.join('\n');
  if (!txt.includes('🎯')) { fail++; say('FAIL', k, '缺最靠近均線那行'); }
  for (const w of BAD) if (txt.includes(w)) { fail++; say('FAIL', k, '出現禁用字眼', w); }
}
const short = mk(lin(100, 110, 30)); if (m.botTrend(short, 0.05) !== null) { fail++; say('FAIL short 應為 null'); }
const rs = m.botIdx({ asof: short[29][0] }, '測試', 'TWII', short, false, 0.05).lines.join('\n'); if (!rs.includes('資料不足')) { fail++; say('FAIL short 應寫資料不足'); }
const stale = mk(cases.up[0]); if (!m.botIdx({ asof: '2099-01-01' }, '測試', 'TWII', stale, false, 0.05).lines.join('\n').includes('資料不足')) { fail++; say('FAIL stale 應寫資料不足'); }
const fri = mk(lin(100, 120, 90)); const W = m.botWeek(fri); const wd = new Date(fri[89][0] + 'T00:00:00Z').getUTCDay();
if (wd === 5 ? !W : W) { fail++; say('FAIL 週五對比（只有週五才有）', wd, !!W); }
const fri2 = fri.slice(0, fri.findIndex(b => new Date(b[0] + 'T00:00:00Z').getUTCDay() === 5 && b[0] > '2026-04-01') + 1); const W2 = m.botWeek(fri2);
if (!W2 || !(W2.pc > 0) || Math.abs(W2.pct - (W2.c / W2.pc - 1) * 100) > 1e-9) { fail++; say('FAIL 週五對比數字', W2); }
// 11/29：各均線方向、黃金／死亡交叉、接近交叉（先漲後跌，季線會由上往下穿過半年線）
{ const cl = [...lin(10000, 15000, 220), ...lin(15000, 11000, 120)], all = mk(cl); let sawNear = false, sawDeath = false, firstNear = -1, deathAt = -1;
  for (let n = 250; n <= all.length; n++) { const T = m.botTrend(all.slice(0, n), 0.05); if (!T) continue;
    if (!sawNear && T.AP.some(x => x.s === '季線' && x.l === '半年線' && x.t === '死亡交叉')) { sawNear = true; firstNear = n; }
    if (!sawDeath && T.CR.some(x => x.s === '季線' && x.l === '半年線' && x.t === '死亡交叉' && x.ago === 0)) { sawDeath = true; deathAt = n; } }
  if (!sawDeath) { fail++; say('FAIL 沒偵測到季線與半年線死亡交叉'); }
  if (!sawNear || firstNear >= deathAt) { fail++; say('FAIL 接近死亡交叉要早於交叉發生', firstNear, deathAt); }
  const near = m.botIdx({ asof: all[firstNear - 1][0] }, '測試', 'TWII', all.slice(0, firstNear), false, 0.05).lines.join('\n');
  if (!/季線向下/.test(near) || !near.includes('🔀') || !near.includes('接近死亡交叉（尚未發生）')) { fail++; say('FAIL 接近交叉輸出', near); }
  const dth = m.botIdx({ asof: all[deathAt - 1][0] }, '測試', 'TWII', all.slice(0, deathAt), false, 0.05).lines.join('\n');
  if (!dth.includes('季線與半年線死亡交叉（今天）')) { fail++; say('FAIL 死亡交叉輸出', dth); }
  const up = m.botIdx({ asof: mk(cases.up[0]).slice(-1)[0][0] }, '測試', 'TWII', mk([...lin(9000, 10000, 100), ...lin(10000, 14000, 200)]), false, 0.05); void up;
  for (const w of BAD) if ((near + dth).includes(w)) { fail++; say('FAIL 交叉輸出出現禁用字眼', w); } }
say(fail ? 'FAILED ' + fail : 'OK'); process.exit(fail ? 1 : 0);
