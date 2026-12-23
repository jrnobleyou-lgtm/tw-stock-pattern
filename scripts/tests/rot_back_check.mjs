// 12/23 儀表板返回鈕：從 rotation.html 取出 backTo 直接測（從哪裡來回哪裡，外站網址一律不認）
import fs from "fs";
const t = fs.readFileSync(new URL("../../site/rotation.html", import.meta.url), "utf8");
const f = new Function(t.match(/^function backTo.*$/m)[0] + "\nreturn backTo")(), O = "https://a.test";
const eq = (g, h, x) => { if (g.href !== h || g.text !== x) { console.error("不符", g, h, x); process.exit(1); } };
eq(f("/", "", O), "/", "← 回台股");
eq(f("/#mix-bwu", O + "/admin/", O), "/#mix-bwu", "← 回台股");
eq(f("/admin/#etf", "", O), "/admin/#etf", "← 回美股");
eq(f(null, O + "/", O), "/", "← 回台股");
eq(f(null, O + "/admin/", O), "/admin/", "← 回美股");
for (const bad of ["//evil.test/", "https://evil.test/", "javascript:alert(1)", "/admin/logout", null]) eq(f(bad, "", O), "/admin/", "← 回美股");
console.log("ok");
