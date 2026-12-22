"""12/23 使用者：新上市櫃滿 25 根判型態；之前只給短天期標記。任何根數都不可以當掉（原本改成 20 會當掉：20 日線剛有值、沒有前幾天可比）。"""
import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import analyze as A, engine as E, patterns as PT


def walk(seed, n, drift):
    r, c, out = random.Random(seed), 100.0, []
    for i in range(n):
        o = c; c = max(1, c * (1 + drift + r.gauss(0, .03)))
        out.append({"d": f"d{i:03}", "o": o, "h": max(o, c) * 1.01, "l": min(o, c) * .99, "c": c, "v": r.randint(1, 9) * 1e6})
    return out


class NewDays(unittest.TestCase):
    def test_every_length_works(self):
        for seed in range(12):
            for n in range(1, 61):
                b = walk(seed, n, (-.02, 0, .02)[seed % 3]); T = n - 1; cl = [x["c"] for x in b]
                ma = [E.sma(cl, k) for k in (5, 10, 20, 60)]
                box, ev = E.current_box(b, T)
                state, tags, sub = E.classify(b, *ma, T, box, ev)
                self.assertIn(state, ("轉強", "型態好", "盤整", "走弱"))
                PT.detect_geometry(b, T); PT.detect_channels(b, T); PT.candle_patterns(b, T); PT.rebound(b, T)

    def test_threshold_and_young_tags(self):
        self.assertEqual(A.NEW_DAYS, 25)
        self.assertEqual(A.young_tags(["3日急漲25%", "站回5/10日線", "均線糾結", "空頭排列", "突破第1根", "破底走弱"]), ["3日急漲25%", "站回5/10日線"])


if __name__ == "__main__":
    unittest.main()
