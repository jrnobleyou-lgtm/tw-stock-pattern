// 登入版即時價收集器：用假時鐘把整個交易日快轉跑一遍（假資料，不連網）。執行：node scripts/tests/live_check.js [第幾份/共幾份]
const fs = require("fs"), vm = require("vm"), path = require("path"), assert = require("assert"), nodeCrypto = globalThis.crypto;
const src = fs.readFileSync(path.join(__dirname, "../../site/worker.js"), "utf8").replace("export class Quota", "class Quota").replace("export default", "globalThis.__W =")
  + "\nglobalThis.__F={Quota,LV,lvTick,lvRow,lvIxRow,lvPick,lvSize,lvMerge,lvStock,lvSymX,holdQuotesLv,holdQuotes,lvAlert,pubTick,pubTrim,pubPick,hmac,setBot:f=>{botData=f}};";
const tw = (day, hm) => Date.parse(`${day}T${hm}:00+08:00`), MON = "2026-12-28", FRI = "2026-12-25", LIVE = "https://live.local/q?x=", ALT = "https://alt.local/c/", IX = "https://alt.local/ix", FUT = "https://alt.local/fut";
const CODES = Array.from({ length: 900 }, (_, i) => (i % 3 ? "t" : "o") + (1101 + i));

function world(opt = {}) {                                         // 一個假的世界：時鐘、來源、KV、收集器
  const w = { now: opt.start, calls: [], alt: 0, kv: new Map([["auth", { hash: "h1" }], ["fav/TW", JSON.stringify(["1900", "1103"])]]), kvPut: [], cache: new Map(), mode: opt.mode || (() => ({ ms: 500 })), day: opt.day || MON, busy: 0, maxBusy: 0, price: 100, alarm: null, dq: opt.dq };
  class FD extends Date { constructor(...a) { if (a.length) super(...a); else super(w.now); } static now() { return w.now; } }
  const store = new Map(), rows = r => ({ toArray: () => r, rowsWritten: 0 });
  const sql = { exec: (q, ...a) => { if (/^SELECT v FROM cache/.test(q)) return rows(store.has(a[0]) ? [{ v: store.get(a[0]) }] : []); if (/^INSERT OR REPLACE INTO cache/.test(q)) store.set(a[0], a[1]); return rows([]); } };
  const row = ch => {
    const c = ch.split("_")[1].split(".")[0], ix = c === "t00" || c === "o00", d = w.day.replace(/-/g, ""), t = new Date(w.now + 8 * 3600e3).toISOString().slice(11, 19), p = String(w.price);
    return { c, ex: ch.slice(0, 3), d, t, tlong: String(w.now), z: p, y: "100", o: "99", h: "101", l: "98", v: "1234", u: "110", w: "90", b: p + "_", a: p + "_", ...(ix ? { m: "100000" } : {}) };
  };
  const ctx = { console, Response, Request, Headers, URL, URLSearchParams, TextEncoder, TextDecoder, crypto: nodeCrypto, atob, btoa, Date: FD, AbortSignal: { timeout: ms => ms },
    caches: { default: { match: async r => { const x = w.cache.get(r.url); return x ? x.clone() : undefined; }, put: async (r, v) => { w.cache.set(r.url, v); } } },
    setTimeout: (f, ms) => { w.now += ms; Promise.resolve().then(f); }, clearTimeout() {},
    fetch: async (u, o = {}) => {
      u = String(u);
      if (u.startsWith(ALT)) { w.alt++; return new Response(JSON.stringify({ chart: { result: [{ timestamp: [Math.floor(w.now / 1000) - 1200], meta: { regularMarketPrice: 95, regularMarketTime: Math.floor(w.now / 1000) - 1200, regularMarketDayHigh: 96, regularMarketDayLow: 94, regularMarketVolume: 5000000, chartPreviousClose: 97 }, indicators: { quote: [{ open: [94.5], high: [96], low: [94], close: [95], volume: [5000] }] } }] } })); }
      if (u.startsWith(FUT)) { const p = { raw: Math.floor(w.txt() / 1000) - 1e9 }; return new Response(JSON.stringify(["WTX&", "WTX00"].map(symbol => ({ symbol, symbolName: "台指期", regularMarketTime: new Date(w.txt()).toISOString(), price: p, regularMarketOpen: p, regularMarketDayHigh: p, regularMarketDayLow: p, regularMarketPreviousClose: p })))); }
      if (u.startsWith(IX)) { w.alt++; return new Response(JSON.stringify([{ symbol: "^TWII", price: { raw: w.ixp ? String(w.ixp()) : "28000" }, regularMarketOpen: { raw: "27900" }, regularMarketTime: new Date(w.ixt ? w.ixt() : w.now - 60000).toISOString(), regularMarketPreviousClose: { raw: "27800" }, regularMarketDayHigh: { raw: "28100" }, regularMarketDayLow: { raw: "27850" }, amtM: "456789" }])); }
      if (!u.startsWith(LIVE)) throw new Error("不該連到這裡：" + u);
      const chs = u.slice(LIVE.length).split("&")[0].split("%7C"), n = chs.length, m = w.mode(n, w), at = w.now; w.calls.push({ at, n, chs }); w.busy++; w.maxBusy = Math.max(w.maxBusy, w.busy);
      const to = o.signal || 1e9; w.now += Math.min(m.ms, to); w.busy--;
      if (m.ms >= to) throw new Error("timeout");
      if (m.status) return new Response(m.body || "x", { status: m.status });
      if (m.body) return new Response(m.body);
      return new Response(JSON.stringify({ msgArray: chs.map(row) }));
    } };
  ctx.globalThis = ctx; vm.createContext(ctx); vm.runInContext(src, ctx);
  const F = ctx.__F, storage = { sql, setAlarm: async t => { w.alarm = t; } };
  w.mk = () => { w.obj = new F.Quota({ storage }, w.env); };
  w.env = { LIVE_CFG: JSON.stringify({ u: LIVE, h: {}, ix: IX, ixa: "amtM" }), SRC_CHART: ALT, ASSETS: { fetch: async () => new Response(JSON.stringify({ d: FRI, n: 880, l: CODES.join(",") })) },
    US: { get: async (k, t) => { const v = w.kv.get(k); return v == null ? null : t === "json" && typeof v === "string" ? JSON.parse(v) : v; }, put: async (k, v) => { w.kvPut.push(k); w.kv.set(k, v); }, delete: async k => { w.kv.delete(k); } },
    QUOTA: { idFromName: n => n, get: n => ({ fetch: async (u, o) => (n === "live" ? w.obj.fetch(new Request(u, o)) : new Response('{"ok":true}')) }) } };
  if (opt.cfg === false) delete w.env.LIVE_CFG;
  w.mk(); w.F = F; w.W = ctx.__W;
  w.run = async to => {                                            // 每分鐘叫一次 lvTick，中間照鬧鐘時間執行收集器
    let next = Math.ceil(w.now / 60000) * 60000;
    while (true) {
      const al = w.alarm != null ? w.alarm : Infinity; if (Math.min(al, next) >= to) { w.now = Math.max(w.now, to); return; }
      if (al <= next) { w.alarm = null; w.now = Math.max(w.now, al); await w.obj.alarm(); }
      else { w.now = Math.max(w.now, next); const m = next; next += 60000; await F.lvTick(w.env, m); }
    }
  };
  w.op = b => w.obj.lvOp(b, w.now);
  w.get = async (p, cookie) => { const ps = [], r = await w.W.fetch(new Request("https://x.test" + p, { headers: cookie ? { cookie } : {} }), w.env, { waitUntil: x => ps.push(x) }); await Promise.all(ps); return r; };
  w.login = async () => { const exp = String(w.now + 9e8); return `us_auth=${exp}.${await F.hmac("h1", exp)}`; };
  return w;
}
const hm = ms => new Date(ms + 8 * 3600e3).toISOString().slice(11, 16), stat = w => w.obj.lv.s;
let n = 0, seq = 0; const [part, parts] = (process.argv[2] || "0/1").split("/").map(Number);                  // 「1/4」＝只跑第 1 份（分 4 份同時跑比較快）
const t = async (name, f) => { if (seq++ % parts !== part) return; try { await f(); n++; } catch (e) { console.error("失敗：" + name + "\n", e.stack.split("\n").slice(0, 4).join("\n")); process.exitCode = 1; } };

