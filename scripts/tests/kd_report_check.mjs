// 12/10 大盤週／月 KD＋Telegram 版面固定檢查（全用假資料，不連網、不碰美股真實內容）。用法：node scripts/tests/kd_report_check.mjs（由 test_kd_report.py 呼叫）
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const tmp = path.join(os.tmpdir(), 'kd_report_w.mjs');
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nconst setKd = a => { holdKdTxt = a; }, setUsKd = a => { usKdTxt = a; }, setBar = v => { holdBarUp = v; };\nexport { holdKdBuild, setBar, tgSend, kdAgg, kdCalc, kdWord, kdLine, maLine, botTrend, holdReport, usReport, tgHtml, setKd, setUsKd };');
const m = await import(tmp);
let fail = 0; const say = (...a) => console.log(...a), bad = (t) => { fail++; say('FAIL', t); };
// 1) 假的日 K：隨機漫步（固定亂數）
let seed = 7; const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const bars = []; let px = 1000, day = new Date('2024-01-01T00:00:00Z');
while (bars.length < 600) { day = new Date(day.getTime() + 86400e3); const w = day.getUTCDay(); if (w === 0 || w === 6) continue; const o = px, c = o * (1 + (rnd() - 0.48) * 0.03), h = Math.max(o, c) * (1 + rnd() * 0.01), l = Math.min(o, c) * (1 - rnd() * 0.01); bars.push({ d: day.toISOString().slice(0, 10), h, l, c }); px = c; }
// 2) KD 要和網站 K 線視窗的 calcKD 完全一樣
const html = fs.readFileSync(path.join(root, 'site/index.html'), 'utf8'), a = html.indexOf('function calcKD'), b = html.indexOf('\n}\n', a) + 3;
const calcKD = new Function(html.slice(a, b) + '\nreturn calcKD;')();
const W = m.kdAgg(bars, 'W'), M = m.kdAgg(bars, 'M'), ref = calcKD(W), mine = m.kdCalc(W);
if (!W.length || W.length > bars.length / 4) bad('週 K 數量不對 ' + W.length);
if (M.length < 25 || M.length > 30) bad('月 K 數量不對 ' + M.length);
if (W.some((x, i) => x.h < x.l || x.c > x.h + 1e-9 || x.c < x.l - 1e-9)) bad('週 K 的高低收不合理');
ref.K.forEach((v, i) => { if (Math.abs(v - mine.K[i]) > 1e-9 || Math.abs(ref.D[i] - mine.D[i]) > 1e-9) { if (!fail) bad('KD 和網站 calcKD 不一致 @' + i); } });
// 3) 白話：高檔鈍化、低檔、K<D
const up = [], dn = []; for (let i = 0; i < 30; i++) { up.push({ d: '2025-01-01', h: 100 + i * 5 + 1, l: 100 + i * 5 - 1, c: 100 + i * 5 }); dn.push({ d: '2025-01-01', h: 500 - i * 5 + 1, l: 500 - i * 5 - 1, c: 500 - i * 5 }); }
if (!m.kdWord(up).includes('高檔鈍化')) bad('連漲應為高檔鈍化：' + m.kdWord(up));
if (!m.kdWord(dn).includes('低檔鈍化')) bad('連跌應為低檔鈍化：' + m.kdWord(dn));
if (m.kdWord(up.slice(0, 5)) !== '') bad('資料不到 12 根不應顯示');
// 3b) 12/30 月線一行：方向（和小助手大盤走勢 botTrend 同一套）、收在線上／線下、隔日偏上／偏下
{ const mk = cs => cs.map(c => ({ d: '2025-01-01', h: c, l: c, c })), flat = Array(30).fill(100);
  const eq = (cs, want) => { const g = m.maLine(mk(cs)); if (g !== want) bad(`月線應為「${want}」，實際「${g}」`); };
  eq(up.map(x => x.c), '今日月線上揚｜收盤在月線上方 ' + ((245 / 197.5 - 1) * 100).toFixed(1) + '%\n　　隔日扣抵 150.00，預計偏上揚');
  eq(dn.map(x => x.c), '今日月線下彎｜收盤在月線下方 ' + ((1 - 355 / 402.5) * 100).toFixed(1) + '%\n　　隔日扣抵 450.00，預計偏下彎');
  eq(flat, '今日月線走平｜收盤在月線上方 0.0%\n　　隔日扣抵 100.00，預計接近走平');
  eq(flat.map(x => x * 412.5201), '今日月線走平｜收盤在月線上方 0.0%\n　　隔日扣抵 41,252，預計接近走平');
  eq([...flat.slice(0, 10), ...Array(5).fill(120), ...Array(15).fill(110)], '今日月線上揚｜收盤在月線下方 2.2%\n　　隔日扣抵 120.00，預計偏下彎');      // 月線還在上揚、但隔日拿掉的是高價
  eq(Array(24).fill(100), ''); 
  const DIR = { 向上: '上揚', 向下: '下彎', 走平: '走平' };
  for (let n = 70; n <= bars.length; n += 7) { const b = bars.slice(0, n), T = m.botTrend(b.map(x => [x.d, x.c, x.h, x.l, x.c, 1]), 0.05), g = m.maLine(b); if (T && T.SL && !g.startsWith('今日月線' + DIR[T.SL[20]])) bad('月線方向和小助手大盤走勢不一致 @' + n); if (T && !T.SL) { bad('botTrend 沒有 SL'); break; } }
  const kl = m.kdLine('加權', bars).split('\n'); if (kl.length !== 5 || !kl[3].startsWith('　　今日月線') || !kl[4].startsWith('　　隔日扣抵')) bad('月線應接在週、月 KD 下一行：' + kl.join('/')); }
