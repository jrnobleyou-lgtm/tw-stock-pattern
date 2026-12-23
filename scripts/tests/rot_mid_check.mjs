// 12/17 09:30「盤中對照」通知固定檢查（全用假資料，不連網）：文字、時間窗、休市不發、去重、失敗重試。用法：node scripts/tests/rot_mid_check.mjs
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const tmp = path.join(os.tmpdir(), 'rot_mid_w.mjs');
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nexport {rotMidText, rotMid};');
const m = await import(tmp);
let fail = 0; const bad = t => { fail++; console.log('FAIL', t); };
const mk = (name, ch) => ({ name, stocks: ch.map((_, i) => name + i) });
const stocks = {}, groups = [];
const add = (name, chs) => { groups.push(mk(name, chs)); chs.forEach((c, i) => { stocks[name + i] = { chg: c, close: 100, vol: 2000 }; }); };
add('甲族群', [3, 4, 5, 3, 2.5, 6]); add('乙族群', [0.5, -1, 0.2, 0.1, 0, 0.3]); add('戊族群', [4, 3, 5, 2.6, 3, 2.4]);
let day = '2026-12-17';
const mkD = () => ({ asof: day, live: { hms: '09:31' }, groups, stocks });
const R = { asof: { TW: '2026-12-17', US: '2026-12-16' }, cands: [{ s: '甲族群' }, { s: '乙族群' }] };
const nz = t => String(t).replace(/\u2060/g, '').replace(/\u00a0/g, ' ');   // 條列文字用不換行字元包起來，比對前先還原
const d = mkD(), t = nz(m.rotMidText(R, d));
if (!t) bad('應有文字'); else {
  for (const w of ['✅ NO.1 ⟦b|甲族群⟧ 已轉強', '平均漲跌', '🔥【強勢族群】', '🧊【弱勢族群】', '戊族群', 'NO.2 ⟦b|乙族群⟧ 未達轉強']) if (!t.includes(w)) bad('缺：' + w);
  if (t.includes('✅ NO.2')) bad('乙族群沒轉強，不該寫已轉強');
}
const t2 = nz(m.rotMidText({ ...R, cands: [{ s: '乙族群' }] }, d));
if (!t2.includes('未達轉強') || t2.includes('✅ NO.1')) bad('沒對上要寫未達轉強');
if (m.rotMidText({ cands: [], confirmed: [] }, d) !== null) bad('候選、已確認都沒有才不發');
const t3 = nz(m.rotMidText({ cands: [], confirmed: [{ s: '甲族群' }, { s: '乙族群' }, { s: '沒有的族群' }] }, d));
for (const w of ['今天沒有候選族群', '✅ ⟦b|甲族群⟧ 強勢中', '• ⟦b|乙族群⟧', '⟦b|沒有的族群⟧ 盤中資料不足', '🔥【強勢族群】']) if (!t3.includes(w)) bad('沒有候選時缺：' + w);
const claims = new Map(), DO = { idFromName: () => 1, get: () => ({ fetch: async (u, o) => { const b = JSON.parse(o.body); let r = {}; if (b.op === 'claim') { if (claims.has(b.k)) r = { ok: false }; else { claims.set(b.k, 1); r = { ok: true }; } } else if (b.op === 'peek') r = { ok: claims.has(b.k) }; else if (b.op === 'unclaim') { claims.delete(b.k); r = { ok: true }; } return new Response(JSON.stringify(r)); } }) };
const env = { US: { get: async (k) => k === 'site/rot.json' ? R : k === 'hold/chat' ? '1' : null, put: async () => { } }, QUOTA: DO, TG_TOKEN: 'x', ASSETS: { fetch: async () => new Response('window.D=' + JSON.stringify(mkD())) } };
let sent = 0, down = false; const bodies = []; globalThis.fetch = async (u, o) => down ? { ok: false, status: 500 } : (sent++, bodies.push(o && o.body), { ok: true, status: 200 });
const at = (dd, h, mi) => Date.UTC(2026, 11, dd, h, mi) - 8 * 3600e3;
const go = async w => { const b = sent; await m.rotMid(env, w); return sent - b; };
if (await go(at(17, 9, 29)) !== 0) bad('09:29 不該發'); if (await go(at(19, 9, 31)) !== 0) bad('週六不該發'); if (await go(at(17, 9, 46)) !== 0) bad('09:46 不該發');
down = true; if (await go(at(17, 9, 30)) !== 0) bad('送失敗'); down = false;
if (await go(at(17, 9, 31)) !== 1) bad('失敗後下一分鐘要補送'); if (await go(at(17, 9, 32)) !== 0) bad('同一天不重發');
day = '2026-12-16'; if (await go(at(18, 9, 30)) !== 0) bad('資料日不是今天（休市）不該發');
if (process.env.SHOW) console.log(t.replace(/⟦[rgw]\|(.*?)⟧/g,'$1').replace(/⟦b\|(.*?)⟧/g, '$1'));
console.log(fail ? 'FAILED' : 'OK'); process.exit(fail ? 1 : 0);
