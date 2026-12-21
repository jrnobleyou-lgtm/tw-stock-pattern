// 研究快照規則一致性：把同一份資料丟進「前端 swGroups（site/index.html）」「小助手 botGroups／botStrong5（site/worker.js）」，輸出名單給 Python 版比對。
// 用法：node scripts/tests/research_parity.js <data.json> <tw|us>   （輸出 JSON 到標準輸出；不連網）
const fs = require("fs"), vm = require("vm"), path = require("path");
const root = path.join(__dirname, "..", "..");
const [dataPath, market] = process.argv.slice(2);
const data = JSON.parse(fs.readFileSync(dataPath, "utf8"));

// 1) 前端 swGroups：從 index.html 原文切出函式，原封不動執行（不重寫、不複製規則）
const html = fs.readFileSync(path.join(root, "site", "index.html"), "utf8");
const i0 = html.indexOf("function swGroups(){"), i1 = html.indexOf("/* ───────── 盤後一眼看懂");
if (i0 < 0 || i1 < 0 || i1 < i0) { console.error("找不到 swGroups 原文（網站程式改動了？）"); process.exit(2); }
const fe = { D: { groups: data.groups, stocks: data.stocks, market: market === "us" ? "US" : "TW" } };
vm.createContext(fe);
vm.runInContext(html.slice(i0, i1) + "\nglobalThis.__sw = swGroups();", fe);
const slim = r => ({ name: r.name, n: r.n, med: r.med, mean: r.mean, up: r.up, dn: r.dn });

// 2) 小助手 botGroups／botStrong5：用 worker_check.js 同樣的方式載入 worker.js
const src = fs.readFileSync(path.join(root, "site", "worker.js"), "utf8").replace("export class Quota", "class Quota").replace("export default", "globalThis.__W =");
const ctx = { crypto: globalThis.crypto, TextEncoder, URL, Response, Request, fetch: () => { throw new Error("不可連網"); }, console };
ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(src + "\nglobalThis.__F={botGroups,botStrong5};", ctx);
const d = JSON.parse(JSON.stringify(data)); d.__us = market === "us";
const bg = ctx.__F.botGroups(d);
const text = ctx.__F.botStrong5(d).split("\n");
const g5 = [];                                                    // 解析文字：群組行（含「共 N 檔」）、代表個股行（🔹 代號 名稱）
for (const ln of text) {
  const m = ln.match(/^(\S+) (\S+)　.*共\D*?(\d+)\D*?檔/);
  if (m && !ln.startsWith("🔹") && !ln.startsWith("📅") && !ln.startsWith("📏") && !ln.startsWith("🏆")) g5.push({ name: m[2], n: +m[3], top: [] });
  else if (ln.startsWith("🔹") && g5.length) g5[g5.length - 1].top.push(ln.split(" ")[1]);
}
console.log(JSON.stringify({ sw: { strong: fe.__sw.strong.map(slim), weak: fe.__sw.weak.map(slim), rows: fe.__sw.rows.length },
  bot: { strong: bg.strong.map(slim), weak: bg.weak.map(slim), rows: bg.rows.length }, g5 }));
