// 台指期：訪客一律備援、不碰主來源；登入先問主來源，連不上時 5 分鐘內直接用備援（假資料，不連網）
const fs = require("fs"), vm = require("vm"), path = require("path"), assert = require("assert");
const src = fs.readFileSync(path.join(__dirname, "../../site/worker.js"), "utf8").replace(/^import .*$/gm, "").replace(/export default/, "globalThis.__W =").replace(/^export /gm, "") + "\nglobalThis.__hmac=hmac;";
const mk = (up, alt) => {
  const st = { main: 0, alt: 0, store: new Map(), up, alt_ok: alt };
  const cache = { match: async r => { const x = st.store.get(r.url); return x ? x.clone() : undefined; }, put: async (r, v) => { st.store.set(r.url, v); } };
  const ctx = { console, Response, Request, Headers, URL, URLSearchParams, TextEncoder, TextDecoder, crypto, setTimeout, clearTimeout, atob, btoa, AbortController, AbortSignal, DurableObject: class {}, caches: { default: cache },
    fetch: async u => { if (/main\.local/.test(u)) { st.main++; return st.up === 403 ? new Response("no", { status: 403 }) : st.up ? new Response(JSON.stringify({ RtData: { QuoteList: [{ SymbolID: "TXFA7-F", CDate: "20261224", CTime: "100000", COpenPrice: "1", CHighPrice: "3", CLowPrice: "1", CLastPrice: "2", CRefPrice: "1" }] } })) : new Response("x", { status: 520 }); }
      st.alt++; return st.alt_ok ? new Response(JSON.stringify([{ symbol: "WTX&", symbolName: "台指期", regularMarketTime: "2026-12-24T02:00:00Z", price: { raw: 5 }, regularMarketOpen: { raw: 5 }, regularMarketDayHigh: { raw: 5 }, regularMarketDayLow: { raw: 5 }, regularMarketPreviousClose: { raw: 4 } }])) : new Response("x", { status: 500 }); } };
  vm.createContext(ctx); vm.runInContext(src, ctx);
  const call = async (env, login, keep) => {
    const w = [], exp = String(Date.now() + 1e6), h = login ? { cookie: `us_auth=${exp}.${await ctx.__hmac("h1", exp)}` } : {};
    const r = await ctx.__W.fetch(new Request("https://x/api/tx", { headers: h }), { ...env, US: { get: async k => (k === "auth" ? { hash: "h1" } : null) } }, { waitUntil: p => w.push(p) }); await Promise.all(w); const j = await r.json(); j.__s = r.status; j.__cc = r.headers.get("cache-control");
    assert.ok(![...st.store].some(([k, v]) => k !== "https://cache.local/api/tx" && k !== "https://cache.local/txdown"), "登入版不可寫進快取"); if (!keep) { st.store.delete("https://cache.local/api/tx"); vm.runInContext("txMemo=null", ctx); } return j; };
  return { st, call, ctx };
};
(async () => {
  const E = { SRC_FUT: "https://alt.local/", LIVE_CFG: JSON.stringify({ tx: { u: "https://main.local/q", h: {} } }) }, N = { LIVE_CFG: E.LIVE_CFG };
  let m = mk(true, true), j = await m.call(E); assert.strictEqual(j.day.c, 5, "訪客看備援"); assert.strictEqual(m.st.main, 0, "訪客不可打主來源"); assert.ok(/public/.test(j.__cc));
  m.st.alt_ok = false; j = await m.call(E); assert.strictEqual(j.__s, 502); assert.strictEqual(m.st.main, 0, "備援壞了，訪客也不可改用主來源");
  m = mk(true, true); j = await m.call(E, 1, 1); assert.strictEqual(j.day.c, 2); assert.strictEqual(m.st.alt, 0, "主來源正常時不用備援"); assert.ok(/private, no-store/.test(j.__cc));
  j = await m.call(E, 0, 1); assert.strictEqual(j.day.c, 5, "登入版的快取不可給訪客"); j = await m.call(E, 1, 1); assert.strictEqual(j.day.c, 2, "訪客的快取不可給登入版"); assert.strictEqual(m.st.main, 2, "5 秒內共用");
  m = mk(false, true); j = await m.call(E, 1); assert.strictEqual(j.day.c, 5); assert.strictEqual(m.st.main, 4);
  j = await m.call(E, 1); assert.strictEqual(j.day.c, 5); assert.strictEqual(m.st.main, 4, "第二次不再打主來源");
  m.st.alt_ok = false; m.st.up = true; j = await m.call(E, 1); assert.strictEqual(j.day.c, 2, "備援壞了就回頭問主來源");
  m = mk(false, false); await m.call(N, 1); await m.call(N, 1); assert.strictEqual(m.st.main, 8, "沒設備援就每次照舊");
  m = mk(true, true); j = await m.call({ SRC_FUT: E.SRC_FUT }, 1); assert.strictEqual(j.day.c, 5, "沒設 LIVE_CFG：登入也是備援"); assert.strictEqual(m.st.main, 0);
  m = mk(403, true); j = await m.call(E, 1); assert.strictEqual(j.day.c, 5); assert.strictEqual(m.st.main, 2, "被拒絕不重試（日夜盤各一次）"); m.st.alt_ok = false; m.st.store.clear(); vm.runInContext("txDownAt=0", m.ctx); await m.call(E, 1); assert.strictEqual(m.st.main, 2, "被拒絕後 15 分鐘內，備援壞了也不可再問");
  console.log("ok");
})().catch(e => { console.error(e); process.exit(1); });