// 3c) 12/31 收盤日報（13:40）時指數日 K 還沒有當天：要補上今天的收盤再算；拿不到今天收盤就標明資料日期，標題也不能寫成今天已收線
{ const row = b => [b.d, b.c, b.h, b.l, b.c, 1, 1], B = bars.filter(b => b.d <= '2025-12-31'), T = B[B.length - 1], old = B.slice(0, -1), Y = old[old.length - 1], at = hm => Date.parse(T.d + 'T' + hm + ':00+08:00') / 1000;
  const q = (hm, x = {}) => ({ date: T.d, o: T.c, h: T.h, l: T.l, c: T.c, t: at(hm), ...x }), ix = a => ({ TWII: { bars: a.map(row) }, OTC: { bars: a.map(row) } }), want = m.kdLine('加權', B), md = s => +s.slice(5, 7) + '/' + +s.slice(8, 10);
  if (T.d !== '2025-12-31') bad('假資料最後一天應為 12/31');
  const g = m.holdKdBuild(ix(old), { TWII: q('13:31'), OTC: q('13:31') });
  if (g[1] !== want) bad('補今天收盤後應和完整日 K 算的一樣：' + g[1]);
  if (!g[0].includes('月 K 已收線')) bad('有今天收盤，月底最後一天標題應寫月 K 已收線：' + g[0]);
  const full = m.holdKdBuild(ix(B), { TWII: q('13:31'), OTC: null }); if (full[1] !== want || full[2] !== m.kdLine('櫃買', B)) bad('日 K 已有今天，不能重複加、也不該標日期');
  for (const [nm, qq] of [['報價抓不到', null], ['還沒收盤', q('11:00')], ['價格不合理', q('13:31', { h: 0 })]]) { const r = m.holdKdBuild(ix(old), { TWII: qq, OTC: qq }, T.d);
    if (!r[1].startsWith(`　• 加權（資料到 ${md(Y.d)}）`) || !r[1].includes(`${md(Y.d)} 月線`) || r[1].includes('今日月線')) bad(nm + '：應標明資料日期：' + r[1]); if (r[0].includes('月 K 已收線')) bad(nm + '：標題不能寫月 K 已收線'); }
  const one = m.holdKdBuild(ix(old), { TWII: q('13:31'), OTC: null }, T.d); if (one[1] !== want || !one[2].includes('櫃買（資料到 ') || one[0].includes('月 K 已收線')) bad('只有一個指數拿到時，另一個要標日期，標題照較舊的寫');
  const hol = m.holdKdBuild(ix(old), { TWII: q('13:31', { date: Y.d }), OTC: q('13:31', { date: Y.d }) }, T.d); if (hol[1] !== m.kdLine('加權', old)) bad('休市日報價和日 K 同一天，不用標日期');
  if (m.holdKdBuild({}, {}, T.d).length) bad('沒有指數資料就不顯示這段'); }
