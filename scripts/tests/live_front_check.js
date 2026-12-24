// 網頁端套用即時價（index.html 的 lvOk／lvStock／lvApply）：什麼時候套、不重複累加、和後端算法一致。假資料，不連網
const fs = require("fs"), vm = require("vm"), path = require("path"), assert = require("assert"), rd = f => fs.readFileSync(path.join(__dirname, "../../site", f), "utf8");
const html = rd("index.html"), a = html.indexOf("let lvSnap=null"), b = html.indexOf("async function lvPull()"), w = rd("worker.js"), wf = w.match(/^function lvStock\(x, r, same\)[\s\S]*?\n}/m)[0];
assert.ok(a > 0 && b > a, "找不到網頁的即時價程式");
const mk = D => { const c = { D, liveIdx: {}, document: { cookie: "adm=1" }, Date, Math, Object, Array }; vm.createContext(c); vm.runInContext(html.slice(a, b) + "\nglobalThis.F={lvApply,lvTxt,lvStock,set:x=>{lvSnap=x}};", c); vm.runInContext(wf.replace("function lvStock", "function wStock") + "\nglobalThis.W=wStock;", c); return c; };
const J = x => JSON.stringify(x), at = hm => Date.parse(`2026-12-28T${hm}:00+08:00`) / 1000, S = () => ({ close: 100, pc: 99, chg: 1.01, vol: 5, r5: [1, 1, 1, 1, 1.01], w5: 5.1, wt: 10, wc: 2 }), snap = (hm, d = "2026-12-28") => ({ d, at: at(hm), q: { "1102": [110, 100, 9], "9999": [1, 1, 1] } });
let c = mk({ asof: "2026-12-28", live: { date: "2026-12-28", hms: "09:40" }, wtm: { idx: 28000, all: 5 }, stocks: { "1102": S(), "1103": S() } }), x = c.D.stocks["1102"];
c.F.set(snap("10:00")); c.liveIdx.TWII = { date: "2026-12-28", c: 28100 }; assert.strictEqual(c.F.lvApply(), true); assert.strictEqual(J([x.close, x.pc, x.chg, x.vol, x.r5, x.wc]), J([110, 100, 10, 9, [1, 1, 1, 1, 10], 280])); assert.strictEqual(c.D.wtm.all, 100);
const once = J(x); c.F.lvApply(); c.F.lvApply(); assert.strictEqual(J(x), once, "重複套用結果要一樣"); assert.strictEqual(J(c.D.stocks["1103"]), J(S())); assert.ok(/10:00 即時/.test(c.F.lvTxt()));
for (const same of [true, false]) { const o = S(), r = c.W(o, [110, 100, 9], same), f = c.F.lvStock(o, [110, 100, 9], same); for (const k in r) assert.strictEqual(J(f[k]), J(r[k]), "和後端不一致：" + k); }
c = mk({ asof: "2026-12-24", live: null, stocks: { "1102": S() } }); c.F.set(snap("09:05")); assert.strictEqual(c.F.lvApply(), true); assert.strictEqual(J(c.D.stocks["1102"].r5), "[1,1,1,1.01,10]", "網站還是前一個交易日：5 日漲跌往前移一天");
for (const [n, D, s] of [["網站比快照新", { asof: "2026-12-28", live: { date: "2026-12-28", hms: "10:20" } }, snap("10:00")], ["已經是收盤價", { asof: "2026-12-28", live: { date: "2026-12-28", hms: "13:30" } }, snap("13:36")], ["官方資料到了", { asof: "2026-12-28", live: null }, snap("13:36")], ["快照是前一天的", { asof: "2026-12-29", live: null }, snap("13:36")], ["沒資料", { asof: "2026-12-24", live: null }, {}]]) {
  const y = mk({ ...D, stocks: { "1102": S() } }); y.F.set(s); assert.strictEqual(y.F.lvApply(), false, n); assert.strictEqual(J(y.D.stocks["1102"]), J(S()), n); assert.strictEqual(y.F.lvTxt(), "", n); }
console.log("ok");
