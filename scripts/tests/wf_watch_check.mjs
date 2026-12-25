// 12/25 排程失敗叫醒 Claude 的固定檢查（全用假資料，不連網）：什麼算失敗、同一次只叫一次、五國沒更新、叫不醒改發 Telegram。用法：node scripts/tests/wf_watch_check.mjs
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const tmp = path.join(os.tmpdir(), 'wf_watch_w.mjs');
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nexport {wfFailed, rotStale, wfWatch};');
const m = await import(tmp);
let fail = 0; const eq = (a, b, t) => { if (JSON.stringify(a) !== JSON.stringify(b)) { fail++; console.log('FAIL', t, '得到', a, '應為', b); } };
const at = (d, h, mi) => Date.UTC(2026, 11, d, h, mi) - 8 * 3600e3, iso = t => new Date(t).toISOString();      // 台灣時間；12/26＝週六、12/27＝週日、12/28＝週一
const run = (id, t, conclusion, status = 'completed') => ({ id, status, conclusion, created_at: iso(t) });
const F = (runs, now, sat) => { const x = m.wfFailed(runs, now, sat); return x ? x.id : null; };
eq(F([run(2, at(28, 16, 44), 'failure')], at(28, 16, 50)), 2, '最新一次失敗');
eq(F([run(3, at(28, 17, 0), 'success'), run(2, at(28, 16, 44), 'failure')], at(28, 17, 20)), null, '之後成功過');
eq(F([run(3, at(28, 17, 0), null, 'in_progress'), run(2, at(28, 16, 44), 'failure')], at(28, 17, 1)), null, '新的還在跑');
eq(F([run(3, at(28, 17, 0), 'cancelled'), run(2, at(28, 16, 44), 'failure')], at(28, 17, 20)), 2, '被取消的不算數');
eq(F([run(2, at(27, 16, 44), 'failure')], at(28, 16, 50)), null, '超過 12 小時的舊事');
eq(F([], at(28, 1, 0)), null, '沒有紀錄');
eq(F([run(2, at(26, 15, 30), 'failure')], at(26, 15, 50), true), 2, '週六同步後失敗');
eq(F([run(2, at(26, 8, 10), 'failure')], at(26, 8, 50), true), null, '週六早上的不是同步');
eq(F([run(2, at(25, 16, 0), 'failure')], at(26, 1, 0), true), null, '週五的不是同步');
eq(m.rotStale('2026-12-28 12:23', at(28, 21, 20)), false, '五國今天更新過');
eq(m.rotStale('2026-12-26 12:23', at(28, 21, 20)), true, '五國今天沒更新');
eq(m.rotStale('2026-12-26 12:23', at(28, 20, 50)), false, '21:00 前不判斷');
eq(m.rotStale('2026-12-26 12:23', at(27, 21, 20)), false, '週日不跑');
eq(m.rotStale('', at(28, 21, 20)), true, '讀不到更新時間');
// 整個流程：假的 KV、Durable Object、GitHub、Claude、Telegram
const claims = new Map(), DO = { idFromName: () => 1, get: () => ({ fetch: async (u, o) => { const b = JSON.parse(o.body); let r = {}; if (b.op === 'claim') { r = { ok: !claims.has(b.k) }; claims.set(b.k, 1); } else if (b.op === 'unclaim') claims.delete(b.k); else if (b.op === 'peek') r = { on: claims.has(b.k) }; return new Response(JSON.stringify(r)); } }) };
let gen = '2026-12-28 12:23', puts = {}, fired = [], tg = [], wake = 200, gh = {};
const env = { GH_TOKEN: 'x', CLAUDE_FIRE: 'k', TG_TOKEN: 't', QUOTA: DO, US: { get: async k => k === 'site/rot.json' ? `{"v":1,"gen":"${gen}","hist":{}}` : k === 'hold/chat' ? '1' : null, put: async (k, v) => { puts[k] = v; } } };
globalThis.fetch = async (u, o) => { u = String(u);
  if (u.includes('api.anthropic.com')) { if (wake === 200) fired.push(JSON.parse(o.body).text); return new Response('{}', { status: wake }); }
  if (u.includes('api.telegram.org')) { tg.push(JSON.parse(o.body).text); return new Response('{"ok":true}'); }
  const k = Object.keys(gh).find(k => u.includes('/' + k + '/')); return k ? new Response(JSON.stringify({ workflow_runs: gh[k] })) : new Response('{}', { status: 404 }); };
gh = { 'research-daily.yml': [run(77, at(28, 16, 44), 'failure')] };
await m.wfWatch(env, at(28, 16, 40)); eq(fired.length, 0, '不是 20／50 分不看');
await m.wfWatch(env, at(28, 16, 50)); eq(fired.length, 1, '研究室失敗要叫醒'); eq(/研究室首頁更新.*77/.test(fired[0] || ''), true, '說明要有項目與執行編號');
eq(JSON.parse(puts['ops/watch'] || '{}').seen, { 'research-daily.yml': 200 }, '記下看得到私人專案；平日不看同步');
await m.wfWatch(env, at(28, 17, 20)); eq(fired.length, 1, '同一次失敗只叫一次');
gh = {}; await m.wfWatch(env, at(28, 21, 20)); eq(fired.length, 1, '五國正常、看不到專案時不叫醒');
gen = '2026-12-28 12:23'; await m.wfWatch(env, at(29, 21, 20)); eq(fired.length, 2, '五國沒更新要叫醒'); await m.wfWatch(env, at(29, 21, 50)); eq(fired.length, 2, '五國一天只叫一次');
wake = 401; gh = { 'us.yml': [run(88, at(26, 15, 40), 'failure')] }; await m.wfWatch(env, at(26, 15, 50)); eq([fired.length, tg.length], [2, 1], '叫不醒改發 Telegram');
console.log(fail ? 'FAILED' : 'OK'); process.exit(fail ? 1 : 0);