(async () => {
  await t("正常的一天：09:00 才開始、一次只問一批、間隔至少 4 秒、收盤後全部更新一遍就停", async () => {
    const w = world({ start: tw(MON, "08:30") }); await w.run(tw(MON, "23:00"));
    const c = w.calls, S = stat(w);
    assert.ok(hm(c[0].at) === "09:00", "第一次 " + hm(c[0].at)); assert.ok(c[c.length - 1].at < tw(MON, "13:40"), "最後一次 " + hm(c[c.length - 1].at));
    assert.strictEqual(w.maxBusy, 1); for (let i = 1; i < c.length; i++) assert.ok(c[i].at - c[i - 1].at >= 4000, "間隔 " + (c[i].at - c[i - 1].at));
    assert.ok(Math.max(...c.map(x => x.n)) <= 42, "一批最多 40 檔＋大盤"); assert.strictEqual(S.fin, 1); assert.strictEqual(S.ng, 0); assert.ok(S.pass > 0 && S.pass < 180, "一輪 " + S.pass + " 秒");
    assert.ok(CODES.slice(0, 880).every(x => w.obj.lv.q[x.slice(1)][7] >= tw(MON, "13:34") / 1000), "收盤後每檔都要更新過");
    assert.ok(w.kvPut.length <= 6, "KV 寫入 " + w.kvPut.length);
    const k = c.length; await w.run(tw("2026-12-29", "08:59")); assert.strictEqual(w.calls.length, k, "隔天開盤前不可以問"); await w.run(tw("2026-12-29", "09:03")); assert.ok(w.calls.length > k, "隔天照常開始");
  });
  await t("我的自選在兩輪之間會更早輪到", async () => {
    const w = world({ start: tw(MON, "08:59") }); await w.run(tw(MON, "09:30"));
    const cnt = x => w.calls.filter(c => c.chs.some(y => y.includes("_" + x + "."))).length; assert.ok(cnt("1103") > cnt("1500") * 1.4, `自選 ${cnt("1103")} 次、一般 ${cnt("1500")} 次`);
  });
  await t("來源變慢：一批檔數自己變小，仍然拿得到資料", async () => {
    const w = world({ start: tw(MON, "08:59"), mode: k => ({ ms: 400 * k }) }); await w.run(tw(MON, "11:00"));
    const S = stat(w), last = w.calls.slice(-40); assert.ok(last.every(c => c.n <= 26), "檔數 " + last.map(c => c.n)); assert.ok(S.ok / (S.ok + S.ng) > 0.85, `成功 ${S.ok}、失敗 ${S.ng}`); assert.strictEqual(w.maxBusy, 1);
  });
  await t("來源整天沒回應：每失敗 15 次休息 3 分鐘，畫面拿不到即時價就回 null", async () => {
    const w = world({ start: tw(MON, "08:59"), mode: () => ({ ms: 99999 }) }); await w.run(tw(MON, "14:30"));
    const S = stat(w); assert.strictEqual(S.ok, 0); assert.ok(w.calls.length <= 860, "次數 " + w.calls.length); assert.ok(w.calls[w.calls.length - 1].at < tw(MON, "13:50")); assert.strictEqual(S.wall, 0); assert.strictEqual(S.hol, 0, "沒回應不可以當成休市");
  });
  for (const [name, m] of [["403", { ms: 50, status: 403 }], ["429", { ms: 50, status: 429 }], ["安全性頁", { ms: 50, body: "<html>因為安全性考量" }]])
    await t(`對方拒絕（${name}）：停 15 分鐘，第三次停到隔天；休息中不可用別的方法再問`, async () => {
      const w = world({ start: tw(MON, "08:59"), mode: () => m }); await w.run(tw(MON, "09:10"));
      assert.strictEqual(w.calls.length, 1);
      assert.strictEqual((await w.op({ op: "lvOne", s: "1103.TW" })).q, null); assert.strictEqual((await w.op({ op: "lvOne", s: "^TWII" })).q, null); await w.op({ op: "lvMany", x: ["t1103"] });
      assert.strictEqual(w.calls.length, 1, "休息中又問了");
      await w.run(tw(MON, "14:00")); assert.strictEqual(w.calls.length, 3); assert.ok(w.calls[1].at - w.calls[0].at >= 900000 && w.calls[2].at - w.calls[1].at >= 900000);
      w.mode = () => ({ ms: 500 }); await w.run(tw("2026-12-29", "09:05")); assert.ok(w.calls.length > 20, "隔天要恢復"); assert.ok(w.calls[3].at >= tw("2026-12-29", "09:00"));
    });
  await t("同時送出的幾個一起被拒絕：只算一次，15 分鐘後照常恢復", async () => {
    const w = world({ start: tw(MON, "08:59") }); await w.run(tw(MON, "10:00")); w.now += 60000; w.mode = () => ({ ms: 50, status: 403 }); const k = w.calls.length;
    await Promise.all([w.op({ op: "lvOne", s: "1102.TW" }), w.op({ op: "lvOne", s: "1105.TW" }), w.op({ op: "lvOne", s: "^TWII" }), w.op({ op: "lvOne", s: "^TWOII" }), w.op({ op: "lvMany", x: ["t1103"] })]);
    assert.strictEqual(w.calls.length - k, 4, "加權和櫃買同時問要併成一次：" + (w.calls.length - k)); assert.strictEqual(stat(w).wall, 1); w.mode = () => ({ ms: 500 }); await w.run(w.now + 17 * 60000); assert.ok(w.calls.length > k + 10, "要恢復");
  });
  await t("快照附涵蓋率：開盤頭幾分鐘低、一輪跑完接近 100%", async () => {
    const w = world({ start: tw(MON, "08:59"), mode: k => ({ ms: 200 * k }) }); const g = async () => JSON.parse((await w.op({ op: "lvGet" })).v).c; await w.run(tw(MON, "09:01")); const a = await g(); await w.run(tw(MON, "09:06")); const b = await g(); assert.ok(a > 0 && a < 0.8 && b >= 0.99, a + " " + b);
  });
  await t("持股：叫不動收集器時不自己去問來源", async () => {
    const w = world({ start: tw(MON, "10:00") }); w.env.QUOTA = { idFromName: x => x, get: () => ({ fetch: async () => { throw new Error("DO 掛了"); } }) }; for (let i = 0; i < 5; i++) assert.strictEqual(Object.keys(await w.F.holdQuotesLv([{ ex: "tse", code: "1102" }], w.env)).length, 0); assert.strictEqual(w.calls.length, 0);
  });
  await t("沒設定機密：加權指數改用走勢圖來源（標延遲），櫃買沒有備用", async () => {
    const w = world({ start: tw(MON, "10:30"), cfg: false }), g = s => w.get("/api/quote?s=" + s); let r = await g("%5ETWII"); assert.strictEqual(r.status, 200); const q = await r.json(); assert.ok(q.c > 0 && q.delay === 20 && q.hms, JSON.stringify(q)); r = await g("%5ETWOII"); assert.strictEqual(r.status, 502);
  });
  await t("中途被拒絕：持股提醒不可拿到暫停前的舊價", async () => {
    const w = world({ start: tw(MON, "08:59") }); await w.run(tw(MON, "10:00")); w.mode = () => ({ ms: 50, status: 403 }); await w.run(tw(MON, "10:10"));
    assert.strictEqual(Object.keys((await w.op({ op: "lvMany", x: ["t1102"] })).q).length, 0); assert.strictEqual((await w.op({ op: "lvOne", s: "1102.TW" })).q, null);
    const s = await w.op({ op: "lvStat" }); assert.ok(s.rest && !s.on);
  });
  await t("平日休市：09:25 後確認沒有今天的資料就停，不套昨天的價", async () => {
    const w = world({ start: tw(MON, "08:59"), day: FRI }); await w.run(tw(MON, "14:00"));
    assert.strictEqual(stat(w).hol, 1); assert.ok(w.calls[w.calls.length - 1].at < tw(MON, "09:27"), hm(w.calls[w.calls.length - 1].at)); assert.strictEqual((await w.op({ op: "lvOne", s: "1102.TW" })).q, null);
    assert.strictEqual(JSON.parse((await w.op({ op: "lvGet" })).v).d, FRI);
  });
  await t("週末、沒設定機密：完全不動", async () => {
    let w = world({ start: tw("2026-12-26", "08:59") }); await w.run(tw("2026-12-26", "14:00")); assert.strictEqual(w.calls.length, 0);
    w = world({ start: tw(MON, "08:59"), cfg: false }); await w.run(tw(MON, "14:00")); assert.strictEqual(w.calls.length, 0);
    const r = await (await w.get("/api/quote?s=1102.TW", await w.login())).json(); assert.strictEqual(r.delay, 20, "沒設定就算登入也是備援");
  });
  await t("機器重開（記憶體清空）：從存檔接著做", async () => {
    const w = world({ start: tw(MON, "08:59") }); await w.run(tw(MON, "10:00")); w.mk(); w.alarm = null; await w.run(tw(MON, "10:03"));
    assert.ok(w.calls[w.calls.length - 1].at > tw(MON, "10:02")); assert.ok(Object.keys(w.obj.lv.q).length >= 880);
  });
  await t("維護用試跑：晚上也能跑一輪，跑完自己停，成績寫進 KV", async () => {
    const w = world({ start: tw(FRI, "20:01"), day: FRI }); await w.run(tw(FRI, "20:30")); assert.strictEqual(w.calls.length, 0);
    w.kv.set("live/test", "a1"); await w.run(tw(FRI, "21:30")); const r = JSON.parse(w.kv.get("live/result")); assert.ok(r.ok > 10 && r.ng === 0 && r.have >= 880, JSON.stringify(r));
    const k = w.calls.length; assert.ok(w.calls[k - 1].at - w.calls[0].at < 480000); await w.run(tw(FRI, "23:30")); assert.strictEqual(w.calls.length, k, "同一個字串只跑一次");
  });
  await t("訪客拿不到即時價：/api/live 擋掉、/api/quote 一律備援；登入的回應不進共用快取", async () => {
    const w = world({ start: tw(MON, "08:59") }); await w.run(tw(MON, "10:00")); const ck = await w.login();
    for (const c of [null, "adm=1", "us_auth=1.2"]) { const r = await w.get("/api/live", c); assert.strictEqual(r.status, 401); assert.strictEqual(await r.text(), "{}"); }
    let r = await w.get("/api/live", ck); assert.strictEqual(r.status, 200); assert.ok(/no-store/.test(r.headers.get("cache-control"))); const j = await r.json(); assert.ok(j.d === MON && j.on === 1 && Object.keys(j.q).length >= 880 && j.q["1102"][0] === 100);
    r = await w.get("/api/quote?s=1102.TW", ck); assert.ok(/no-store/.test(r.headers.get("cache-control"))); let q = await r.json(); assert.strictEqual(q.c, 100); assert.strictEqual(q.delay, 0); assert.strictEqual(q.prev, 100);
    assert.strictEqual(w.cache.size, 0, "登入版不可寫快取");
    q = await (await w.get("/api/quote?s=1102.TW")).json(); assert.strictEqual(q.c, 95); assert.strictEqual(q.delay, 20); assert.strictEqual(q.prev, null);
    q = await (await w.get("/api/quote?s=1102.TW", ck)).json(); assert.strictEqual(q.c, 100, "訪客的快取不可蓋掉登入版");
    q = await (await w.get("/api/quote?s=1102.TW")).json(); assert.strictEqual(q.c, 95); assert.strictEqual(w.alt, 1, "訪客第二次走快取");
    q = await (await w.get("/api/quote?s=%5ETWII", ck)).json(); assert.strictEqual(q.c, 100); assert.strictEqual((await w.get("/api/quote?s=%5ETWII")).status, 502, "還沒有滿 20 分鐘的大盤：訪客拿不到，也不可改給即時的");
  });
  await t("訪客的大盤、台指期一律晚 20 分；登入照舊即時；收盤滿 20 分鐘給收盤價", async () => {
    const w = world({ start: tw(MON, "08:58") }), FRI1330 = tw(FRI, "13:30"), op = tw(MON, "09:00"), cl = tw(MON, "13:30"), txo = tw(MON, "08:45"), txc = tw(MON, "13:45"), nt = tw(MON, "15:00");
    const px = ms => Math.floor(ms / 1000) - 1e9;                      // 價格直接用成交時間代替，才驗得出拿到哪一刻的
    w.ixt = () => (w.now < op ? FRI1330 : Math.min(w.now - 5000, cl)); w.ixp = () => px(w.ixt()); w.txt = () => (w.now < txo ? tw(MON, "05:00") : w.now >= nt ? w.now - 3000 : Math.min(w.now - 3000, txc)); w.env.SRC_FUT = FUT;
    const step = async to => { while (w.now < tw(MON, to)) { await w.F.pubTick(w.env, w.now); w.now += 60000; } }, ix = async () => { w.cache.clear(); const r = await w.get("/api/quote?s=%5ETWII"); return r.status === 200 ? r.json() : null; }, tx = async () => { w.cache.clear(); const r = await w.get("/api/tx"); return r.status === 200 ? r.json() : null; };
    let q = await ix(); assert.strictEqual(q.date, FRI, "開盤前給上一個交易日的收盤"); await step("09:10"); q = await ix(); assert.ok(!q || q.date === FRI, "開盤 20 分鐘內不可看到今天的");
    let seen = 0, late = 0;
    for (const hm of ["09:25", "10:00", "11:37", "13:20", "13:32", "13:45"]) { await step(hm); q = await ix(); const d = w.now / 1000 - q.t; assert.ok(d >= 1200 && d <= 1290, hm + " 大盤晚 " + d); assert.strictEqual(q.c, px(q.t * 1000)); assert.strictEqual(q.delay, 20); const x = await tx(), e = w.now - x.at; assert.ok(e >= 1200e3 && e <= 1290e3, hm + " 台指期晚 " + e); assert.strictEqual(x.day.c, px(x.at)); assert.strictEqual(x.delay, 20); seen++; late = d; }
    await step("13:55"); q = await ix(); assert.strictEqual(q.t, cl / 1000, "收盤滿 20 分鐘就是收盤價"); assert.strictEqual(q.delay, 0); await step("14:10"); let x = await tx(); assert.strictEqual(x.at, txc); assert.ok(!x.delay);
    await step("15:10"); x = await tx(); assert.ok(x.day && !x.night, "夜盤開盤 20 分鐘內仍是日盤收盤"); assert.strictEqual(x.at, txc); await step("15:40"); x = await tx(); assert.ok(x.night && !x.day && w.now - x.at >= 1200e3);
    w.mk(); x = await tx(); assert.ok(x.night, "共用物件重新啟動後資料還在"); w.env.QUOTA = { idFromName: n => n, get: () => ({ fetch: async () => { throw new Error("掛了"); } }) }; assert.strictEqual(await tx(), null, "存的地方掛了：寧可沒有，不可給即時的");
    assert.ok(seen === 6 && late); assert.strictEqual(w.kvPut.length, 0, "不可用到 KV 額度");
  });
  await t("點開個股：8 秒內共用上一次結果，不會每次都去問", async () => {
    const w = world({ start: tw(MON, "08:59") }); await w.run(tw(MON, "10:00")); w.now += 9000; const k = w.calls.length;
    for (let i = 0; i < 5; i++) { await w.op({ op: "lvOne", s: "1102.TW" }); w.now += 1000; } assert.strictEqual(w.calls.length - k, 1);
  });
  await t("單檔換算：沒撮合沿用上一筆、漲跌停鎖住、還沒成交回空的", async () => {
    const F = world({ start: tw(MON, "10:00") }).F, b = { d: "20261228", y: "100", o: "99", h: "101", l: "98", v: "10", u: "110", w: "90" }, R = (m, old) => F.lvRow({ ...b, ...m }, old, 1);
    assert.strictEqual(R({ z: "100.5" })[0], 100.5); assert.strictEqual(R({ z: "-", b: "99_", a: "101_" }, [100.5])[0], 100.5); assert.strictEqual(R({ z: "-", b: "100.8_", a: "101_" }, [100.5])[0], 100.8); assert.strictEqual(R({ z: "-", b: "99_", a: "100_" }, [100.5])[0], 100);
    assert.strictEqual(R({ z: "-", v: "0", o: "-", b: "110_", a: "-" })[0], 110); assert.strictEqual(R({ z: "-", v: "0", o: "-", b: "-", a: "90_" })[0], 90); assert.strictEqual(R({ z: "-", v: "0", o: "-", b: "99_", a: "101_" }), null); assert.strictEqual(R({ z: "100", y: "-" }), null);
  });
  await t("套進網站資料：不改原本那份（訪客也在用）、5 日漲幅重算、收盤後不套", async () => {
    const F = world({ start: tw(MON, "10:00") }).F, st = { close: 100, chg: 1, vol: 5, r5: [1, 1, 1, 1, 1], w5: 5.1, stale: 1 }, q = { d: MON, c: 0.97, at: tw(MON, "10:00") / 1000, q: { "1102": [110, 100, 9], "9999": [1, 1, 1] } };
    const d = { asof: FRI, stocks: { "1102": st, "1103": { close: 1, vol: 7, chg: 3 } } }, keep = JSON.stringify(d), o = F.lvMerge(d, q);
    assert.strictEqual(JSON.stringify(d), keep); assert.strictEqual(o.stocks["1102"].chg, 10); assert.strictEqual(o.stocks["1102"].close, 110); assert.strictEqual(JSON.stringify(o.stocks["1102"].r5), "[1,1,1,1,10]"); assert.strictEqual(o.stocks["1102"].stale, undefined); assert.strictEqual(o.stocks["1103"].close, 1); assert.strictEqual(o.stocks["1103"].vol, 0, "還沒有今天價格的不可用昨天的漲跌參加族群統計"); assert.ok(!o.stocks["9999"]); assert.strictEqual(F.lvMerge(d, { ...q, c: 0.5 }), d, "開盤初期涵蓋不夠就不套");
    assert.strictEqual(o.asof, MON); assert.strictEqual(o.live.hms, "10:00");
    assert.strictEqual(JSON.stringify(F.lvMerge({ ...d, asof: MON, live: { date: MON, hms: "09:40" }, stocks: { "1102": st } }, q).stocks["1102"].r5), "[1,1,1,1,10]");
    for (const x of [{ ...d, asof: MON }, { ...d, asof: MON, live: { date: MON, hms: "13:30" } }, { ...d, asof: "2026-12-29" }]) assert.strictEqual(F.lvMerge(x, q), x); assert.strictEqual(F.lvMerge(d, {}), d);
    const live = { ...d, asof: MON, live: { date: MON, hms: "10:20" } }; assert.strictEqual(F.lvMerge(live, q), live, "停擺後的舊快照不可蓋掉比較新的網站資料");
  });
  await t("名單外、只點開過一次的股票：過 15 分鐘就不再放進快照，收盤後也不留盤中舊價", async () => {
    const w = world({ start: tw(MON, "08:59") }); await w.run(tw(MON, "10:00")); await w.op({ op: "lvOne", s: "9958.TW" }); const g = async () => JSON.parse((await w.op({ op: "lvGet" })).v).q;
    assert.ok((await g())["9958"]); await w.run(tw(MON, "10:20")); assert.ok(!(await g())["9958"]); assert.ok(Object.keys(await g()).length >= 880);
    await w.run(tw(MON, "13:28")); await w.op({ op: "lvOne", s: "9958.TW" }); await w.run(tw(MON, "13:45")); assert.ok(!(await g())["9958"]); assert.ok(Object.keys(await g()).length >= 880);
  });
  await t("持股：收集器中午就停擺時，收盤後不可把中午的價當收盤價", async () => {
    const w = world({ start: tw(MON, "08:59") }); await w.run(tw(MON, "12:00")); w.mode = () => ({ ms: 50, status: 403 }); await w.run(tw(MON, "14:30"));
    assert.strictEqual(Object.keys((await w.op({ op: "lvMany", x: ["t1102"] })).q).length, 0);
  });
  await t("持股：收集器前一天沒跑，就用比較新的網站資料，而且不當成今天有開盤", async () => {
    const w = world({ start: tw("2026-12-24", "08:59"), day: "2026-12-24" }); await w.run(tw("2026-12-24", "15:00"));
    w.now = tw("2026-12-26", "10:00"); const site = { asof: FRI, stocks: { "1102": { close: 77, chg: 10 } } };
    w.F.setBot(async () => site); let q = await w.F.holdQuotes([{ ex: "tse", code: "1102" }], w.env); assert.strictEqual(q["1102"].c, 77); assert.strictEqual(q["1102"].d, "20261225"); assert.ok(!q["1102"].fb);
    site.asof = "2026-12-24"; q = await w.F.holdQuotes([{ ex: "tse", code: "1102" }], w.env); assert.strictEqual(q["1102"].c, 100);
    w.now = tw(MON, "14:20"); site.asof = MON; q = await w.F.holdQuotes([{ ex: "tse", code: "1102" }], w.env); assert.strictEqual(q["1102"].c, 77); assert.strictEqual(q["1102"].fb, true);
  });
  await t("停擺提醒：正常、休市、收盤後不吵；被拒絕或沒回應才提醒", async () => {
    let w = world({ start: tw(MON, "08:59") }); assert.strictEqual(await w.F.lvAlert(w.env, tw(MON, "09:05")), ""); await w.run(tw(MON, "10:00")); assert.strictEqual(await w.F.lvAlert(w.env, w.now), "");
    w.mode = () => ({ ms: 50, status: 403 }); await w.run(tw(MON, "10:02")); assert.ok(/備援價/.test(await w.F.lvAlert(w.env, w.now)) && /自動再試/.test(await w.F.lvAlert(w.env, w.now))); await w.run(tw(MON, "11:00")); assert.ok(/今天不會再試/.test(await w.F.lvAlert(w.env, w.now))); await w.run(tw(MON, "13:40")); assert.strictEqual(await w.F.lvAlert(w.env, w.now), "");
    w = world({ start: tw(MON, "08:59"), mode: () => ({ ms: 99999 }) }); await w.run(tw(MON, "09:20")); assert.ok(await w.F.lvAlert(w.env, w.now));
    w = world({ start: tw(MON, "08:59"), day: FRI }); await w.run(tw(MON, "10:30")); assert.strictEqual(await w.F.lvAlert(w.env, w.now), "");
    w = world({ start: tw(MON, "10:00"), cfg: false }); assert.strictEqual(await w.F.lvAlert(w.env, w.now), "");
  });
  await t("10:00 回報出口：鑰匙對才給、內容用即時價；停擺時講明是備援；休市日不報舊資料", async () => {
    const w = world({ start: tw(MON, "08:59") }); await w.run(tw(MON, "10:00")); const K = "k".repeat(40), g = Object.fromEntries(CODES.slice(0, 12).map((x, i) => [x.slice(1), { name: "股" + i, close: 90, pc: 100, chg: -10, vol: 5e4 }]));
    let site = { asof: MON, live: { date: MON, hms: "09:41" }, groups: [{ name: "甲", stocks: Object.keys(g) }], stocks: g }; w.F.setBot(async () => site);
    for (const k of ["", K]) assert.strictEqual((await w.get("/api/board?k=" + k)).status, 404, "沒設鑰匙一律關閉"); w.env.BOARD_KEY = K; assert.strictEqual((await w.get("/api/board?k=" + "x".repeat(40))).status, 404); assert.strictEqual((await w.get("/api/board")).status, 404);
    w.price = 108; await w.run(tw(MON, "10:04")); const r = await w.get("/api/board?k=" + K), x = await r.text(); assert.strictEqual(r.status, 200); assert.ok(/no-store/.test(r.headers.get("cache-control"))); assert.strictEqual(w.cache.size, 0);
    assert.ok(/資料時間：2026-12-28 10:0\d 即時/.test(x) && /1\. 甲 \+8\.00%（領漲 股\d+ \+8\.00%）/.test(x) && /加權 108\.00（\+8\.00，\+8\.00%）/.test(x) && /沒有族群達標（6 成下跌）/.test(x), x); assert.strictEqual((await w.get("/api/live?k=" + K)).status, 401, "這把鑰匙不可看其他東西");
    w.mode = () => ({ ms: 50, status: 403 }); await w.run(tw(MON, "10:40")); site = { ...site, live: { date: MON, hms: "10:19" } }; const y = await (await w.get("/api/board?k=" + K)).text(); assert.ok(/10:19（即時價目前拿不到，這是約晚 20 分鐘的備援價）/.test(y) && /1\. 甲 -10\.00%（領跌/.test(y), y);
    site = { ...site, asof: FRI, live: null }; const w2 = world({ start: tw(MON, "10:00"), day: FRI }); w2.env.BOARD_KEY = K; w2.F.setBot(async () => site); assert.ok(/還沒有盤中資料/.test(await (await w2.get("/api/board?k=" + K)).text()));
  });
  await t("我的持股：盤中 20 秒內共用、太舊不給；收盤後給今天的最後價", async () => {
    const w = world({ start: tw(MON, "08:59") }), H = [{ ex: "tse", code: "1102" }, { ex: "otc", code: "1101" }]; await w.run(tw(MON, "10:00")); let q = await w.F.holdQuotesLv(H, w.env);
    assert.strictEqual(q["1102"].c, 100); assert.strictEqual(q["1102"].d, "20261228"); assert.strictEqual(q["1102"].u, 110); assert.strictEqual(q["1102"].t.slice(0, 5), "10:00");
    const k = w.calls.length; await w.F.holdQuotesLv(H, w.env); assert.strictEqual(w.calls.length, k); await w.run(tw(MON, "15:00")); const k2 = w.calls.length; q = await w.F.holdQuotesLv(H, w.env); assert.strictEqual(q["1101"].c, 100); assert.strictEqual(w.calls.length, k2);
  });
  console.log(process.exitCode ? "有失敗" : `即時價收集器 ${n} 組通過`);
})();
