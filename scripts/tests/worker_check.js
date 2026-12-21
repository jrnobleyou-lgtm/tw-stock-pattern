// Worker 的固定檢查（11/19）：不連網，只測純函式與登入驗證。執行：node scripts/tests/worker_check.js
const fs = require("fs"), vm = require("vm"), path = require("path"), assert = require("assert");
const src = fs.readFileSync(path.join(__dirname, "..", "..", "site", "worker.js"), "utf8").replace("export class Quota", "class Quota").replace("export default", "globalThis.__W =");
const ctx = { crypto: globalThis.crypto, TextEncoder, URL, Response, Request, fetch: () => { throw new Error("不可連網"); }, console };
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(src + "\nglobalThis.__F={misBatch,misBlocked,misOk,holdQuotesMis,intradayYoung,usMidDue,usMidText,misChannel,txPick,sliceArr,joinBars,jobsAt,usAuthed,hmac,autoRecmp,recmpDirtySweep,favRoute,usNewsRptHtml,wdLag,quoteAllow};", ctx);
const F = ctx.__F;
let n = 0; const t = (name, f) => Promise.resolve().then(f).then(() => { n++; }, e => { console.error("失敗：" + name + "\n", e.message); process.exitCode = 1; });

(async () => {
  await t("資料落後平日數（12/10 警示用）", () => {
    assert.strictEqual(F.wdLag("2026-12-09", "2026-12-09"), 0);
    assert.strictEqual(F.wdLag("2026-12-09", "2026-12-10"), 1);
    assert.strictEqual(F.wdLag("2026-12-11", "2026-12-14"), 1);      // 週五→下週一：只差一個平日
    assert.strictEqual(F.wdLag("2026-12-10", "2026-12-14"), 2);
    assert.strictEqual(F.wdLag("2026-12-12", "2026-12-13"), 0);      // 週末不算
    assert.strictEqual(F.wdLag("壞掉", "2026-12-13"), 0);
  });
  await t("報價限流：沒有 Durable Object 時放行", async () => {
    assert.strictEqual(await F.quoteAllow({}, new Request("https://x.test/api/quote?s=AAA")), true);
    assert.strictEqual(await F.quoteAllow({ QUOTA: { idFromName: () => 1, get: () => ({ fetch: async () => new Response(JSON.stringify({ ok: false })) }) } }, new Request("https://x.test/")), false);
    assert.strictEqual(await F.quoteAllow({ QUOTA: { idFromName: () => 1, get: () => ({ fetch: async () => { throw new Error("DO 壞了"); } }) } }, new Request("https://x.test/")), true);
  });
  await t("看門狗：循環開始不到 40 分鐘不重啟", async () => {
    const mk = runs => F.intradayYoung({ GH_TOKEN: "x" });
    const orig = ctx.fetch, run = age => { ctx.fetch = async () => ({ json: async () => ({ workflow_runs: age == null ? [] : [{ created_at: new Date(Date.now() - age * 60000).toISOString() }] }) }); return F.intradayYoung({ GH_TOKEN: "x" }); };
    assert.strictEqual(await run(20), true); assert.strictEqual(await run(60), false); assert.strictEqual(await run(null), false);
    ctx.fetch = orig;
  });
  await t("美股午間提醒時間（美東 13:00；提早收盤改收盤前 2 小時）", () => {
    assert.strictEqual(F.usMidDue(779, 960), false);
    assert.strictEqual(F.usMidDue(780, 960), true);
    assert.strictEqual(F.usMidDue(819, 960), true);
    assert.strictEqual(F.usMidDue(820, 960), false);
    assert.strictEqual(F.usMidDue(660, 780), true);          // 13:00 提早收盤 → 11:00
    assert.strictEqual(F.usMidDue(780, 780), false);
    assert.strictEqual(F.usMidDue(780, 0), true);            // 查不到收盤時間 → 預設 13:00
  });
  await t("美股午間提醒文字（假資料）", () => {
    const tx = F.usMidText([{ code: "AAA", name: "甲", sh: 1, cost: 100 }], { AAA: { c: 100, prev: 100, t: 1 } }, ["🔥【強勢族群】", "x"]);
    assert.ok(tx.includes("美股午間提醒") && tx.includes("🔥【強勢族群】") && tx.includes("嫣紫"));
  });
  await t("證交所頻道", () => {
    assert.strictEqual(F.misChannel("^TWII"), "tse_t00.tw");
    assert.strictEqual(F.misChannel("^TWOII"), "otc_o00.tw");
    assert.strictEqual(F.misChannel("2330.TW"), "tse_2330.tw");
    assert.strictEqual(F.misChannel("6488.TWO"), "otc_6488.tw");
    assert.strictEqual(F.misChannel("00981A.TW"), "tse_00981A.tw");
    assert.strictEqual(F.misChannel("AAPL"), null);
  });
  await t("台指期挑近月", () => {
    const r = F.txPick([{ SymbolID: "TXF-S", CLastPrice: "100" }, { SymbolID: "TXFK6-F", CLastPrice: "38,x", CRefPrice: "200" }, { SymbolID: "TXFL6-F", CLastPrice: "300" }]);
    assert.strictEqual(r.fut.id, "TXFK6-F"); assert.strictEqual(r.spot.id, "TXF-S"); assert.strictEqual(r.fut.c, 38);
    assert.strictEqual(JSON.stringify(F.txPick(null)), '{"fut":null,"spot":null}');   // vm 內外的物件不同源，用字串比
  });
  await t("美股 K 線切包與接包", () => {
    const txt = '{"AAPL":[[1,2],[3,[4]]],"ARM":[[9]]}';
    assert.strictEqual(F.sliceArr(txt, "AAPL"), "[[1,2],[3,[4]]]");
    assert.strictEqual(F.sliceArr(txt, "ARM"), "[[9]]");
    assert.strictEqual(F.sliceArr(txt, "NVDA"), null);
    assert.strictEqual(F.joinBars("[[1]]", "[[2]]"), "[[1],[2]]");
    assert.strictEqual(F.joinBars("[]", "[[2]]"), "[[2]]");
    assert.strictEqual(F.joinBars("[[1]]", null), "[[1]]");
  });
  await t("美股新聞判斷日報（只有數字）", () => {
    const d = { ai: { ok: true }, judge_err: "", daily: { "2026-12-04": { runs: 40, articles: 120, withStock: 90, up: 10, flat: 60, down: 20, busy: 3, quota: 0, api: { "gemini-3.5-flash-lite": { calls: 30, ok: 27, busy: 3, quota: 0, bad: 0, gone: 0, secs: 54 } }, dirby: { "Gemini gemini-3.5-flash-lite": { up: 10, flat: 60, down: 20 } } }, "2026-12-03": { articles: 100, withStock: 80 } } };
    const h = F.usNewsRptHtml(d, Date.parse("2026-12-05T06:00:00Z"));
    assert.ok(h.includes("美股新聞判斷日報（12-04）") && h.includes("<b>120</b> 篇（+20）") && h.includes("10／60／20") && h.includes("90%") && h.includes("✅"));
    assert.ok(F.usNewsRptHtml({}, Date.parse("2026-12-05T06:00:00Z")).includes("還沒有 12-04 的紀錄"));
    assert.ok(F.usNewsRptHtml({ ai: { ok: false, err: "額度" }, daily: d.daily }, Date.parse("2026-12-05T06:00:00Z")).includes("⚠️ 額度"));
  });
  await t("排程時間（UTC → 台灣）", () => {
    const J = s => F.jobsAt(new Date(s)).filter(x => x !== "txlive.yml").sort().join(",");   // txlive.yml（電金強弱即時補棒，每 10 分鐘）另有 test_txlive.py 檢查，這裡排除以免每個時間點都要列
    assert.strictEqual(J("2026-11-16T00:50:00Z"), "intraday.yml");                    // 週一台灣 08:50
    assert.strictEqual(J("2026-11-16T07:10:00Z"), "update.yml,us_news.yml");                      // 週一台灣 15:10 上櫃收盤
    assert.strictEqual(J("2026-11-16T22:00:00Z"), "news.yml,update.yml");             // 週二台灣 06:00 上市收盤＋新聞
    assert.strictEqual(J("2026-11-17T00:10:00Z"), "us.yml,us_news.yml");                          // 週二台灣 08:10 美股
    assert.ok(F.jobsAt(new Date("2026-11-16T03:40:00Z")).includes("us_news.yml"));     // 12/4 美股新聞：每小時 :10、:40（Worker 每 10 分才醒一次，:15 永遠對不上）
    assert.ok(!F.jobsAt(new Date("2026-11-16T03:20:00Z")).includes("us_news.yml"));
    assert.ok(!F.jobsAt(new Date("2026-11-15T00:10:00Z")).includes("us.yml"));        // 週日（UTC）不跑美股
    assert.ok(F.jobsAt(new Date("2026-11-14T21:00:00Z")).includes("weekly-adjust.yml")); // 台灣週日 05:00
    assert.ok(!F.jobsAt(new Date("2026-11-16T00:20:00Z")).includes("intraday.yml"));
    assert.ok(F.jobsAt(new Date("2026-11-16T02:00:00Z")).includes("news.yml"));       // 平日每 30 分
    assert.ok(!F.jobsAt(new Date("2026-11-14T02:30:00Z")).includes("news.yml"));      // 週末只有整點
    assert.ok(F.jobsAt(new Date("2026-11-14T02:00:00Z")).includes("news.yml"));
    assert.ok(F.jobsAt(new Date("2026-11-16T17:00:00Z")).includes("news.yml"));       // 台灣 01:00 夜間補一輪
    assert.ok(F.jobsAt(new Date("2026-11-16T19:30:00Z")).includes("news.yml"));       // 台灣 03:30
    assert.ok(!F.jobsAt(new Date("2026-11-16T18:00:00Z")).includes("news.yml"));      // 其他夜間時段不跑
    assert.ok(F.jobsAt(new Date("2026-11-16T11:00:00Z")).includes("summary.yml"));    // 平日台灣 19:00 個股 AI 摘要
    assert.ok(!F.jobsAt(new Date("2026-11-14T11:00:00Z")).includes("summary.yml"));   // 週末不做
  });
  await t("登入驗證", async () => {
    const hash = "ab".repeat(32), exp = String(Date.now() + 3600e3), sig = await F.hmac(hash, exp);
    const env = a => ({ US: { get: async () => a } });
    const req = c => ({ headers: { get: k => (k === "cookie" ? c : "") } });
    assert.strictEqual(await F.usAuthed(req(`us_auth=${exp}.${sig}`), env({ hash })), true);
    assert.strictEqual(await F.usAuthed(req(`x=1; us_auth=${exp}.${sig}`), env({ hash })), true);
    assert.strictEqual(await F.usAuthed(req(`us_auth=${exp}.${sig}`), env(null)), false);            // 沒設密碼
    assert.strictEqual(await F.usAuthed(req(`us_auth=${exp}.${"0".repeat(64)}`), env({ hash })), false); // 簽章錯
    assert.strictEqual(await F.usAuthed(req(`us_auth=${exp}.${sig}`), env({ hash: "cd".repeat(32) })), false); // 改密碼後舊登入失效
    const old = String(Date.now() - 1000);
    assert.strictEqual(await F.usAuthed(req(`us_auth=${old}.${await F.hmac(hash, old)}`), env({ hash })), false); // 過期
    assert.strictEqual(await F.usAuthed(req(""), env({ hash })), false);
  });
  await t("畫線變動自動重算：送出、連續修改合併、排程補送", async () => {
    const kv = new Map(), calls = [];
    const env = { GH_TOKEN: "x", US: { get: async (k, ty) => { const v = kv.get(k); return v == null ? null : (ty === "json" ? JSON.parse(v) : v) }, put: async (k, v) => { kv.set(k, v) }, delete: async k => { kv.delete(k) } } };
    ctx.fetch = async (url) => { calls.push(String(url)); return { status: 204 } };
    await F.autoRecmp(env, "TW");                       // 第一次：立刻送出 recompare.yml
    assert.strictEqual(calls.length, 1); assert.ok(calls[0].includes("recompare.yml")); assert.ok(!kv.has("recmp/dirty/TW"));
    await F.autoRecmp(env, "TW");                       // 3 分鐘內再改：不重送，記下待重算
    assert.strictEqual(calls.length, 1); assert.ok(kv.has("recmp/dirty/TW"));
    await F.recmpDirtySweep(env);                       // 排程：還沒過 1 分鐘＋冷卻中，不送
    assert.strictEqual(calls.length, 1);
    kv.set("recmp/dirty/TW", String(Date.now() - 200000)); kv.set("recmp/TWd", JSON.stringify({ at: Date.now() - 400000 }));
    await F.recmpDirtySweep(env);                       // 過了冷卻：補送一次並清掉標記
    assert.strictEqual(calls.length, 2); assert.ok(!kv.has("recmp/dirty/TW"));
    await F.autoRecmp(env, "US"); assert.ok(calls[2].includes("us_recompare.yml"));
    ctx.fetch = () => { throw new Error("不可連網") };
  });
  await t("我的自選：登入才能存取；台股第一次用關注清單當起點", async () => {
    const store = { auth: { hash: "h1" }, "state/watchlist_tw": "2330,台積電\n2454,\n\nabc,x\n2330,重複" };
    const env = { US: { get: async (k, ty) => (k in store ? (ty === "json" ? store[k] : typeof store[k] === "string" ? store[k] : JSON.stringify(store[k])) : null), put: async (k, v) => { store[k] = v; } } };
    const exp = String(Date.now() + 1e6), cookie = `us_auth=${exp}.${await F.hmac("h1", exp)}`;
    const mk = (method, qs, body, ck) => new Request("https://x/api/fav?" + qs, { method, body, headers: ck ? { cookie: ck } : {} });
    assert.strictEqual((await F.favRoute(mk("GET", "m=TW"), env, new URL("https://x/api/fav?m=TW"))).status, 403);
    const g = await (await F.favRoute(mk("GET", "m=TW", null, cookie), env, new URL("https://x/api/fav?m=TW"))).json();
    assert.strictEqual(JSON.stringify(g), JSON.stringify({ list: ["2330", "2454"], seeded: true }));
    const p = await F.favRoute(mk("PUT", "m=TW", JSON.stringify(["2330", "3037", "2330"]), cookie), env, new URL("https://x/api/fav?m=TW"));
    assert.strictEqual(p.status, 200); assert.strictEqual(store["fav/TW"], '["2330","3037"]');
    const bad = await F.favRoute(mk("PUT", "m=TW", JSON.stringify(["<x>"]), cookie), env, new URL("https://x/api/fav?m=TW"));
    assert.strictEqual(bad.status, 400);
    const us = await (await F.favRoute(mk("GET", "m=US", null, cookie), env, new URL("https://x/api/fav?m=US"))).json();
    assert.strictEqual(JSON.stringify(us), JSON.stringify({ list: [], seeded: false }));   // 美股沒有關注清單，從空的開始
  });
  await t("證交所熔斷（12/21）：被擋就停打，不重試、不重抓首頁；恢復後清除", async () => {
    ctx.setTimeout = setTimeout; ctx.AbortSignal = AbortSignal;
    const orig = ctx.fetch, calls = []; let mode = "block";
    ctx.fetch = async (url) => { calls.push(String(url)); if (mode === "block") return new Response("因為安全性考量", { status: 502 }); if (String(url).includes("index.jsp")) return new Response("", { status: 200 }); return new Response(JSON.stringify({ msgArray: [{ c: "2330", ex: "tse", z: "1", o: "1", h: "1", l: "1", y: "1", v: "1", tv: "1", d: "20261221", t: "09:00:00", b: "", a: "" }] }), { status: 200 }); };
    F.misOk();
    assert.strictEqual(await F.misBatch("tse_2330.tw"), null);
    assert.strictEqual(F.misBlocked(), true);
    assert.strictEqual(calls.length, 1, "被擋第一次只能打 1 次上游（不重試）：" + calls.length);
    assert.strictEqual(await F.misBatch("tse_2330.tw"), null);
    assert.strictEqual(Object.keys(await F.holdQuotesMis([{ ex: "tse", code: "2330" }])).length, 0);
    assert.strictEqual(calls.length, 1, "熔斷期間不可再打上游：" + calls.length);
    F.misOk(); mode = "ok";
    const r = await F.misBatch("tse_2330.tw");
    assert.ok(r && r.length === 1 && F.misBlocked() === false);
    ctx.fetch = orig;
  });
  console.log(process.exitCode ? "有失敗" : `Worker 固定檢查 ${n} 組通過`);
})();
