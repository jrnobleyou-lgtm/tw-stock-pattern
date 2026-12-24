// 台指期：期交所連不上時，5 分鐘內直接用備援（不再每次白等）；沒有備援、或備援失敗就照原流程（假資料，不連網）
const fs = require("fs"), vm = require("vm"), path = require("path"), assert = require("assert");
const src = fs.readFileSync(path.join(__dirname, "../../site/worker.js"), "utf8").replace(/^import .*$/gm, "").replace(/export default/, "globalThis.__W =").replace(/^export /gm, "");
const mk = (up, alt) => {
  const st = { tfx: 0, alt: 0, store: new Map(), up, alt_ok: alt };
  const cache = { match: async r => { const x = st.store.get(r.url); return x ? x.clone() : undefined; }, put: async (r, v) => { st.store.set(r.url, v); } };
  const ctx = { console, Response, Request, Headers, URL, URLSearchParams, TextEncoder, TextDecoder, crypto, setTimeout, clearTimeout, atob, btoa, AbortController, AbortSignal, DurableObject: class {}, caches: { default: cache },
    fetch: async u => { if (/taifex/.test(u)) { st.tfx++; return st.up ? new Response(JSON.stringify({ RtData: { QuoteList: [{ SymbolID: "TXFA7-F", CDate: "20261224", CTime: "100000", COpenPrice: "1", CHighPrice: "3", CLowPrice: "1", CLastPrice: "2", CRefPrice: "1" }] } })) : new Response("x", { status: 520 }); }
      st.alt++; return st.alt_ok ? new Response(JSON.stringify([{ symbol: "WTX&", symbolName: "台指期", regularMarketTime: "2026-12-24T02:00:00Z", price: { raw: 5 }, regularMarketOpen: { raw: 5 }, regularMarketDayHigh: { raw: 5 }, regularMarketDayLow: { raw: 5 }, regularMarketPreviousClose: { raw: 4 } }])) : new Response("x", { status: 500 }); } };
  vm.createContext(ctx); vm.runInContext(src, ctx);
  const call = async env => { const w = []; const r = await ctx.__W.fetch(new Request("https://x/api/tx"), env, { waitUntil: p => w.push(p) }); await Promise.all(w); const j = await r.json(); st.store.delete("https://cache.local/api/tx"); return j; };
  return { st, call };
};
(async () => {
  const E = { SRC_FUT: "https://alt.local/" };
  let m = mk(false, true), j = await m.call(E); assert.strictEqual(j.day.c, 5); assert.strictEqual(m.st.tfx, 4);
  j = await m.call(E); assert.strictEqual(j.day.c, 5); assert.strictEqual(m.st.tfx, 4, "第二次不再打期交所");
  m.st.alt_ok = false; m.st.up = true; j = await m.call(E); assert.strictEqual(j.day.c, 2, "備援壞了就回頭問期交所");
  m = mk(true, true); j = await m.call(E); await m.call(E); assert.strictEqual(j.day.c, 2); assert.strictEqual(m.st.alt, 0, "期交所正常時不用備援");
  m = mk(false, false); await m.call({}); await m.call({}); assert.strictEqual(m.st.tfx, 8, "沒設備援就每次照舊");
  console.log("ok");
})().catch(e => { console.error(e); process.exit(1); });
