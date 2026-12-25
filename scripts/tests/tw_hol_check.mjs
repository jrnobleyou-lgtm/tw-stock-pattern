// 12/25 台股休市日（含颱風假）：早盤提醒、電金強弱提醒不發，當天 08:00 只發一則；資料落後警示扣掉休市日。全用假資料，不連網。用法：node scripts/tests/tw_hol_check.mjs
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..'), tmp = path.join(os.tmpdir(), `tw_hol_w_${process.pid}.mjs`);
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nexport {typhParse, twClosed, twHolNotify, txWatch, rotMorning, newsZeroNotify, usNewsFailAlert, dataLagNotify, botCache, fireTest, wdLag, usHoliday, __reset};function __reset(){twHolMem={at:0,m:null};typhMem={at:0,day:"",r:null};holdMem.clear()}');
const m = await import(tmp); fs.unlinkSync(tmp);
let fail = 0; const bad = t => { fail++; console.log('FAIL', t); }, eq = (a, b, t) => { if (JSON.stringify(a) !== JSON.stringify(b)) bad(`${t}：${JSON.stringify(a)} 應為 ${JSON.stringify(b)}`); };
// 停班公告頁
const pg = (rows, head = '更新時間：2026/08/12 上午 05:01') => `<html><style>.a{}</style><h2>天然災害停止上班及上課情形</h2><p>${head}</p><TABLE><TR><TH>縣市名稱</TH><TH>是否停止上班上課情形</TH></TR>${rows.map(([c, t]) => `<TR><TD headers='city_Name'><FONT>${c}</FONT></TD><TD><FONT color=#FF0000>${t}</FONT></TD></TR>`).join('')}</TABLE></html>`;
const D = '2026-08-12', none = "<TABLE><TR><TH>是否停止上班上課情形</TH></TR><TR><TD><h2>無停班停課訊息。</h2></TD></TR></TABLE>";
eq(m.typhParse(none, D), false, '沒有公告');
eq(m.typhParse(pg([['基隆市', '今天停止上班、停止上課。'], ['臺北市', '今天停止上班、停止上課。']]), D), true, '臺北全日停班');
eq(m.typhParse(pg([['臺北市', '今天上午停止上班、停止上課。']]), D), true, '上午停班也休市');
eq(m.typhParse(pg([['臺北市', '今天下午停止上班、停止上課。']]), D), false, '只有下午停班照常開盤');
eq(m.typhParse(pg([['臺北市', '今天照常上班、照常上課。 明天停止上班、停止上課。']]), D), false, '明天才停');
eq(m.typhParse(pg([['臺北市', '今天照常上班、停止上課。'], ['花蓮縣', '今天停止上班、停止上課。']]), D), false, '只停課、或只有外縣市');
eq(m.typhParse(pg([['臺北市', '今天停止上班、停止上課。']], '更新時間：2026/08/11 下午 10:00'), D), null, '昨天的舊公告不可當成今天');
eq(m.typhParse(pg([['臺北市', '今天停止上班、停止上課。']], '115年8月12日'), D), true, '民國年也認得'); eq(m.typhParse('<html>維護中</html>', D), null, '看不懂');
// 假環境
const claims = new Map(), DO = { idFromName: () => 1, get: () => ({ fetch: async (u, o) => { const b = JSON.parse(o.body); let r = {}; if (b.op === 'claim') { if (claims.has(b.k)) r = { ok: false }; else { claims.set(b.k, 1); r = { ok: true }; } } else if (b.op === 'peek') r = { ok: true, on: claims.has(b.k) }; else if (b.op === 'unclaim') { claims.delete(b.k); r = { ok: true }; } else if (b.op === 'txat') r = { ok: true, at: txAt }; return new Response(JSON.stringify(r)); } }) };
let zero = {}, usRuns = [], fires = [], fireOk = true, txAt = 0; let holOk = true, typh = none, sent = [], down = false, ix = null; const kv = {};
const env = { US: { get: async (k, t) => k === 'hold/chat' ? '1' : k === 'site/rot.json' ? { asof: { TW: '2026-12-24' }, cands: [] } : null, put: async (k, v) => { kv[k] = v; } }, QUOTA: DO, TG_TOKEN: 'x', LIVE_CFG: JSON.stringify({ ix: 'https://ix.local/' }),
  ASSETS: { fetch: async r => String(r.url).endsWith('/holidays.json') && holOk ? new Response('{"2026-12-25":"行憲紀念日"}') : new Response('', { status: 404 }) } };
globalThis.fetch = async (u, o) => { u = String(u); if (u.includes('api.telegram.org')) { if (down) return { ok: false, status: 500 }; sent.push(JSON.parse(o.body).text); return { ok: true, status: 200 }; }
  if (u.includes('/news-data/meta.json')) return new Response(JSON.stringify({ zero })); if (u.includes('/us_news.yml/runs')) return new Response(JSON.stringify({ workflow_runs: usRuns }));
  if (u.includes('api.anthropic.com')) { fires.push({ u, h: o.headers, t: JSON.parse(o.body).text }); return { ok: fireOk, status: fireOk ? 200 : 401 }; }
  if (u.includes('dgpa.gov.tw')) { if (typh === null) throw Error('timeout'); return new Response(typh); } if (u.includes('ix.local') && ix) return new Response(JSON.stringify([{ symbol: '^TWII', price: 100, regularMarketOpen: 99, regularMarketTime: ix }])); return new Response('', { status: 500 }); };
