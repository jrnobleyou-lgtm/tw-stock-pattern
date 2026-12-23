// 打底吃貨準放量 Telegram 固定檢查（假資料、不連網）：等盤後籌碼發完才發、獨立一則、一天一次、法人不是今天就不發、送失敗會重試。由 test_bwt.py 呼叫
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..'), tmp = path.join(os.tmpdir(), `bwt_w_${process.pid}.mjs`);
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nconst bwtReset = () => { bwtDone = ""; holdMem.clear(); };\nexport { bwtNotify, bwtReset, holdRoute0 };');
const m = await import(tmp); fs.unlinkSync(tmp);
let fail = 0; const eq = (a, b, t) => { if (a !== b) { fail++; console.log('FAIL', t, a, b); } };
let sent = [], ok = true, inst = '2026-12-23', on = new Set();
globalThis.fetch = async (u, o) => { sent.push(JSON.parse(o.body)); return new Response('{}', { status: ok ? 200 : 500 }); };
const R = j => new Response(JSON.stringify(j));
const stub = { fetch: async (a, b) => { const j = JSON.parse(b && b.body ? b.body : await a.text()); if (j.op === 'peek') return R({ on: on.has(j.k) }); if (j.op === 'claim') { if (on.has(j.k)) return R({ ok: false }); on.add(j.k); return R({ ok: true }); } on.delete(j.k); return R({ ok: true }); } };
const env = { TG_TOKEN: 'x', US: { get: async () => '1', put: async () => 0 }, QUOTA: { idFromName: () => 1, get: () => stub }, ASSETS: { fetch: async () => R({ inst, text: '🎯 ⟦b|打底吃貨準放量⟧\n' + '一行<測試>\n'.repeat(700) }) } };
const at = (hm, d = '2026-12-23') => Date.parse(`${d}T${hm}:00+08:00`), go = t => m.bwtNotify(env, t);
await go(at('16:00')); eq(sent.length, 0, '盤後籌碼還沒發就不能發');
on.add('hold:2026-12-23:insdone'); inst = '2026-12-22'; m.bwtReset(); await go(at('16:01')); eq(sent.length, 0, '法人資料不是今天不能發');
inst = '2026-12-23'; ok = false; await go(at('16:02')); eq(on.has('bwt:2026-12-23'), false, '送失敗要放掉旗標');
ok = true; sent = []; await go(at('16:03')); eq(sent.length >= 2, true, '長訊息要分段'); eq(sent[0].text.includes('<b>打底吃貨準放量</b>'), true, '標題粗體'); eq(sent[0].text.includes('盤後籌碼'), false, '獨立一則');
sent = []; await go(at('16:04')); m.bwtReset(); await go(at('16:05')); eq(sent.length, 0, '一天只發一次');
on.clear(); m.bwtReset(); await go(at('19:05')); eq(sent.length > 0, true, '19:00 後不再等盤後籌碼'); sent = []; on.clear(); m.bwtReset();
await go(at('16:00', '2026-12-26')); await go(at('14:00')); eq(sent.length, 0, '週末與收盤前不發');
// 小助手「打底吃貨」鈕（12/23）：沒登入不能發；登入後直接發、當天發過也能再發、不佔用每天那則的旗標
const src = fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8').replace('async function usAuthed(', 'async function usAuthed0(') + '\nconst usAuthed = async req => req.headers.get("x-t") === "1";\nexport { holdRoute0 };'; fs.writeFileSync(tmp, src);
const m2 = await import(tmp + '?2'); fs.unlinkSync(tmp); const U = new URL('https://x.test/api/hold-test?kind=bwt'), hit = h => m2.holdRoute0(new Request(U, { headers: h }), env, U);
sent = []; on.clear(); eq((await hit({})).status, 401, '沒登入要擋'); eq(sent.length, 0, '沒登入不能發');
const j = await (await hit({ 'x-t': '1' })).json(); eq(j.sent, true, '按鈕要發出'); eq(sent.length >= 2, true, '按鈕有送到 Telegram'); eq('text' in j, false, '不回傳內容'); eq(on.has('bwt:2026-12-23'), false, '不佔用每日旗標');
if (!fail) console.log('ok'); process.exit(fail ? 1 : 0);
