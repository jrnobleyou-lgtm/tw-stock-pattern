"""研究（11/29）：全市場島型反轉檢查（島嶼極值是否比左右各 10 根更極端），輸出 /tmp/claude-0/isl.json。用法：python3 scripts/research/isl_exp.py（需先 build_prices.py）。"""
import sys, json
sys.path.insert(0, 'scripts')
import patterns
orig = patterns.island; log = {}
def wrap(B, T):
    res = orig(B, T)
    if res:
        f = sys._getframe(1)
        while f and 'code' not in f.f_locals: f = f.f_back
        code = f.f_locals['code'] if f else '?'
        out = []
        for r in res:
            a, b, hi, lo = r['rect'][0], r['rect'][1], r['rect'][2], r['rect'][3]
            top = r['dir'] == 'bear'
            L = range(max(0, a - 10), a); Rr = range(b + 1, min(T, b + 10) + 1)
            if top:
                isl = max(B[i]['h'] for i in range(a, b + 1)); lm = max((B[i]['h'] for i in L), default=0); rm = max((B[i]['h'] for i in Rr), default=0)
                ok_l, ok_r = isl > lm, isl > rm
            else:
                isl = min(B[i]['l'] for i in range(a, b + 1)); lm = min((B[i]['l'] for i in L), default=9e9); rm = min((B[i]['l'] for i in Rr), default=9e9)
                ok_l, ok_r = isl < lm, isl < rm
            out.append({'kind': r['kind'], 'status': r['status'], 'day': r['day'], 'n': b - a + 1, 'ok_left10': ok_l, 'ok_right10': ok_r})
        log[code] = out
    return res
patterns.island = wrap
import runpy
sys.argv = ['analyze.py', 'all']
try: runpy.run_path('scripts/analyze.py', run_name='__main__')
finally: json.dump(log, open('/tmp/claude-0/isl.json', 'w'), ensure_ascii=False)
