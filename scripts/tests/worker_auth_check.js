// 12/10 Opus 建議：每個「只給管理者」的 API，沒登入一律要被擋（美股資料不外露的最後一道保險）。不連網。執行：node scripts/tests/worker_auth_check.js
const fs = require("fs"), vm = require("vm"), path = require("path"), assert = require("assert");
const src = fs.readFileSync(path.join(__dirname, "..", "..", "site", "worker.js"), "utf8").replace("export class Quota", "class Quota").replace("export default", "globalThis.__W =");
const kv = { get: async (k, t) => (k === "auth" ? (t === "json" ? { hash: "x".repeat(64) } : "x") : null), put: async () => {}, delete: async () => {}, list: async () => ({ keys: [] }) };
const ctx = { crypto: globalThis.crypto, TextEncoder, URL, Response, Request, Headers, fetch: () => { throw new Error("不可連網"); }, console, caches: { default: { match: async () => null, put: async () => {} } }, setTimeout, clearTimeout };
ctx.globalThis = ctx; vm.createContext(ctx); vm.runInContext(src, ctx);
const W = ctx.__W, env = { US: kv, GLB_CFG: JSON.stringify({ SOXX: { h: "http://x.test/h", q: "http://x.test/q", name: "S" } }) }, cx = { waitUntil() {} };
// [網址, 方法]：沒帶任何登入資料時，這些一律不可回 200（要 401／403／303 轉登入頁）
const LOCKED = [
  ["/api/us-news?c=AAA", "GET"], ["/api/us-sum?c=AAA", "GET"], ["/api/targets?m=US", "GET"], ["/api/alerts", "GET"], ["/api/live", "GET"], ["/api/board", "GET"], ["/api/ovn", "GET"],
  ["/api/gidx?k=SOXX", "GET"], ["/api/draw?m=US&c=AAA", "POST"], ["/api/draw-archive", "GET"], ["/api/fav?m=US", "GET"], ["/api/fav?m=US", "POST"],
  ["/api/recompare?m=US", "POST"], ["/api/tg-status", "GET"], ["/api/tg-setup", "POST"], ["/api/hold-test", "GET"], ["/api/hold-test?kind=bwt", "GET"], ["/api/hold-test-us", "GET"], ["/api/tg-us-setup", "POST"],
  ["/admin/", "GET"], ["/admin/settings", "GET"], ["/admin/data.js", "GET"], ["/admin/etf.json", "GET"], ["/admin/etfk.json", "GET"], ["/admin/oas.json", "GET"], ["/admin/rot.json", "GET"], ["/admin/s/AAA.json", "GET"], ["/admin/f/AAA.json", "GET"],
];
let n = 0, bad = [];
const EMPTY_OK = ["/api/draw?m=US&c=AAA"];   // 讀取美股畫線沒登入時回空陣列（不洩漏內容）
(async () => {
  for (const u of EMPTY_OK) { const r = await W.fetch(new Request("https://x.test" + u), env, cx); n++; if (r.status !== 200 || (await r.text()) !== "[]") bad.push("GET " + u + " 沒登入卻不是空陣列"); }
  for (const [u, m] of LOCKED) {
    let st;
    try { const r = await W.fetch(new Request("https://x.test" + u, { method: m, body: m === "POST" ? "{}" : undefined, headers: { "content-type": "application/json" }, redirect: "manual" }), env, cx); st = r.status; } catch (e) { st = "例外:" + String(e.message).slice(0, 40); }
    n++;
    const hide404 = /^\/api\/(tg|hold-test|board)/.test(u);   // Telegram 相關路由刻意對外人假裝不存在（回 404）；其他路由被刪掉或改名不能算通過
    if (![401, 403, 303].includes(st) && !(hide404 && st === 404)) bad.push(m + " " + u + " → " + st);
  }
  // 電金即時補棒：訪客拿到空的＋pub 標記；自己的工作流程（身分憑證）拿得到；憑證不對等於訪客
  vm.runInContext('githubOidcTx=async t=>t==="good"', ctx);
  const tenv = { ...env, QUOTA: { idFromName: x => x, get: () => ({ fetch: async () => new Response('{"rows":[["a",1]],"at":5}') }) } };
  for (const [h, want] of [[{}, '{"rows":[],"at":null,"pub":1}'], [{ authorization: "Bearer bad" }, '{"rows":[],"at":null,"pub":1}'], [{ authorization: "Bearer good" }, '{"rows":[["a",1]],"at":5}']]) { n++; const x = await (await W.fetch(new Request("https://x.test/api/txh-live", { headers: h }), tenv, cx)).text(); if (x !== want) bad.push("/api/txh-live " + JSON.stringify(h) + " → " + x); }
  if (bad.length) { console.error("失敗：下列路由沒登入卻沒被擋\n" + bad.join("\n")); process.exitCode = 1; } else console.log("管理者路由未登入檢查：" + n + " 項都被擋");
})();