// 4) 報表：Telegram 版每檔一個引用框、股名粗體、檔與檔之間有分隔線、KD 在最前面；網頁版不能有 Telegram 標記
const d = { hold: [{ code: '1111', name: '甲公司', sh: 1000, cost: 100000, stopA: 0, stopB: 0, tpA: 0, tpB: 0, addA: 0 }, { code: '2222', name: '乙公司', sh: 2000, cost: 200000 }, { code: '3333', name: '丙公司', sh: 3000, cost: 300000 }], mkt: { state: '', act: '' } };
const qs = { 1111: { c: 105, z: 105, y: 100 }, 2222: { c: 95, z: 95, y: 100 }, 3333: { c: 101, z: 101, y: 100 } };
m.setKd(['📊 大盤 KD（測試）', '　• 加權　週 K1／D2｜月 K3／D4']);
const barOf = (txt, name) => (txt.split('\n').find(l => l.includes(name)) || '').replace(/^<blockquote>/, '').split(' ')[0];
for (const up of ['🟥', '🟧']) {
  m.setBar(up);
  const tg = m.tgHtml(m.holdReport(d, qs, 'close', false, null)).text, web = m.holdReport(d, qs, 'close', true, null);
  if (barOf(tg, '甲公司') !== up || barOf(tg, '丙公司') !== up) bad('close 漲的色塊不對 ' + up);
  if (barOf(tg, '乙公司') !== '🟩') bad('close 跌的應為綠色塊');
  const ns = (tg.match(/━━━━━━━━━━/g) || []).length; if (ns !== 2) bad('close 分隔線應該 2 條，實際 ' + ns);
  for (const n of ['甲公司', '乙公司', '丙公司']) { if (!tg.includes('<b>' + n + '</b>')) bad('close 股名未粗體 ' + n); }
  const blk = tg.split('\n').filter(l => /^(<blockquote>)?(🟧|🟥|🟩|⬜) /.test(l)); if ((tg.match(/<blockquote>/g) || []).length !== 3 || (tg.match(/<\/blockquote>/g) || []).length !== 3) bad('close 引用框數量不對'); if (blk.length !== 3) bad('close 色塊只該在每檔第一行，實際 ' + blk.length);
  if (tg.indexOf('大盤 KD') < 0 || tg.indexOf('大盤 KD') > tg.indexOf('<b>甲公司</b>') && tg.indexOf('大盤 KD') > tg.indexOf('<b>丙公司</b>')) bad('close KD 沒放在最前面');
  if (/⟦[bq\/]/.test(tg)) bad('close Telegram 殘留標記');
  if (/━━━|🟧|🟥|🟩|<blockquote>/.test(web)) bad('網頁版不該有 Telegram 版面');
  if (!web.includes('大盤 KD')) bad('網頁版也要有 KD 總結');
  if (process.env.SHOW && up === '🟥') say(tg);
}
m.setBar('🟥');
// 4b) 持股盤後籌碼（ins）同樣要有引用框、粗體股名、KD 在最前面
m.setKd(['📊 大盤 KD（測試）', '　• 加權　週 K1／D2｜月 K3／D4']);
{ const ins = { inst: { 1111: [100, 0, 0], 2222: [-50, 0, 0], 3333: [0, 0, 0] }, chips: { 1111: { vr: 1.2, w5: 1, rel: 0, rn: '大盤' } }, ai: { by: {}, all: '總評測試' } };
  const tg = m.tgHtml(m.holdReport(d, qs, 'ins', false, ins)).text, web = m.holdReport(d, qs, 'ins', true, ins);
  if (barOf(tg, '甲公司') !== '🟥' || barOf(tg, '乙公司') !== '🟩') bad('ins 色塊不對');
  if ((tg.match(/━━━━━━━━━━/g) || []).length !== 2) bad('ins 分隔線數量不對');
  if (!tg.includes('<b>甲公司</b>')) bad('ins 股名未粗體');
  if (tg.indexOf('大盤 KD') > tg.indexOf('總評')) bad('ins KD 應在 AI 總評之前');
  if (/━━━|🟧|🟥|🟩|<blockquote>/.test(web)) bad('ins 網頁版不該有 Telegram 版面'); }
// 4c) 美股日報：Telegram 版同樣版面；週月 KD 區塊在最前面
{ m.setUsKd(['📊 KD（測試）', '　• 費半　週 K1／D2｜月 K3／D4']);
  const us = [{ code: 'AAA', name: 'Alpha', sh: 10, cost: 1000 }, { code: 'BBB', name: 'Beta', sh: 10, cost: 1000 }], uq = { AAA: { c: 110, prev: 100, t: 1 }, BBB: { c: 90, prev: 100, t: 1 } };
  const tg = m.tgHtml(m.usReport(us, uq, [], '2026-12-10', null, false, {})).text;
  if (barOf(tg, 'Alpha') !== '🟥' || barOf(tg, 'Beta') !== '🟩' || (tg.match(/━━━━━━━━━━/g) || []).length !== 1) bad('美股日報版面不對');
  if (tg.indexOf('費半') < 0 || tg.indexOf('費半') > tg.indexOf('Alpha')) bad('美股 KD 應在最前面');
  // 12/23 台幣損益：總覽與每檔都要有「較前一交易日」；沒匯率就不出現台幣
  { const one = [us.find(h => h.cost && uq[h.code] && uq[h.code].prev)], r = m.usReport(one, uq, [], '2026-12-10', 30, false, {}), L = r.split('\n'), g = x => Number(x.replace(/[^\d.-]/g, ''));
    const u = L.find(l => l.includes('• 損益')).match(/較前一交易日 ([+-][\d,.]+) USD/), n = L.find(l => l.includes('• 台幣 ')).match(/較前一交易日 ([+-]NT\$ [\d,]+)/), s = L.find(l => l.includes('折合台幣')).match(/較前一交易日 ([+-]NT\$ [\d,]+)/);
    if (!u || !n || !s || n[1] !== s[1] || Math.abs(g(u[1]) * 30 - g(n[1])) > 1) bad('台幣較前一交易日不對'); if (process.env.SHOW) say(r);
    if (/NT\$/.test(m.usReport(one, uq, [], '2026-12-10', null, false, {}))) bad('沒匯率不該有台幣'); }
  m.setUsKd([]); if (m.usReport(us, uq, [], '2026-12-10', null, false, {}).includes('KD')) bad('美股沒資料時不該有 KD 區塊'); }
