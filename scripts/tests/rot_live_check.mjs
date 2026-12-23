// 12/23 儀表板大卡盤中狀態（假資料）：從 rotation.html 取出 twLive 直接測
import fs from "fs";
const t = fs.readFileSync(new URL("../../site/rotation.html", import.meta.url), "utf8");
const src = t.slice(t.indexOf("const twLive="), t.indexOf("/* twLive 結束 */"));
const twLive = new Function('const md=d=>d.slice(5).replace("-","/"),av=x=>x.reduce((p,q)=>p+q,0)/x.length;' + src + "return twLive")();
let bad = 0; const ok = (c, m) => { if (!c) { bad++; console.log("✗", m); } };
const R = { asof: { TW: "2026-12-22" }, twmap: { 1: "甲", 2: "乙" }, share: { 甲: { TW: [.6, .6, 0, .3, .4] }, 乙: { TW: [5, 5, 5, 5, 5] }, 丙: { TW: [0, 0, 0, 0, 0] } } };
const st = (g, pc, close, vol) => ({ groups: [g], pc, close, vol, chg: Math.round((close / pc - 1) * 1e4) / 100 });
const D = (a, extra = {}) => ({ asof: "2026-12-23", live: { hms: "10:51:00" }, stocks: { 1: a, 2: st("乙", 100, 100, 500), 3: st("丁", 100, 100, 9300), 4: st("甲", 19, 20.9, 1), 5: st("甲", 11.2, 12.3, 1), 6: st("甲", 100, 109.5, 1), 7: st("甲", 100, 99, 1), 8: { groups: ["甲"] }, 9: { group: "甲", pc: 0, close: 0, chg: null }, ...extra } });
let x = twLive(R, D(st("甲", 100, 102, 200)));
ok(x.est["甲"].hot && x.est["甲"].now > 1.9 && x.est["甲"].now < 2.2, "占比大增且上漲應判轉強");
ok(!x.est["乙"].hot, "占比沒增加不算轉強"); ok(x.live === 1 && x.tag === "12/23 盤中估算 10:51", "標籤");
ok(x.sh["甲"].TW.length === 6 && R.share["甲"].TW.length === 5, "不可改到原資料");
const b = x.br["甲"]; ok(b.lim === 2 && b.up5 === 3 && b.up === 4 && b.dn === 1 && b.n === 5, "漲停要看檔位：" + JSON.stringify(b));
ok(!twLive(R, D(st("甲", 100, 98, 200))).est["甲"].hot, "占比增但下跌不算轉強");
ok(!twLive(R, D(st("甲", 100, 102, 50))).est["甲"].hot, "未達門檻不算轉強");
x = twLive(R, { ...D(st("甲", 100, 102, 200)), asof: "2026-12-22" }); ok(!x.est && x.br["甲"].lim === 2, "正式資料同日：不估占比但保留檔數");
ok(twLive(R, { ...D(st("甲", 100, 102, 200)), asof: "2026-12-21" }) === null, "舊資料不用");
if (bad) process.exit(1); console.log("OK");
