"""盤中循環 intraday_loop.sh：用假時鐘、假 python3／git 把一天跑完，看幾點開始、幾點結束、休市怎麼停。不連網、不發布。"""
import os, stat, subprocess, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FAKE = {
    "python3": '''#!/bin/bash
case "$*" in
  *intraday.py*) echo "intraday $(TZ=Asia/Taipei date -d @$(cat $W/clock) +%H:%M)" >> $W/log; echo $(($(cat $W/clock)+30)) > $W/clock; exit $(cat $W/rc);;
  *analyze.py*) echo $(($(cat $W/clock)+COST)) > $W/clock;;
esac
exit 0
''',
    "git": '#!/bin/bash\ncase "$*" in *push*) echo "publish" >> $W/log;; *rev-parse*) echo abc;; esac\nexit 0\n',
    "clock": "#!/bin/bash\ncat $W/clock\n",
    "fakesleep": "#!/bin/bash\necho $(($(cat $W/clock)+$1)) > $W/clock\n",
}


@unittest.skipUnless(os.path.exists("/bin/bash"), "沒有 bash")
class Loop(unittest.TestCase):
    def run_day(self, rc, start="08:52", cost=170):
        w = tempfile.mkdtemp(); b = os.path.join(w, "bin"); os.makedirs(b); os.makedirs(os.path.join(w, "p", "scripts")); os.makedirs(os.path.join(w, "p", "site", "m"))
        for n, t in FAKE.items():
            p = os.path.join(b, n); open(p, "w").write(t); os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)
        src = open(os.path.join(ROOT, "scripts", "intraday_loop.sh"), encoding="utf-8").read().replace("/tmp/pub", w + "/pub").replace("/tmp/ut.log", w + "/ut.log")
        lp = os.path.join(w, "p", "scripts", "intraday_loop.sh"); open(lp, "w", encoding="utf-8").write(src)
        t0 = subprocess.run(["date", "-d", "2026-12-28 " + start, "+%s"], env={**os.environ, "TZ": "Asia/Taipei"}, capture_output=True, text=True).stdout
        open(os.path.join(w, "clock"), "w").write(t0); open(os.path.join(w, "rc"), "w").write(str(rc)); open(os.path.join(w, "log"), "w").close()
        r = subprocess.run(["bash", lp], env={**os.environ, "PATH": b + ":" + os.environ["PATH"], "W": w, "COST": str(cost), "LOOP_DAY": "2026-12-28", "LOOP_NOW": "clock", "LOOP_SLEEP": "fakesleep", "GITHUB_TOKEN": "x", "GITHUB_REPOSITORY": "x/x"}, capture_output=True, text=True, timeout=120)
        log = open(os.path.join(w, "log")).read().split("\n")
        return r, [x.split()[1] for x in log if x.startswith("intraday")], log.count("publish")

    def test_days(self):
        """五種日子同時模擬（每種各自的假時鐘與資料夾）"""
        cases = {"快": (0, "08:52", 100), "慢": (0, "08:52", 260), "重啟": (0, "13:52", 170), "休市": (3, "08:52", 170), "沒回應": (1, "08:52", 170)}
        with ThreadPoolExecutor(5) as ex:
            res = dict(zip(cases, ex.map(lambda a: self.run_day(*a), cases.values())))
        for n in ("快", "慢"):
            r, t, pub = res[n]
            self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(t[0], "09:21"); self.assertEqual(pub, len(t))
            self.assertFalse([x for x in t if "13:50" <= x < "13:55"]); self.assertTrue("13:55" <= t[-1] < "14:03", t[-3:]); self.assertGreater(len(t), 30)
        self.assertEqual(res["重啟"][1][0], "13:55", "13:52 才被重新啟動：等到 13:55 再跑")
        r, t, pub = res["休市"]; self.assertEqual((r.returncode, pub), (0, 0)); self.assertIn("視為休市", r.stdout); self.assertTrue("10:03" <= t[-1] <= "10:08", t[-1])
        r, t, pub = res["沒回應"]; self.assertNotIn("視為休市", r.stdout); self.assertGreaterEqual(t[-1], "13:55", "來源沒回應不可以當成休市提早結束")


if __name__ == "__main__":
    unittest.main()
