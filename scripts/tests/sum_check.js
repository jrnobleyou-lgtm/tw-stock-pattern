// 即時 AI 摘要的快取：24 小時內直接給；之後沒新消息／新財報不重寫；重寫不成先給舊的（假資料，不連網）
const fs = require("fs"), vm = require("vm"), path = require("path"), assert = require("assert");
const src = fs.readFileSync(path.join(__dirname, "../../site/worker.js"), "utf8").replace(/^import .*$/gm, "").replace(/export default/, "globalThis.__W =").replace(/^export /gm, "");
const ctx = { console, Response, Request, Headers, URL, URLSearchParams, TextEncoder, TextDecoder, crypto, fetch, setTimeout, clearTimeout, atob, btoa, AbortController, AbortSignal, DurableObject: class {} };
vm.createContext(ctx);
vm.runInContext(src + `\nlet __S;globalThis.__set=s=>{__S=s};
botDO=async(e,j)=>{if(j.op==="cget")return{v:__S.cache||null};if(j.op==="cput"){__S.cache=j.v;__S.ttl=j.ttl;return{ok:true}}if(j.op==="sumAi")return{ok:!__S.limit};return{ok:true}};
hClaim=async()=>true;hUnclaim=async()=>{};botData=async()=>({stocks:{"2330":{name:"甲",groups:["乙"]}}});
usUndOf=async()=>null;holdNews=async()=>({"2330":{items:[{title:"新聞",d:1,t:__S.newsT}],ai:null}});
botGemini=async()=>{__S.calls++;if(__S.fail)throw new Error("x");return JSON.stringify({b:"中性",r:"第"+__S.calls+"次",n:"無",j:"持平"})};
globalThis.__G={sumGen,usSumGen};`, ctx);
(async () => {
  const now = Math.floor(Date.now() / 1000), day = 86400;
  const env = { ASSETS: { fetch: async r => new Response(JSON.stringify(/themes/.test(r.url) ? {} : { rev: [["2026-11", 100000, 5]], eps: [["2026Q3", 1]] })) },
    US: { get: async k => k === "state/us_news.json" ? JSON.stringify({ items: [{ t: S.newsT, title: "x", mk: { AAA: 1 }, judge: [{ code: "AAA", dir: 1, why: "y" }] }] }) : null } };
  let S;
  for (const [nm, run] of [["台股", () => ctx.__G.sumGen(env, "https://x", "2330", "1")], ["美股", () => ctx.__G.usSumGen(env, "AAA", "甲", "1", "", "")]]) {
    S = { calls: 0, newsT: now - 10 * 3600 }; ctx.__set(S);
    const age = h => { const o = JSON.parse(S.cache); o.ts = now - h * 3600; S.cache = JSON.stringify(o); };
    assert.strictEqual((await run()).s.r, "第1次", nm); assert.strictEqual(S.ttl, 7 * day);
    S.newsT = now - 60; age(20); assert.strictEqual((await run()).s.r, "第1次", nm + " 24 小時內直接給");
    S.newsT = now - 10 * 3600; age(72); assert.strictEqual((await run()).s.r, "第1次", nm + " 沒新消息不重寫");
    S.newsT = now - 60; S.limit = 1; assert.strictEqual((await run()).s.r, "第1次", nm + " 額度滿先給舊的");
    S.limit = 0; S.fail = 1; assert.strictEqual((await run()).s.r, "第1次", nm + " 失敗先給舊的");
    S.fail = 0; assert.strictEqual((await run()).s.r, "第3次", nm + " 有新消息重寫"); assert.strictEqual(S.calls, 3);
  }
  console.log("ok");
})().catch(e => { console.error(e); process.exit(1); });
