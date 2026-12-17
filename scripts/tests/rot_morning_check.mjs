// 12/17 早盤「五國聰明錢」通知固定檢查（全用假資料，不連網）：文字內容、沒有 NO.1 不發、時間窗與去重。用法：node scripts/tests/rot_morning_check.mjs
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const tmp = path.join(os.tmpdir(), 'rot_morning_w.mjs');
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nexport {rotMorningText, rotMorning};');
const m = await import(tmp);
let fail = 0; const bad = t => { fail++; console.log('FAIL', t); };
const R = { asof: { TW: '2026-12-17', US: '2026-12-16', JP: '2026-12-17', KR: '2026-12-16', CN: '2026-12-17' },
  cands: [{ s: '甲族群', tw: 1.5, order: [{ c: 'US', d: '2026-12-16', f: 0.5, t: 1.0, g: 6.9 }, { c: 'CN', d: '2026-12-17', f: 0.7, t: 1.0, g: null }] }, { s: '乙族群', tw: 3.4, order: [{ c: 'CN', d: '2026-12-16', f: 3.7, t: 6.6 }] }],
  alerts: [{ t: 'no1', s: '甲族群', d: '2026-12-17' }, { t: 'follow', s: '丙族群', lag: 0, d: '2026-12-17' }], drops: ['丁族群'] };
const t = m.rotMorningText(R);
for (const w of ['NO.1 最可能先啟動', '⟦b|甲族群⟧', '美股 12/16 先啟動，台股還沒跟上（現占 1.5%）', '累計+6.9%', '候選第 2～5 名', 'NO.2 ⟦b|乙族群⟧', '候選第一名換成「甲族群」', '台股跟上：丙族群（同一天）', '📉 丁族群：占比增加但下跌', '💤 台 未啟動', '🚀 陸股 12/16 啟動', '桃奈']) 
  if (!t.includes(w)) bad('缺：' + w);
if (t.includes('要注意') || t.includes('尚未回測')) bad('不該有「要注意」與回測字樣（使用者 12/17 決定：蠢蠢欲動回測有用才加）');
if (m.rotMorningText({ cands: [] }) !== null) bad('沒有 NO.1 應回傳 null（不發）');
if (!m.rotMorningText({ ...R, cands: [R.cands[0]], alerts: [], drops: [] }).includes('今天沒有新變化')) bad('沒有提醒要寫「今天沒有新變化」');
// 時間窗與去重（假的 KV／Durable Object／Telegram）
const claims = new Map(), DO = { idFromName: () => 1, get: () => ({ fetch: async (u, o) => { const b = JSON.parse(o.body); let r = {}; if (b.op === 'claim') { if (claims.has(b.k)) r = { ok: false }; else { claims.set(b.k, 1); r = { ok: true }; } } else if (b.op === 'peek') r = { on: claims.has(b.k) }; else if (b.op === 'unclaim') { claims.delete(b.k); r = { ok: true }; } return { json: async () => r }; } }) };
const env = { US: { get: async (k, ty) => k === 'site/rot.json' ? R : k === 'hold/chat' ? '1' : null, put: async () => { } }, QUOTA: DO, TG_TOKEN: 'x' };
let sent = 0, down = false; globalThis.fetch = async () => down ? { ok: false, status: 500 } : (sent++, { ok: true, status: 200 });
const at = (d, h, mi) => Date.UTC(2026, 11, d, h, mi) - 8 * 3600e3;
const go = async (w) => { const b = sent; await m.rotMorning(env, w); return sent - b; };
if (await go(at(16, 8, 49)) !== 0) bad('08:49 不該發'); if (await go(at(19, 8, 55)) !== 0) bad('週六不該發');
down = true; if (await go(at(17, 8, 51)) !== 0) bad('送失敗'); down = false;
if (await go(at(17, 8, 52)) !== 1) bad('失敗後下一分鐘要補送'); if (await go(at(17, 8, 53)) !== 0) bad('同一天不重發'); if (await go(at(18, 8, 51)) !== 0) bad('同一版資料隔天不重發');
console.log(fail ? 'FAILED' : 'OK'); process.exit(fail ? 1 : 0);
