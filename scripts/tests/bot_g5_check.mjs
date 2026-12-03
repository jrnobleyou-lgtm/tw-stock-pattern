// 小助手「5日強勢族群」固定檢查（12/3）：用真實 data.js 跑，規則：上漲過半、前 5 名、停牌新股不算、不出現預測字眼。用法：node scripts/tests/bot_g5_check.mjs（由 test_bot_g5.py 呼叫）
import fs from 'fs'; import os from 'os'; import path from 'path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const tmp = path.join(os.tmpdir(), 'bot_g5_w.mjs');
fs.writeFileSync(tmp, fs.readFileSync(path.join(root, 'site/worker.js'), 'utf8') + '\nexport {botStrong5};');
const m = await import(tmp);
const src = fs.readFileSync(path.join(root, 'site/data.js'), 'utf8'); const d = JSON.parse(src.slice(src.indexOf('{'), src.lastIndexOf('}') + 1));
let fail = 0; const say = (...a) => console.log(...a);
const t = m.botStrong5(d); if (process.env.SHOW) say(t);
const gl = t.split('\n').filter(x => x.includes('5日累計中位'));
if (gl.length > 5) { fail++; say('FAIL 超過 5 個族群'); }
for (const w of ['續強', '可望', '預期', '建議', '買進', '看漲']) if (t.includes(w)) { fail++; say('FAIL 禁用字眼', w); }
if (!t.includes('統計方式')) { fail++; say('FAIL 缺統計方式說明'); }
// 停牌／新股（沒有 w5）不會被列為代表個股
for (const s of Object.values(d.stocks)) if ((s.w5 == null || s.stale) && t.includes(`🔹 ${s.code} `)) { fail++; say('FAIL 列了沒有 w5 的股票', s.code); }
// 全部都是負的情況：不列
const bad = JSON.parse(JSON.stringify(d)); for (const s of Object.values(bad.stocks)) if (s.w5 != null) s.w5 = -Math.abs(s.w5) - 1;
if (!m.botStrong5(bad).includes('目前沒有符合條件的族群')) { fail++; say('FAIL 全跌時應該沒有族群'); }
say(fail ? 'FAILED' : 'OK'); process.exit(fail ? 1 : 0);
