// 手機寬度（390）量每個篩選頁／族群頁／狀態頁的表格有沒有比畫面寬（＝要左右滑）。用法：
//   NODE_PATH=$(npm root -g) node scripts/mobile_scroll_check.js            （預設讀線上網站）
//   URL=http://localhost:8766/ NODE_PATH=$(npm root -g) node scripts/mobile_scroll_check.js   （本機：先 cd site && python3 -m http.server 8766）
// 11/30 使用者要求手機版不用左右滑；上線後要求「需左右滑 0 頁」。
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:390,height:800}});
await p.goto(process.env.URL||'https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev/');await p.waitForTimeout(4000);
const res=await p.evaluate(async()=>{const out=[];const w=ms=>new Promise(r=>setTimeout(r,ms));
 for(const f of FILTERS){location.hash=(f.m?'mix-':'scr-')+f.k;await w(350);const t=document.querySelector('table');if(!t){out.push([f.name,0,0]);continue}out.push([f.name,Math.round(t.getBoundingClientRect().width),t.parentElement.clientWidth])}
 for(const [h,n] of [['g-0','族群頁'],['st-%E8%BD%89%E5%BC%B7','轉強狀態頁']]){location.hash=h;await w(350);const t=document.querySelector('table');if(t)out.push([n,Math.round(t.getBoundingClientRect().width),t.parentElement.clientWidth])}
 return out});
const over=res.filter(r=>r[1]>r[2]+2);console.log('檢查',res.length,'頁；需左右滑',over.length);for(const r of over)console.log(r.join(' | '));await b.close()})()
