// 12/17 盤前框算法固定檢查（假資料）：正式盤開了以後，盤前漲跌要對前一日收盤，不是對今天正式盤收盤。用法：node scripts/tests/split_ext_check.mjs
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const tmp = path.join(os.tmpdir(), 'split_ext_w.mjs');
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nexport {splitExt};');
const { splitExt } = await import(tmp);
let fail = 0; const bad = t => { fail++; console.log('FAIL', t); };
const tp = { pre: { start: 100, end: 200 }, regular: { start: 200, end: 300 }, post: { start: 300, end: 400 } };
const mk = (ts, close, prev, rmp) => ({ chart: { result: [{ timestamp: ts, indicators: { quote: [{ open: close, high: close, low: close, close, volume: close.map(() => 1) }] }, meta: { currentTradingPeriod: tp, previousClose: prev, regularMarketPrice: rmp } }] } });
// 正式盤已開：前一日收 100，盤前 103，正式盤現價 106
let e = splitExt(mk([50, 150, 250], [100, 103, 106], 100, 106));
if (!e || e.k !== '盤前' || e.pct !== 3) bad('正式盤開後，盤前應 +3%：' + JSON.stringify(e));
// 正式盤還沒開：盤前 103 對前一日收盤（regularMarketPrice＝前收 100）
e = splitExt(mk([50, 150], [100, 103], 99, 100));
if (!e || e.pct !== 3) bad('盤前未開盤應 +3%：' + JSON.stringify(e));
// 盤後仍對今天正式盤收盤
e = splitExt(mk([150, 250, 350], [103, 106, 105], 100, 106));
if (!e || e.k !== '盤後' || e.pct !== -0.94) bad('盤後應對正式盤收盤：' + JSON.stringify(e));
// 12/24 今天盤前還沒有成交：整批是前一個交易日的資料，要用資料自己的時段，正常盤的點不可被清掉
const old = { pre: [[{ start: -900, end: -800 }]], regular: [[{ start: -800, end: -700 }]], post: [[{ start: -700, end: -600 }]] };
let j = mk([-850, -750, -720, -650], [99, 100, 102, 101], 98, 102); j.chart.result[0].meta.tradingPeriods = old;
e = splitExt(j);
if (!e || e.k !== '盤後' || e.pct !== -0.98 || e.t !== -650) bad('前一日資料應回盤後 -0.98%：' + JSON.stringify(e));
if (j.chart.result[0].timestamp.join() !== '-750,-720') bad('正常盤的點要留著：' + j.chart.result[0].timestamp);
// 今天已有盤前成交時，就算帶了時段表也照今天的算；沒有時段表也不能出錯
j = mk([50, 150], [100, 103], 99, 100); j.chart.result[0].meta.tradingPeriods = old; e = splitExt(j);
if (!e || e.k !== '盤前' || e.pct !== 3) bad('有今天盤前要用今天的：' + JSON.stringify(e));
if (splitExt(mk([-850, -750], [99, 100], 98, 100)) !== null) bad('沒有時段表應回 null');
console.log(fail ? 'FAILED' : 'OK'); process.exit(fail ? 1 : 0);
