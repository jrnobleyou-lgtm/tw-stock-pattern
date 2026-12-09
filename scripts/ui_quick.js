// 發布前的精簡畫面檢查（12/10 Opus 建議）：約 1～2 分鐘。篩選鈕各點一次、各類個股（新股、停牌、有形態、一般）開 K 線並切消息，
// 只要有任何網頁錯誤（pageerror）就失敗，update.yml 不發布。完整版是 ui_check.js（約 5 分，手動跑）。
// 用法：先 python3 scripts/analyze.py all，再 NODE_PATH=$(npm root -g) node scripts/ui_quick.js
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const R = path.join(__dirname, '..', 'site');
const MIME = { '.html': 'text/html', '.js': 'application/javascript', '.json': 'application/json', '.css': 'text/css' };
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; fs.readFile(path.join(R, u), (e, b) => { if (e) { r.statusCode = 404; r.end(); return } r.setHeader('content-type', MIME[path.extname(u)] || 'application/octet-stream'); r.end(b) }) }).listen(8792);
(async () => {
  const b = await chromium.launch(); const errs = []; let n = 0;
  for (const vp of [{ width: 1280, height: 800 }, { width: 390, height: 844 }]) {
    const pg = await b.newPage({ viewport: vp }); pg.on('pageerror', e => errs.push(vp.width + ' ' + e.message));
    await pg.route('**/api/**', r => r.fulfill({ status: 404, body: '' }));
    const go = async h => { await pg.goto('http://localhost:8792/#' + h); await pg.waitForTimeout(vp.width > 500 ? 250 : 400); n++ };
    for (const base of ['scr', 'mix']) {
      await go(base);
      const keys = await pg.evaluate(() => [...document.querySelectorAll('.filters .btn')].map(x => x.dataset.k).filter(Boolean));
      for (const k of keys) await go(base + '-' + k);
    }
    await go('funds'); await go('');
    const codes = await pg.evaluate(() => { const S = Object.values(D.stocks), pick = (f, k) => S.filter(f).slice(0, k).map(s => s.code); return [...new Set([...pick(s => s.new, 3), ...pick(s => s.stale, 2), ...pick(s => (s.geo || []).length, 2), ...pick(s => !s.new && !s.stale, 2)])] });
    for (const c of codes) {
      await go('s-' + c); await pg.waitForTimeout(500);
      for (const t of ['n', 'c', 's']) { const bt = await pg.$(`[data-mt="${t}"]`); if (bt && await bt.isVisible()) { await bt.click(); await pg.waitForTimeout(350); n++ } }
    }
    await pg.close();
  }
  console.log('精簡畫面檢查：', n, '個畫面，錯誤', errs.length); errs.slice(0, 10).forEach(e => console.log(' ', e));
  await b.close(); srv.close(); process.exit(errs.length ? 1 : 0);
})();
