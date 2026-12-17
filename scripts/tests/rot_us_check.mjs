// 12/17 美股早盤（美東 09:20）／盤中對照（美東 10:00）通知固定檢查（假資料、不連網）：冬令夏令自動換算、週末不發、盤中資料不是今天不發、去重。用法：node scripts/tests/rot_us_check.mjs
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const tmp = path.join(os.tmpdir(), 'rot_us_w.mjs');
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nexport {rotUs, etNow};');
const m = await import(tmp);
let fail = 0; const bad = t => { fail++; console.log('FAIL', t); };
const RealDate = Date; let NOW = null;
globalThis.Date = class extends RealDate { constructor(...a) { if (a.length === 0 && NOW != null) super(NOW); else super(...a); } static now() { return NOW != null ? NOW : RealDate.now(); } };
const U = (y, mo, d, h, mi) => RealDate.UTC(y, mo - 1, d, h, mi);
// 冬令 12/17 美東 09:20 = UTC 14:20；夏令 7/15 美東 09:20 = UTC 13:20
const w = m.etNow(U(2026, 12, 17, 14, 20)), s = m.etNow(U(2026, 7, 15, 13, 20));
if (w.em !== 560 || s.em !== 560) bad('冬令夏令都該是美東 09:20：' + JSON.stringify([w, s]));
const stocks = {}, groups = []; const add = (name, chs) => { groups.push({ name, stocks: chs.map((_, i) => name + i) }); chs.forEach((c, i) => { stocks[name + i] = { chg: c, close: 100, vol: 2000 }; }); };
add('甲族群', [3, 4, 5, 3, 2.5, 6]); add('丙族群', [1, 2, 0.5, 0.2, 0.3, 0.1]);
const mkD = ymd => ({ asof: '2026-12-16', groups, stocks, usLive: ymd ? { date: ymd, hms: '10:01' } : null });
let live = '2026-12-17';
const R = { asof: { TW: '2026-12-17' }, cands: [{ s: '甲族群' }] };
const claims = new Map(), DO = { idFromName: () => 1, get: () => ({ fetch: async (u, o) => { const b = JSON.parse(o.body); let r = {}; if (b.op === 'claim') { if (claims.has(b.k)) r = { ok: false }; else { claims.set(b.k, 1); r = { ok: true }; } } else if (b.op === 'peek') r = { ok: claims.has(b.k) }; else if (b.op === 'unclaim') { claims.delete(b.k); r = { ok: true }; } return new Response(JSON.stringify(r)); } }) };
const env = { US: { get: async (k) => k === 'site/rot.json' ? R : k === 'hold/chat_us' ? '1' : k === 'site/data.js' ? 'window.D=' + JSON.stringify(mkD(live)) : null, put: async () => { } }, QUOTA: DO, TG_TOKEN_US: 'x', SRC_CHART: 'https://c.local/' };
let sent = 0, body = ''; globalThis.fetch = async (u, o) => { if (String(u).includes('c.local')) return { ok: true, status: 200, json: async () => ({ chart: { result: [{ timestamp: [1797400000, 1797500000], indicators: { quote: [{ close: [30.0, 31.5] }] }, meta: { gmtoffset: 0, regularMarketPrice: 31.5, regularMarketTime: 1797500000 } }] } }) }; sent++; body = nz(o && o.body || ''); return { ok: true, status: 200, json: async () => ({}), text: async () => '' }; };
const nz = t => String(t).replace(/\u2060/g, '').replace(/\u00a0/g, ' ');   // 條列文字用不換行字元包起來，比對前先還原
const go = async t => { NOW = t; const b = sent; await m.rotUs(env, t); return sent - b; };
if (await go(U(2026, 12, 17, 14, 19)) !== 0) bad('冬令 09:19 不該發'); if (await go(U(2026, 7, 15, 13, 19)) !== 0) bad('夏令 09:19 不該發');
if (await go(U(2026, 12, 19, 14, 20)) !== 0) bad('美東週六不該發');
if (await go(U(2026, 12, 17, 14, 20)) !== 1) bad('冬令 09:20 要發早盤'); else { if (!body.includes('美股早盤提醒') || !body.includes('盤後一眼看懂') || !body.includes('美債10年殖利率') || !body.includes('強勢族群') || !body.includes('嫣紫')) bad('早盤文字：' + body.slice(0, 200)); }
if (await go(U(2026, 12, 17, 14, 21)) !== 0) bad('同一天早盤不重發');
if (await go(U(2026, 7, 15, 13, 20)) !== 1) bad('夏令 09:20 也要發早盤（自動換算）');
if (await go(U(2026, 12, 17, 15, 0)) !== 1) bad('冬令 10:00 要發盤中對照'); else { if (!body.includes('已轉強') || !body.includes('嫣紫') || body.includes('桃奈')) bad('對照文字：' + body.slice(0, 300)); }
live = '2026-12-16'; if (await go(U(2026, 12, 18, 15, 0)) !== 0) bad('盤中資料不是今天（休市）不該發對照');
if (process.env.SHOW) { NOW = U(2026, 12, 18, 14, 20); claims.clear(); await m.rotUs(env, NOW); console.log(JSON.parse(body).text); }
console.log(fail ? 'FAILED' : 'OK'); process.exit(fail ? 1 : 0);
