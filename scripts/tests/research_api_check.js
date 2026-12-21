// 研究快照 Worker 路由與寫入權限層的固定檢查（12/21）：全部用假 KV、假 Token，不連網。執行：node scripts/tests/research_api_check.js
const fs = require("fs"), vm = require("vm"), path = require("path"), assert = require("assert");
const src = fs.readFileSync(path.join(__dirname, "..", "..", "site", "worker.js"), "utf8").replace("export class Quota", "class Quota").replace("export default", "globalThis.__W =");
const FAKE = "FAKE_RESEARCH_TOKEN_7c1e9a4d52b8f036", FAKE2 = "FAKE_RESEARCH_TOKEN_SECOND_0000aaaa";
const store = {};
const kv = { get: async (k, t) => (k in store ? (t === "arrayBuffer" ? new TextEncoder().encode(store[k]).buffer : t === "stream" ? new Response(store[k]).body : store[k]) : null), put: async (k, v) => { store[k] = typeof v === "string" ? v : Buffer.from(v).toString("utf8"); }, delete: async () => {}, list: async () => ({ keys: [] }) };
let maxParse = 0;
const J = { parse: (t, ...r) => { maxParse = Math.max(maxParse, String(t).length); return JSON.parse(t, ...r); }, stringify: JSON.stringify };
const ctx = { crypto: globalThis.crypto, TextEncoder, TransformStream, ReadableStream, URL, Response, Request, Headers, fetch: () => { throw new Error("不可連網"); }, console, JSON: J, caches: { default: { match: async () => null, put: async () => {} } } };
ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(src + "\nglobalThis.__K={researchKeyOk,oidcTierOf,newsZeroList};", ctx);
// 寫入端身分：假的 githubOidcOk（真的要連 GitHub 驗簽）
vm.runInContext(`githubOidcOk = async (t) => ({ "tok-full": "full", "tok-rtw": "researchtw", "tok-lim": "limited", "tok-news": "usnews" })[t] || false;`, ctx);
const W = ctx.__W, cx = { waitUntil() {} };
const call = (url, { method = "GET", token, body, h = {} } = {}, env = {}) => W.fetch(new Request("https://x.test" + url, { method, body, headers: { ...(token ? { authorization: "Bearer " + token } : {}), ...h } }), { US: kv, ...env }, cx);
const ENV = { RESEARCH_KEY: FAKE };
let doCalls = 0; const QUOTA = { idFromName: () => 1, get: () => ({ fetch: async () => { doCalls++; return new Response(JSON.stringify({ ok: true })); } }) };
let n = 0; const t = async (name, f) => { try { await f(); n++; } catch (e) { console.error("失敗：" + name + "\n", e.message); process.exitCode = 1; } };

// 假資料
const big = "x".repeat(300000);
store["research/tw/latest.json"] = JSON.stringify({ schema: 1, market: "tw", trade_date: "2026-12-18", generated_at: "2026-12-19T00:00:00Z", status: "ok", phase: "final", content_hash: "h", day_key: "research/tw/day/2026-12-18.json", class_version: "cv1", history: { first_date: "2026-11-02", last_date: "2026-12-18", months: { "2026-12": 3, "2026-11": 20, "2026-10": 22, "2026-09": 21 }, days: 66 }, recent_dates: [] });
store["research/tw/day/2026-12-18.json"] = JSON.stringify({ market: "tw", trade_date: "2026-12-18", pad: big, groups: [] });
for (const mo of ["2026-12", "2026-11", "2026-10", "2026-09"]) store[`research/tw/m/${mo}.json`] = JSON.stringify({ month: mo, records: [], pad: big });
store["research/map.json"] = JSON.stringify({ version: "mv", pad: big }); store["research/params.json"] = JSON.stringify({ completeness: { stale_days: { tw: 1 } } });
store["research/tw/members/latest.json"] = JSON.stringify({ key: "research/tw/members/v1.json" });
const groups = {}; for (let i = 0; i < 70; i++) groups["族群" + String(i).padStart(2, "0")] = ["A" + i, "B" + i];
store["research/tw/members/v1.json"] = JSON.stringify({ version: "v1", date: "2026-12-18", groups, stocks: Object.fromEntries(Object.values(groups).flat().map(c => [c, ["名稱" + c, "測試業", "TWSE"]])) });