const at = (s, hm) => Date.parse(`${s}T${hm}:00+08:00`), run = async (f, s, hm) => { sent = []; await f(env, at(s, hm)); return sent.length; }, clear = () => { claims.clear(); m.__reset(); };
// 08:00 那一則
clear(); eq(await run(m.twHolNotify, '2026-12-25', '07:59'), 0, '07:59 不發'); down = true; await run(m.twHolNotify, '2026-12-25', '08:00'); down = false;
eq(await run(m.twHolNotify, '2026-12-25', '08:01'), 1, '失敗下一分鐘補'); if (!sent[0].includes('今天台股休市（行憲紀念日）') || !sent[0].includes('桃奈')) bad('文字：' + sent[0]); if (process.env.SHOW) console.log(sent[0]);
eq(await run(m.twHolNotify, '2026-12-25', '08:02'), 0, '不重發'); eq(JSON.parse(kv['ops/twday']), { day: '2026-12-25', closed: '行憲紀念日', typh: '未查', list: 1 }, '判斷紀錄');
clear(); eq(await run(m.twHolNotify, '2026-12-24', '08:00'), 0, '開盤日不發'); eq(JSON.parse(kv['ops/twday']).typh, false, '開盤日有查停班公告');
clear(); typh = pg([['臺北市', '今天停止上班、停止上課。']], ''); eq(await run(m.twHolNotify, '2026-12-23', '08:00'), 1, '颱風假要發'); if (!sent[0].includes('臺北市停班')) bad('颱風文字：' + sent[0]); if (process.env.SHOW) console.log(sent[0]);
eq(await run(m.rotMorning, '2026-12-23', '08:55'), 0, '颱風假早盤不發'); clear(); eq(await run(m.twHolNotify, '2026-12-26', '08:00'), 0, '週末不發');
// 早盤提醒
clear(); typh = none; eq(await run(m.rotMorning, '2026-12-25', '08:55'), 0, '休市日早盤不發'); clear(); eq(await run(m.rotMorning, '2026-12-28', '08:55'), 1, '開盤日早盤照發');
clear(); typh = null; holOk = false; eq(await run(m.rotMorning, '2026-12-28', '08:55'), 1, '兩個來源都讀不到時照發，不可默默停掉'); typh = none; holOk = true;
// 電金強弱
clear(); ix = '2026-12-28T01:15:00Z'; eq(await run(m.txWatch, '2026-12-28', '09:20'), 1, '有開盤、資料停了要通知'); eq(await run(m.txWatch, '2026-12-28', '09:25'), 0, '只通知一次');
clear(); eq(await run(m.txWatch, '2026-12-28', '15:30'), 1, '夜盤停了要通知'); clear(); eq(await run(m.txWatch, '2026-12-29', '01:00'), 1, '跨過午夜仍算前一天的夜盤');
clear(); ix = '2026-12-24T05:30:00Z'; for (const [s, hm] of [['2026-12-25', '09:20'], ['2026-12-25', '15:30'], ['2026-12-26', '01:00']]) eq(await run(m.txWatch, s, hm), 0, '休市日 ' + s + ' ' + hm);
clear(); ix = '2026-12-22T05:30:00Z'; eq(await run(m.txWatch, '2026-12-23', '09:30'), 0, '臨時停市：加權當天沒有成交就不通知'); clear(); ix = null; eq(await run(m.txWatch, '2026-12-23', '09:30'), 1, '指數也讀不到時照通知');
// 叫醒 Claude：滿 60 分鐘才叫、同一次異常只叫一次、休市不叫、叫不醒退回 Telegram、恢復後下次還會叫
env.CLAUDE_FIRE = ' sk-test '; const F = async (s, hm) => { fires = []; const n = await run(m.txWatch, s, hm); return [fires.length, n]; };
clear(); ix = '2026-12-28T01:15:00Z'; eq(await F('2026-12-28', '09:30'), [0, 0], '45 分鐘先不叫'); eq(await F('2026-12-28', '09:50'), [1, 0], '超過 60 分鐘叫 Claude，不發 Telegram');
if (fires[0].h.authorization !== 'Bearer sk-test' || !fires[0].u.includes('/routines/trig_') || !fires[0].t.includes('2026-12-28 08:45')) bad('叫醒內容：' + JSON.stringify(fires[0])); if (process.env.SHOW) console.log(fires[0].t);
eq(await F('2026-12-28', '09:55'), [0, 0], '同一次異常不重叫'); txAt = at('2026-12-28', '10:00'); eq(await F('2026-12-28', '10:05'), [0, 0], '恢復時安靜'); eq((await F('2026-12-28', '11:05'))[0], 1, '恢復後又停，要再叫'); txAt = 0;
clear(); fireOk = false; eq(await F('2026-12-28', '09:50'), [1, 1], '叫不醒就發 Telegram'); if (!sent[0].includes('60 分鐘')) bad('文字：' + sent[0]); eq(await F('2026-12-28', '09:55'), [0, 0], '退回 Telegram 也只發一次'); fireOk = true;
clear(); ix = '2026-12-24T05:30:00Z'; eq(await F('2026-12-25', '10:30'), [0, 0], '休市日不叫');
// 新聞：來源沒抓到、美股新聞連續失敗
const N = async (f, s, hm) => { fires = []; const n = await run(f, s, hm); return [fires.length, n]; };
clear(); zero = { uanalyze: 3, udn: 4, cna: 1 }; eq(await N(m.newsZeroNotify, '2026-12-28', '10:00'), [1, 0], '兩家一起壞只叫一次'); if (!/連續 3 輪/.test(fires[0].t) || !/連續 4 輪/.test(fires[0].t) || /1 輪/.test(fires[0].t)) bad('新聞內容：' + fires[0].t); if (process.env.SHOW) console.log(fires[0].t);
eq(await N(m.newsZeroNotify, '2026-12-28', '10:10'), [0, 0], '同一天不重叫'); eq((await N(m.newsZeroNotify, '2026-12-29', '10:00'))[0], 1, '隔天還壞再叫一次');
clear(); fireOk = false; eq(await N(m.newsZeroNotify, '2026-12-28', '10:00'), [1, 1], '叫不醒發 Telegram'); down = true; clear(); await N(m.newsZeroNotify, '2026-12-28', '10:00'); down = false; fireOk = true; eq((await N(m.newsZeroNotify, '2026-12-28', '10:10'))[0], 1, '兩邊都失敗下次要再試');
zero = {}; clear(); eq(await N(m.newsZeroNotify, '2026-12-28', '10:00'), [0, 0], '正常不叫'); env.GH_TOKEN = 'x';
const ur = (id, c, hm) => ({ id, status: 'completed', conclusion: c, created_at: new Date(at('2026-12-28', hm)).toISOString() }); usRuns = [ur(2, 'failure', '09:40'), ur(1, 'success', '09:10')]; eq(await N(m.usNewsFailAlert, '2026-12-28', '10:00'), [0, 0], '單次失敗不叫');
usRuns = [ur(3, 'failure', '10:10'), ur(2, 'failure', '09:40')]; eq(await N(m.usNewsFailAlert, '2026-12-28', '10:20'), [1, 0], '連續兩次要叫'); usRuns = [ur(4, 'failure', '10:40'), ur(3, 'failure', '10:10')]; eq(await N(m.usNewsFailAlert, '2026-12-28', '10:50'), [0, 0], '一直壞不可每 30 分鐘叫一次');
clear(); const g0 = env.US.get; let t1 = 'x'; env.US.get = async (k, t) => k === 'ops/firetest' ? t1 : g0(k, t); env.US.delete = async () => { t1 = null; }; eq((await N(m.fireTest, '2026-12-28', '10:00'))[0], 1, '試叫'); eq((await N(m.fireTest, '2026-12-28', '10:10'))[0], 0, '試叫只一次'); eq(JSON.parse(kv['ops/fire']).code, 200, '叫醒結果有記錄');
// 資料落後：停在同一天只叫一次；連假不叫
const put = (tw, us) => { m.botCache.TW = { at: Date.now() + 9e8, d: { asof: tw } }; m.botCache.US = { at: Date.now() + 9e8, d: { asof: us } }; };
clear(); put('2026-12-24', '2026-12-24'); eq(await N(m.dataLagNotify, '2026-12-28', '10:10'), [0, 0], '聖誕連假不叫'); put('2026-12-22', '2026-12-28'); eq(await N(m.dataLagNotify, '2026-12-29', '10:10'), [1, 0], '台股真的落後要叫'); if (!fires[0].t.includes('台股資料停在 12/22')) bad('落後內容：' + fires[0].t); if (process.env.SHOW) console.log(fires[0].t);
eq(await N(m.dataLagNotify, '2026-12-29', '18:10'), [0, 0], '同一天資料不重叫'); fireOk = false; clear(); eq(await N(m.dataLagNotify, '2026-12-29', '10:10'), [1, 1], '叫不醒發 Telegram'); fireOk = true;
delete env.CLAUDE_FIRE;
// 資料落後扣掉休市日
const H = { '2026-12-25': '行憲紀念日' }; eq(m.wdLag('2026-12-24', '2026-12-28'), 2, '不給休市日表照舊'); eq(m.wdLag('2026-12-24', '2026-12-28', x => H[x]), 1, '台股扣掉休市'); eq(m.wdLag('2026-12-24', '2026-12-25', m.usHoliday), 0, '美股扣掉聖誕節');
console.log(fail ? 'FAILED' : 'OK'); process.exit(fail ? 1 : 0);