// 4d) 訊息很長要分段時：每段不超過 Telegram 字數上限、股票沒有遺漏、每個股票行仍帶色塊
{ const sent = []; globalThis.fetch = async (url, o) => { sent.push(JSON.parse(o.body).text); return { ok: true, status: 200 }; };
  const env = { US: { get: async () => '1', put: async () => {} }, TG_TOKEN: 'x' };
  const bigD = { hold: [], mkt: { state: '', act: '' } }, bigQ = {};
  for (let i = 0; i < 40; i++) { const c = String(1000 + i); bigD.hold.push({ code: c, name: '公司' + i, sh: 1000, cost: 100000 }); bigQ[c] = { c: 100 + i, z: 100 + i, y: 100 }; }
  const txt = m.holdReport(bigD, bigQ, 'close', false, null); await m.tgSend(env, txt);
  if (sent.length < 2) bad('測試資料不夠長，沒有分段 ' + sent.length);
  for (const [i, x] of sent.entries()) { const pl = x.replace(/<[^>]*>/g, '').length; if (pl > 4000) bad('分段太長 ' + pl); const o = (x.match(/<blockquote>/g) || []).length, cq = (x.match(/<\/blockquote>/g) || []).length; if (o !== cq) bad('第 ' + (i + 1) + ' 段引用框沒配對 ' + o + '/' + cq); if (/<blockquote><\/blockquote>/.test(x)) bad('第 ' + (i + 1) + ' 段有空引用框'); }
  const names = sent.join('\n').match(/<b>公司\d+<\/b>/g) || []; if (names.length !== 40) bad('分段後少了股票 ' + names.length); }
// 4e) 12/11：KD 標題依日期（週五收盤後週K已收線；月底才寫月K收線）＋盤後籌碼 Telegram 版斷行、小結論在框外
{ const ins = { inst: { 1111: [100, 5, 7] }, chips: { 1111: { vr: 1.2, w5: 1, rel: 3, rn: '加權指數', ri: -2, sf: 3, st: 0, ir: 2, big: [60, 0.1], hd: -5, hn: 1000, td: '2026-12-04' } }, ai: { by: { 1111: '看法' }, all: '總評' } };
  const tg = m.tgHtml(m.holdReport(d, qs, 'ins', false, ins)).text, lines = tg.split('\n');
  const i1 = lines.findIndex(l => l.includes('自營')); if (i1 < 0 || !/^　• 自營/.test(lines[i1].replace(/^<blockquote>/, '')) || !lines[i1].includes('（張）')) bad('自營要獨立一行且帶（張）');
  const q = tg.slice(tg.indexOf('<blockquote>'), tg.indexOf('</blockquote>')); if (q.includes('小結論')) bad('小結論應在引用框外'); if (!tg.includes('小結論')) bad('少了小結論');
  if ((q.match(/🟥|🟩|⬜/g) || []).length !== 1) bad('框內色塊應只有第一行');
}
{ const ins = { inst: { 1111: [100, 5, 7] }, chips: { 1111: { vr: 1.2, w5: -20, rel: -12, rn: '加權指數', ri: -8, td: '2026-12-04' } }, ai: { by: {}, all: '' } };   // 比大盤差距大（粗體）也要獨立一行
  const tg = m.holdReport(d, qs, 'ins', false, ins); if (/5日[^\n]*｜⟦b\|比/.test(tg)) bad('比大盤那段（粗體）沒有獨立一行'); }
// 5) 沒有 KD 資料時不能留空標題
m.setKd([]); if (m.holdReport(d, qs, 'close', false, null).includes('大盤 KD')) bad('沒資料時不該有 KD 區塊');
say(fail ? 'FAILED' : 'OK'); process.exit(fail ? 1 : 0);
