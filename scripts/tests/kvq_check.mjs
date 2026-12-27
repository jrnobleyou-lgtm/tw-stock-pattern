// 12/27 寫入額度用完／恢復的 Telegram（全用假資料，不連網）。用法：node scripts/tests/kvq_check.mjs
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..'), tmp = path.join(os.tmpdir(), `kvq_w_${process.pid}.mjs`);
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nexport {kvqEnv, kvqHit, kvqBack, kvqQuiet, kvqNear, holdMem};');
const m = await import(tmp); fs.unlinkSync(tmp);
let fail = 0; const eq = (a, b, t) => { if (JSON.stringify(a) !== JSON.stringify(b)) { fail++; console.log('FAIL', t, '得到', a, '應為', b); } };
const at = (d, h, mi) => Date.UTC(2026, 11, d, h, mi) - 8 * 3600e3, iso = t => new Date(t).toISOString();       // 台灣時間；12/26＝週六、27＝週日、29＝週二
let claims, tg, disp, gh, gen, tgOk;
const DO = { idFromName: () => 1, get: () => ({ fetch: async (u, o) => { const b = JSON.parse(o.body); let r = {}; if (b.op === 'claim') { r = { ok: !claims.has(b.k) }; claims.add(b.k); } else if (b.op === 'unclaim') claims.delete(b.k); else if (b.op === 'peek') r = { on: claims.has(b.k) }; return new Response(JSON.stringify(r)); } }) };
let used = 0, polls = 0, err = null; const puts = {}; const KV = { get: async k => k === 'site/rot.json' ? `{"gen":"${gen}"}` : k === 'hold/chat' ? '1' : null, put: async (k, v) => { if (err) throw new Error(err); puts[k] = v; return 7; } };
const env = { GH_TOKEN: 'x', TG_TOKEN: 't', QUOTA: DO, US: KV };
globalThis.fetch = async (u, o) => { u = String(u);
  if (u.includes('api.telegram.org')) { if (tgOk) tg.push(JSON.parse(o.body).text); return new Response('{}', { status: tgOk ? 200 : 500 }); }
  if (u.endsWith('/v4/accounts')) return new Response('{"result":[{"id":"a"}]}');
  if (u.endsWith('/graphql')) { polls++; return new Response(JSON.stringify(used < 0 ? { errors: [{ message: 'not authorized' }] } : { data: { viewer: { accounts: [{ k: [{ sum: { requests: used - 5 } }, { sum: { requests: 5 } }] }] } } })); }
  if (u.includes('/dispatches')) { disp.push(u.split('/workflows/')[1].split('/')[0]); return new Response(null, { status: 204 }); }
  const k = Object.keys(gh).find(k => u.includes('/' + k + '/')); return new Response(JSON.stringify({ workflow_runs: k ? gh[k] : [] })); };