(async () => {
  await t("沒設 RESEARCH_KEY：整組路由關閉（503），不洩漏任何內容", async () => {
    for (const u of ["/api/research/status", "/api/research/latest", "/api/research/map", "/api/research/members?m=tw"]) { const r = await call(u, { token: FAKE }); assert.strictEqual(r.status, 503, u); assert.ok(!(await r.text()).includes("trade_date")); }
  });
  await t("沒帶／帶錯／格式不對：一律同一個 401，內容相同；不回聲 Token", async () => {
    const bodies = new Set();
    for (const o of [{}, { token: "wrong-token-value-123456" }, { token: "" }, { token: FAKE.slice(0, -1) }, { token: FAKE + "x" }, { h: { authorization: "Basic " + FAKE } }]) {
      const r = await call("/api/research/latest", o, ENV); assert.strictEqual(r.status, 401); const b = await r.text(); bodies.add(b); assert.ok(!b.includes(FAKE) && !b.includes("wrong-token"));
    }
    assert.strictEqual(bodies.size, 1);
    assert.strictEqual((await call("/api/research/latest", { method: "POST" }, ENV)).status, 401);      // 沒 Token 時連方法對不對都不透露
  });
  await t("正確 Token（RESEARCH_KEY 與 RESEARCH_KEY_2 都可用）→ 200；POST → 405", async () => {
    assert.strictEqual((await call("/api/research/status", { token: FAKE }, ENV)).status, 200);
    assert.strictEqual((await call("/api/research/status", { token: FAKE2 }, { RESEARCH_KEY: FAKE, RESEARCH_KEY_2: FAKE2 })).status, 200);
    assert.strictEqual((await call("/api/research/status", { token: FAKE2 }, ENV)).status, 401);
    assert.strictEqual((await call("/api/research/status", { method: "POST", token: FAKE }, ENV)).status, 405);
    assert.strictEqual((await call("/api/research/status", { token: FAKE }, { RESEARCH_KEY: "short" })).status, 503);      // 太短的 Token 視為沒設定
  });
  await t("回應標頭：no-store、noindex、無 CORS", async () => {
    const r = await call("/api/research/status", { token: FAKE }, ENV); const h = r.headers;
    assert.strictEqual(h.get("cache-control"), "no-store"); assert.ok(/noindex/.test(h.get("x-robots-tag"))); assert.strictEqual(h.get("access-control-allow-origin"), null);
  });
  await t("status：stale 判斷用 KV 參數、缺的市場標 present:false", async () => {
    const j = await (await call("/api/research/status", { token: FAKE }, ENV)).json();
    assert.strictEqual(j.markets.tw.present, true); assert.strictEqual(j.markets.tw.stale, true); assert.strictEqual(j.markets.us.present, false); assert.strictEqual(j.markets.tw.class_version, "cv1");
  });
  await t("latest／day／history／map 不解析大檔（只解析很小的標頭）", async () => {
    maxParse = 0;
    const a = await (await call("/api/research/latest?m=tw,us", { token: FAKE }, ENV)).json();
    assert.strictEqual(a.us, null); assert.strictEqual(a.tw.header.trade_date, "2026-12-18"); assert.ok(a.tw.record.pad.length === 300000);
    await call("/api/research/day?m=tw&date=2026-12-18", { token: FAKE }, ENV); await call("/api/research/map", { token: FAKE }, ENV);
    await call("/api/research/history?m=tw&limit=3", { token: FAKE }, ENV);
    assert.ok(maxParse < 5000, "不該解析超過 5KB 的字串，實際最大 " + maxParse);
  });
  await t("history：每次最多 3 個月、依月分頁、next 指向更舊月份、from 限制起點", async () => {
    let j = await (await call("/api/research/history?m=tw&limit=99", { token: FAKE }, ENV)).json();
    assert.strictEqual(j.complete, true); assert.strictEqual(j.months.length, 3); assert.deepStrictEqual(j.months.map(x => x.month), ["2026-12", "2026-11", "2026-10"]); assert.strictEqual(j.next, "2026-09");
    j = await (await call("/api/research/history?m=tw&from=2026-10&limit=1", { token: FAKE }, ENV)).json();
    assert.deepStrictEqual(j.months.map(x => x.month), ["2026-10"]); assert.strictEqual(j.next, "2026-09");
    j = await (await call("/api/research/history?m=tw&from=2026-09", { token: FAKE }, ENV)).json(); assert.strictEqual(j.next, null);
    assert.strictEqual((await call("/api/research/history?m=tw&basis=reconstructed", { token: FAKE }, ENV)).status, 400);      // 回推暫緩
  });
  await t("參數白名單：路徑跳脫、格式不對一律 400／404，且不會讀任意鍵", async () => {
    for (const u of ["/api/research/day?m=../site&date=2026-12-18", "/api/research/day?m=tw&date=2026-1-1", "/api/research/day?m=tw&date=../../auth", "/api/research/latest?m=tw,tw", "/api/research/latest?m=xx", "/api/research/history?m=tw&from=2026-13", "/api/research/members?m=rot", "/api/research/members?m=tw&group=" + Array.from({ length: 21 }, (_, i) => "g" + i).join(",")]) {
      const r = await call(u, { token: FAKE }, ENV); assert.ok([400, 404].includes(r.status), u + " → " + r.status);
    }
    assert.strictEqual((await call("/api/research/nope", { token: FAKE }, ENV)).status, 404);
    assert.strictEqual((await call("/api/research/day?m=tw&date=2026-12-17", { token: FAKE }, ENV)).status, 404);
  });
  await t("members：族群清單分頁（每頁最多 50）、指定族群回成分股與名稱", async () => {
    let j = await (await call("/api/research/members?m=tw&limit=500", { token: FAKE }, ENV)).json();
    assert.strictEqual(j.groups.length, 50); assert.strictEqual(j.total, 70); assert.strictEqual(j.next, 50); assert.strictEqual(j.groups[0].n, 2);
    j = await (await call("/api/research/members?m=tw&offset=50", { token: FAKE }, ENV)).json(); assert.strictEqual(j.groups.length, 20); assert.strictEqual(j.next, null);
    j = await (await call("/api/research/members?m=tw&group=" + encodeURIComponent("族群01,族群02,不存在"), { token: FAKE }, ENV)).json();
    assert.deepStrictEqual(Object.keys(j.groups), ["族群01", "族群02"]); assert.strictEqual(j.stocks["A1"][0], "名稱A1");
  });
  await t("members：族群名叫 constructor／__proto__／toString 不會誤中原型，不會 500", async () => {
    for (const g of ["constructor", "__proto__", "toString", "hasOwnProperty", "valueOf"]) {
      const r = await call("/api/research/members?m=tw&group=" + g, { token: FAKE }, ENV); assert.strictEqual(r.status, 200, g); const j = await r.json(); assert.deepStrictEqual(Object.keys(j.groups), [], g);
    }
    store["research/tw/members/big.json"] = JSON.stringify({ version: "b", groups: {}, stocks: {}, pad: "y".repeat(700000) }); const old = store["research/tw/members/latest.json"];
    store["research/tw/members/latest.json"] = JSON.stringify({ key: "research/tw/members/big.json" });
    assert.strictEqual((await call("/api/research/members?m=tw", { token: FAKE }, ENV)).status, 413); store["research/tw/members/latest.json"] = old;      // 超過解析上限：拒絕而不是燒 CPU
  });
  await t("沒帶 Authorization 不呼叫 Durable Object；帶錯 Token 才限流", async () => {
    doCalls = 0; assert.strictEqual((await call("/api/research/latest", {}, { ...ENV, QUOTA })).status, 401); assert.strictEqual(doCalls, 0);
    assert.strictEqual((await call("/api/research/latest", { token: "wrong-token-value-123456" }, { ...ENV, QUOTA })).status, 401); assert.ok(doCalls >= 1);
  });
  await t("權限層純函式 oidcTierOf：用假 claims 檢查各工作流程拿到的層級（含相似檔名）", async () => {
    const T = ctx.__K.oidcTierOf, wf = f => ({ workflow_ref: `jrnobleyou-lgtm/tw-stock-pattern/.github/workflows/${f}@refs/heads/main` });
    assert.strictEqual(T(wf("update.yml")), "researchtw"); assert.strictEqual(T(wf("us.yml")), "full"); assert.strictEqual(T(wf("us_recompare.yml")), "full"); assert.strictEqual(T(wf("us_intraday.yml")), "full");
    assert.strictEqual(T(wf("us_news.yml")), "usnews"); assert.strictEqual(T(wf("news.yml")), "limited"); assert.strictEqual(T(wf("intraday.yml")), "limited");
    for (const f of ["x-update.yml", "research_update.yml", "update.yml.bak", "Update.yml", "update.yaml", "update.yml/../x.yml"]) assert.notStrictEqual(T(wf(f)), "researchtw", f);
    assert.strictEqual(T({ workflow: "update", workflow_ref: "x/y/.github/workflows/other.yml@refs/heads/main" }), "limited");         // 只靠 workflow 名稱叫 update 拿不到 researchtw
    assert.strictEqual(T({}), "limited"); assert.strictEqual(T({ workflow_ref: 123 }), "limited");
    assert.strictEqual(T({ workflow: "us", workflow_ref: "x" }), "limited");                                                           // 12/21：只靠 workflow 名稱叫 us 拿不到 full
    assert.strictEqual(T({ workflow: "us_intraday", workflow_ref: "other/repo/.github/workflows/us.yml@refs/heads/main" }), "limited");   // 別的 repo 同名檔案也不行
    assert.strictEqual(T({ workflow: "us", workflow_ref: "jrnobleyou-lgtm/tw-stock-pattern/.github/workflows/news.yml@refs/heads/main" }), "limited");
  });
  await t("新聞來源連續失敗清單 newsZeroList：只列連續 ≥3 輪的來源", async () => {
    const L = ctx.__K.newsZeroList;
    assert.strictEqual(L({ zero: { cna: 3, udn: 2, ctee: 0 } }).map(x => x.k).join(), "cna");
    assert.strictEqual(L({ zero: { cna: 5 } })[0].name, "中央社"); assert.strictEqual(L({}).length, 0); assert.strictEqual(L(null).length, 0);
  });
  await t("寫入權限層：update.yml（researchtw）只能碰 research/tw/；其他鍵、其他市場、過大內容都拒絕", async () => {
    const put = (k, tok, body = "{}") => call("/api/us-ingest?key=" + encodeURIComponent(k), { method: "PUT", token: tok, body }, ENV);
    const get = (k, tok) => call("/api/us-ingest?key=" + encodeURIComponent(k), { token: tok }, ENV);
    assert.strictEqual((await put("research/tw/day/2026-12-18.json", "tok-rtw")).status, 200);
    assert.strictEqual((await get("research/tw/latest.json", "tok-rtw")).status, 200);
    for (const k of ["research/us/day/x.json", "research/rot/x.json", "research/map.json", "site/rot.json", "site/data.js", "state/us_news.json", "meta", "research/tw/../site/x", "research/tw/a b"]) {
      const r = await put(k, "tok-rtw"); assert.ok([400, 403].includes(r.status), "PUT " + k + " → " + r.status);
    }
    for (const k of ["research/us/day/x.json", "site/rot.json", "site/data.js"]) { const r = await get(k, "tok-rtw"); assert.ok([400, 403].includes(r.status), "GET " + k + " → " + r.status); }
    assert.strictEqual((await put("research/tw/day/big.json", "tok-rtw", "x".repeat(8388609))).status, 413);
    assert.strictEqual((await put("research/tw/day/ok.json", "tok-rtw", "x".repeat(4000000))).status, 200);        // 月分片預估約 1 MB，4 MB 仍可通過
    assert.strictEqual((await put("state/targets_tw.json", "tok-rtw")).status, 200);          // update.yml 原本就有的權限（limited）不變
    assert.strictEqual((await get("state/watchlist_tw", "tok-rtw")).status, 404);              // 允許讀，只是這個假 KV 沒有這個鍵
  });
  await t("沒設 RESEARCH_KEY：上傳通道也不寫 research/（503），其他鍵不受影響", async () => {
    const put = (k, env) => call("/api/us-ingest?key=" + encodeURIComponent(k), { method: "PUT", token: "tok-rtw", body: "{}" }, env);
    const before = JSON.stringify(Object.keys(store).sort());
    assert.strictEqual((await put("research/tw/day/2026-12-19.json", {})).status, 503); assert.strictEqual((await put("research/tw/day/2026-12-19.json", { RESEARCH_KEY: "short" })).status, 503);
    assert.strictEqual(JSON.stringify(Object.keys(store).sort()), before);
    assert.strictEqual((await put("state/targets_tw.json", {})).status, 200);                  // 原有權限不受影響
  });
  await t("其他身分不受影響：limited／usnews 不能碰 research/；full 可以", async () => {
    const put = (k, tok) => call("/api/us-ingest?key=" + encodeURIComponent(k), { method: "PUT", token: tok, body: "{}" }, ENV);
    assert.strictEqual((await put("research/tw/x.json", "tok-lim")).status, 403); assert.strictEqual((await put("research/tw/x.json", "tok-news")).status, 403);
    assert.strictEqual((await put("research/us/day/2026-12-18.json", "tok-full")).status, 200);
    assert.strictEqual((await put("research/map.json", "tok-full")).status, 200);
    assert.strictEqual((await put("research/../auth", "tok-full")).status, 400);
    assert.strictEqual((await call("/api/us-ingest?key=research/tw/x.json", { method: "PUT", body: "{}" })).status, 403);   // 沒身分
  });
  await t("researchKeyOk 純函式", async () => {
    const K = ctx.__K.researchKeyOk;
    assert.ok(K("full", "PUT", "research/us/a.json") && K("researchtw", "GET", "research/tw/a.json"));
    assert.ok(!K("researchtw", "DELETE", "research/tw/a.json") && !K("limited", "GET", "research/tw/a.json") && !K("full", "PUT", "site/a") && !K("full", "PUT", "research/") && !K("full", "PUT", null));
  });
  await t("Worker 研究區段不輸出任何東西（console 或回聲 Token）", async () => {
    const a = src.indexOf("function researchKeyOk"), b = src.indexOf("async function usIngest");
    assert.ok(a > 0 && b > a); assert.ok(!/console\./.test(src.slice(a, b)), "研究區段不可有 console 輸出");
  });
  console.log(process.exitCode ? "有失敗" : `研究快照 Worker 檢查 ${n} 組通過`);
})();
