// 小機器人離線預覽（11/28）：不用登入，把 site/worker.js 的回答函式載進來，用線上 data.js 當資料，攔截 /api/bot 後截手機寬度圖。
// 用法：NODE_PATH=$(npm root -g) NODE_USE_ENV_PROXY=1 NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt node scripts/bot_preview.mjs [tw|us] [按鈕序號 1-4] [輸出png]
//   按鈕序號：1 強弱族群、2 盤後大綱、3 焦點個股、4 新聞重點、5 月營收創高、6 最新重訊（新聞需要 NODE_USE_ENV_PROXY 才能連 Gemini；key 給 dummy，代理會換成真的）
import fs from 'fs'; import os from 'os'; import path from 'path'; import { createRequire } from 'module';
const [mk = 'tw', btn = '1', out = '/tmp/bot_preview.png'] = process.argv.slice(2), US = mk === 'us';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const tmp = path.join(os.tmpdir(), 'bot_w.mjs');
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nexport {botStrong,botClose,botFocusTxt,botNewsDigest,botStockTxt,botNews,botRevHi,botMops};');
const m = await import(tmp), L = 'https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev';
const t = await (await fetch(L + '/data.js')).text(); const d = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); if (US) d.__us = true; if (US && process.env.USLIVE) d.usLive = JSON.parse(process.env.USLIVE);   if (US && process.env.USASOF) d.asof = process.env.USASOF;   // 12/3：模擬美股盤中（usLive）、資料日期
const { chromium } = createRequire(import.meta.url)('playwright'), b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 780 }, deviceScaleFactor: 2, hasTouch: true }); await ctx.addCookies([{ name: 'adm', value: '1', url: L }]);
const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
await p.route(L + '/', r => r.fulfill({ body: fs.readFileSync(path.join(root, 'site/index.html'), 'utf8'), contentType: 'text/html; charset=utf-8' }));
if (US) await p.route(L + '/data.js', r => r.fulfill({ body: t.replace(/^(\s*window\.DATA\s*=\s*\{)/, '$1"market":"US",'), contentType: 'application/javascript' }));
await p.route(/\/bot-[tu]\d\.webp/, r => r.fulfill({ body: fs.readFileSync(path.join(root, 'site', r.request().url().split('/').pop())), contentType: 'image/webp' }));
await p.route(L + '/api/bot', async r => { const q = JSON.parse(r.request().postData()); const f = { groups: () => m.botStrong(d), close: () => m.botClose(d, {}), focus: () => m.botFocusTxt(d), mops: () => m.botMops(d, {}, L, parseInt(q.q, 10) || 0), rev: () => m.botRevHi(d, {}, L), news: () => m.botNewsDigest(d, { GEMINI_BOT_KEY: 'dummy' }, ''), stock: async () => m.botStockTxt(d, d.stocks[q.q], await m.botNews(q.q)) }[q.a]; r.fulfill({ body: JSON.stringify({ text: f ? await f() : '' }), contentType: 'application/json' }); });
await p.goto(L + '/'); await p.waitForTimeout(1500); await p.click('#botb', { force: true });
await p.click(`#botc button:nth-child(${btn})`); await p.waitForTimeout(US ? 800 : 12000);
if (process.env.MORE) { await p.screenshot({ path: out.replace('.png', '_1.png') }); await p.click('#botc ~ * button, #botp button:has-text("看更多")', { force: true }); await p.waitForTimeout(3000); }
await p.screenshot({ path: out }); console.log('pageerror', errs, '→', out); await b.close();
