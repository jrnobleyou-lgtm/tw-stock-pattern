"""電金強弱小時線即時補棒：Worker 的 txBucket（時間歸小時）與 txMergeBar（小時棒合成）固定檢查。"""
import json, re, subprocess, unittest
from pathlib import Path

W = (Path(__file__).resolve().parents[2] / "site" / "worker.js").read_text(encoding="utf-8")

def run(js):
    src = ""
    for name in ("txBucket", "txMergeBar"):
        m = re.search(r"function %s\(.*?\n}\n" % name, W, re.S)
        assert m, name
        src += m.group(0)
    out = subprocess.run(["node", "-e", src + js], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)

class TxLive(unittest.TestCase):
    def test_bucket_same_day(self):
        # 台灣 2026-12-15 21:28:06 = UTC 13:28:06；報價 21:28:00 → 20261215 21
        r = run('const now=Date.UTC(2026,11,15,13,28,6);console.log(JSON.stringify(txBucket("20261215","212800",now)))')
        self.assertEqual(r["k"], "20261215 21"); self.assertLess(r["age"], 60)

    def test_bucket_cross_midnight(self):
        # 台灣 12/16 00:00:20，報價 23:59:50（還是 12/15）→ 20261215 23
        r = run('const now=Date.UTC(2026,11,15,16,0,20);console.log(JSON.stringify(txBucket("20261216","235950",now)))')
        self.assertEqual(r["k"], "20261215 23"); self.assertLess(r["age"], 60)

    def test_bucket_stale(self):
        # 現在台灣 14:20、報價 13:44:59（日盤收盤）→ 距今超過 15 分鐘，Worker 會略過
        r = run('const now=Date.UTC(2026,11,15,6,20,0);console.log(JSON.stringify(txBucket("20261215","134459",now)))')
        self.assertEqual(r["k"], "20261215 13"); self.assertGreater(r["age"], 900)

    def test_bucket_bad(self):
        self.assertIsNone(run('console.log(JSON.stringify(txBucket("x","abc",Date.now())))'))

    def test_merge_first_and_update(self):
        r = run('let a=txMergeBar(null,null,100,105,95);a=txMergeBar(a.row,a.m,102,105,95);console.log(JSON.stringify(a))')
        self.assertEqual(r["row"], {"o": 100, "h": 102, "l": 100, "c": 102})  # 第一次沒有上一筆累計，不能把整段高低算進這一小時

    def test_merge_new_extreme_between_samples(self):
        # 兩次取樣之間整段最高從 105 變 110 → 這一小時的高要補成 110
        r = run('let a=txMergeBar(null,{ch:105,cl:95},100,105,95);a=txMergeBar(a.row,a.m,103,110,95);console.log(JSON.stringify(a))')
        self.assertEqual(r["row"]["h"], 110); self.assertEqual(r["row"]["l"], 100)

    def test_merge_session_reset(self):
        # 換時段：累計高低變小（日盤 110/95 → 夜盤 100/99）→ 視為重設，不補
        r = run('const a=txMergeBar({o:100,h:101,l:99,c:100},{ch:110,cl:95},100,100,99);console.log(JSON.stringify(a))')
        self.assertEqual(r["row"]["h"], 101); self.assertEqual(r["m"], {"ch": 100, "cl": 99})

if __name__ == "__main__":
    unittest.main()
