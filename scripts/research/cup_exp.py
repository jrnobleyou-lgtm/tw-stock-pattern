"""研究（11/29）：全市場杯柄門檻實驗。用法：python3 scripts/research/cup_exp.py <吻合度下限> <柄深倍數> <輸出json>，例：0.55 0.75；會記錄打架前的杯柄偵測（代號→狀態、杯深、柄深、吻合度）。先在本機跑 build_prices.py。"""
import sys, json
sys.path.insert(0, 'scripts')
import patterns
r2, fr, out = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
patterns.CUP_R2, patterns.CUP_HANDLE_FRAC = r2, fr
orig = patterns.cup_handle; log = {}
def wrap(B, T):
    res = orig(B, T)
    if res:
        f = sys._getframe(1)
        while f and 'code' not in f.f_locals: f = f.f_back
        log[f.f_locals['code'] if f else '?'] = [(x['status'], x['depth'], x['hdepth'], x['r2']) for x in res]
    return res
patterns.cup_handle = wrap
import runpy
sys.argv = ['analyze.py', 'all']
try: runpy.run_path('scripts/analyze.py', run_name='__main__')
finally: json.dump(log, open(out, 'w'), ensure_ascii=False)