const reset = () => { claims = new Set(); m.holdMem.clear(); tg = []; disp = []; gh = {}; gen = '2026-12-26 12:23'; tgOk = true; };
const run = (t, conclusion, status = 'completed') => ({ id: t, status, conclusion, created_at: iso(t), updated_at: iso(t + 25 * 60e3) });
const hit = d => claims.add('kvq:hit:2026-12-' + d);
// 用完
reset(); const e = m.kvqEnv(env);
eq(await e.US.put('a', 'b'), 7, '正常寫入不受影響'); eq(await e.US.get('hold/chat'), '1', '讀取不受影響');
const tryPut = async msg => { err = msg; let t = ''; try { await e.US.put('a', 'b'); } catch (x) { t = x.message; } err = null; return t; };
eq(await tryPut('KV PUT failed: 429 Too Many Requests'), 'KV PUT failed: 429 Too Many Requests', '同一鍵寫太快不是額度用完'); eq(tg.length, 0, '不誤報');
eq(await tryPut('KV put() limit exceeded for the day.'), 'KV put() limit exceeded for the day.', '錯誤照樣往外丟'); await tryPut('KV put() limit exceeded for the day.');
eq(tg.length, 1, '同一天只通知一次'); eq(/額度用完/.test(tg[0] || ''), true, '內容'); 
reset(); tgOk = false; await m.kvqHit(env, at(26, 15, 0)); tgOk = true; await m.kvqHit(env, at(26, 15, 10)); eq(tg.length, 1, '發送失敗下次再試');
// 恢復
reset(); gh = { 'us_news.yml': [run(at(27, 8, 10), 'success')] }; await m.kvqBack(env, at(27, 8, 30)); eq(tg.length, 0, '昨天沒用完就不發');
hit(26); await m.kvqBack(env, at(27, 8, 30)); eq([tg.length, disp.length], [1, 0], '週日：新聞恢復就通知'); eq(/美股頁|五國|⚠/.test(tg[0]), false, '沒有要補的不列'); await m.kvqBack(env, at(27, 8, 40)); eq(tg.length, 1, '只通知一次');
reset(); hit(26); gen = '2026-12-25 12:23'; gh = { 'us.yml': [run(at(26, 21, 0), 'failure')], 'us_news.yml': [run(at(27, 8, 10), 'success')] }; await m.kvqBack(env, at(27, 8, 20)); await m.kvqBack(env, at(27, 8, 30));
eq([disp, tg.length], [['us.yml'], 0], '週日：昨天美股失敗，補跑一次、先不通知');
gh['us.yml'].unshift(run(at(27, 8, 20), 'success')); await m.kvqBack(env, at(27, 8, 50)); eq(tg.length, 1, '補跑成功才通知'); eq(/美股頁：08:45[\s\S]*五國資金[\s\S]*週一 20:20/.test(tg[0]), true, '寫出更新時間與五國');
reset(); hit(28); gen = '2026-12-28 12:23'; gh = { 'us.yml': [run(at(29, 8, 10), null, 'in_progress')], 'us_news.yml': [run(at(29, 8, 10), 'success')] }; await m.kvqBack(env, at(29, 8, 30)); eq(tg.length, 0, '週二：等 08:10 那次跑完');
gh['us.yml'] = [run(at(29, 8, 10), 'success')]; await m.kvqBack(env, at(29, 8, 40)); eq(tg.length, 1, '跑完就通知');
reset(); hit(28); gh = { 'us.yml': [run(at(29, 8, 10), 'failure')], 'us_news.yml': [run(at(29, 8, 10), 'success')] }; await m.kvqBack(env, at(29, 12, 10)); eq(/沒補完[\s\S]*還沒更新成功/.test(tg[0] || ''), true, '4 小時還沒好要講清楚');
// 快用完（990）
reset(); const E2 = { ...env, CF_BUILD_TOKEN: 'c' }; used = 500; await m.kvqNear(E2, at(28, 20, 0)); eq([tg.length, polls], [0, 1], '500 次不通知');
await m.kvqNear(E2, at(28, 20, 1), true); eq(polls, 1, '用量低時不必每分鐘查'); used = 950; await m.kvqNear(E2, at(28, 20, 10)); used = 991; await m.kvqNear(E2, at(28, 20, 11), true); await m.kvqNear(E2, at(28, 20, 12), true);
eq([tg.length, /991／1000/.test(tg[0] || '')], [1, true], '超過 900 改每分鐘查，990 通知一次'); used = 1000; await m.kvqNear(E2, at(28, 20, 13), true); await m.kvqNear(E2, at(28, 20, 20)); eq([tg.length, /用完了/.test(tg[1] || '')], [2, true], '1000 次當作用完，只通知一次');
reset(); used = 1000; await m.kvqNear(E2, at(28, 21, 0)); eq([tg.length, /用完了/.test(tg[0] || '')], [1, true], '一口氣寫滿就直接通知用完'); 
reset(); used = -1; await m.kvqNear(E2, at(28, 22, 0)); eq([tg.length, JSON.parse(puts['ops/kvq']).why], [0, 'not authorized'], '查不到用量時記下原因、不誤報');
// 已知原因不叫醒
reset(); hit(26); eq([await m.kvqQuiet(env, at(26, 21, 20)), await m.kvqQuiet(env, at(27, 8, 20)), await m.kvqQuiet(env, at(27, 9, 20))], [true, true, false], '用完到隔天 09:00 不叫醒 Claude');
console.log(fail ? 'FAILED' : 'OK'); process.exit(fail ? 1 : 0);
