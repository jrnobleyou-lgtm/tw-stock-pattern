"""打底吃貨準放量固定檢查（12/22）。執行：python3 -m unittest discover -s scripts/tests"""
import datetime, os, subprocess, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import bwt

DAYS = [(datetime.date(2026, 1, 1) + datetime.timedelta(days=i)).isoformat() for i in range(200)]


def mk(tail=(), swing=0.04, drop=0.6, vol=5e5):
    """150 根：先在 100 附近、再跌到 drop 倍、之後上下震盪；tail＝最後幾天的漲跌幅"""
    c = [100.0] * 85
    while c[-1] > 100 * drop:
        c.append(c[-1] * 0.95)
    c += [c[-1] * 1.10 * (1 + (swing if i % 2 else 0) / 1) for i in range(150 - len(c) - len(tail))]
    for r in tail:
        c.append(c[-1] * (1 + r))
    return [{"d": DAYS[i], "o": x, "h": x * 1.005, "l": x * 0.995, "c": x, "v": vol, "f": 1.0} for i, x in enumerate(c)]


def pk(bars, g=("網通",), inst=None):
    return bwt.pick(bars, [b["d"] for b in bars[-5:]], list(g), inst)


class Bwt(unittest.TestCase):
    def test_in_base_and_groups(self):
        self.assertEqual(pk(mk())["k"], "新族群")
        self.assertEqual(pk(mk(), ("散熱",))["k"], "老族群")
        self.assertEqual(pk(mk(), ("電源供應", "低軌衛星"))["k"], "新族群")      # 任一標籤是新族群就算新
        for g in ("玻璃基板/FOPLP", "探針卡", "散熱", "電源供應"):
            self.assertNotIn(g, bwt.NEW)
        self.assertIsNone(pk(mk(), ("航運",)))
        self.assertIsNone(pk(mk(), ()))

    def test_filters(self):
        self.assertIsNone(pk(mk(swing=0.005)))           # 不活潑
        self.assertIsNone(pk(mk(drop=0.85)))             # 跌不夠深
        self.assertIsNone(pk(mk(vol=1e5)))               # 量太小
        self.assertIsNone(pk(mk()[-100:]))               # 上市不久，資料不夠

    def test_launched_kept_and_broken_removed(self):
        self.assertEqual(pk(mk(tail=(0.09, 0.09)))["k"], "已起漲")
        self.assertIsNone(pk(mk(tail=(-0.09, -0.09, -0.09))))
        self.assertEqual(pk(mk(tail=(0.08,) * 12))["k"], "已起漲")      # 漲超過 5 天也不能消失
        self.assertIsNone(pk(mk(tail=(0.25,) + (0,) * 6 + (-0.23,))))     # 漲過又跌回、超過 5 天沒符合：拿掉

    def test_inst_only_until_last_bar(self):
        b = mk()
        inst = {"d": [x["d"] for x in b[-12:]] + ["2099-01-01"], "r": [[50, 0, 9]] * 11 + [[0, 25, 9]] + [[99999, 0, 0]]}
        n, t = bwt.inst10(b, inst)
        self.assertEqual((n, t), (round((50 * 9 + 25) / 5000 * 100, 1), 1))
        self.assertIsNone(pk(b, inst=None)["n"])

    def test_light(self):
        by = {}
        for i in range(100):
            c = [100 - j for j in range(35)] + ([90 + j for j in range(5)] if i < 60 else [60 - j for j in range(5)])
            by[str(2000 + i)] = {DAYS[j]: {"d": DAYS[j], "c": x, "v": 5e5, "f": 1.0} for j, x in enumerate(c)}
        r = bwt.light(by, DAYS[:40], [[d, 0, 0, 0, 100 + i] for i, d in enumerate(DAYS[:40])])
        self.assertEqual((r["on"], r["p"], r["lo"]), (1, 60, 0))
        self.assertEqual(r["ix"], "站在 20 日線之上")
        for c in list(by)[20:]:                          # 最後一天只有兩成股票有資料（上市隔天才進）→ 用前一天
            del by[c][DAYS[39]]
        self.assertEqual(bwt.light(by, DAYS[:40], None)["d"], DAYS[38])

    RES = {"s": {"1111": {"k": "新族群", "n": 5.0, "t": 0, "up": 3}, "2222": {"k": "新族群", "n": 8.0, "t": 1, "up": 3}, "3333": {"k": "老族群", "n": None, "t": None, "up": 3},
                 "4444": {"k": "已起漲", "n": 20, "t": 1, "up": 30}, "5555": {"k": "老族群", "n": 4.9, "t": 1, "up": 3}},
           "light": {"on": 0, "p": 20, "lo": 10, "d": "2026-12-21", "ix": "又跌破 20 日線", "ixd": "2026-12-22"}, "inst": "2026-12-22"}
    INFO = {c: {"name": "名" + c, "chg": -1.5, "tv": 0.123} for c in RES["s"]}

    def test_text(self):
        t = bwt.text(self.RES, self.INFO, {"TWSE": "2026-12-21", "TPEX": "2026-12-22"})
        self.assertLess(t.index("2222"), t.index("1111"))
        self.assertIn("2222 名2222 -1.5%｜0.12億｜法人8.0%", t)
        self.assertIn("以上的 2 檔；觀察中全部 4 檔、已起漲 1 檔", t); self.assertIn("還沒回溫", t); self.assertIn("上市到 12/21、上櫃到 12/22", t)
        for c in ("3333", "4444", "5555"):               # 沒法人資料、已起漲、占比不到 5% 都不列
            self.assertNotIn(c, t)
        self.assertLess(t.index("這是什麼"), t.index("20 日線"))
        info = dict(self.INFO, **{"1111": {"name": "新股", "chg": None, "tv": None}})
        self.assertIn("1111 新股 —｜—｜", bwt.text(self.RES, info, {}))

    def test_text_intraday(self):
        m = {"TWSE": "2026-12-23", "TPEX": "2026-12-23"}
        self.assertIn("12/23 盤中 10:20（法人到 12/22）", bwt.text(self.RES, self.INFO, m, {"date": "2026-12-23", "hms": "10:20"}))
        for lv in ({"date": "2026-12-23", "hms": "13:33"}, {"date": "2026-12-22", "hms": "10:20"}, None):
            self.assertIn("12/23 收盤", bwt.text(self.RES, self.INFO, m, lv))

    def test_light_text(self):
        lt = dict(self.RES["light"], on=1, p=42, lo=24)
        t = "\n".join(bwt.light_text(lt)); self.assertIn("最差那天只有 24%", t); self.assertIn("⚠️ 但加權指數 12/22 又跌破", t)
        self.assertIn("✅ 加權指數 12/22 站在 20 日線之上", "\n".join(bwt.light_text(dict(lt, ix="站在 20 日線之上"))))

    def test_worker_sends_separately(self):
        r = subprocess.run(["node", os.path.join(os.path.dirname(os.path.abspath(__file__)), "bwt_tg_check.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
