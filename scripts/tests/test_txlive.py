"""電金強弱小時線即時補棒：txlive.py（一分鐘走勢→整點棒）與 Worker 的 txRowsOk／jobsAt 固定檢查。"""
import json, re, subprocess, sys, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import txlive  # noqa: E402

W = (ROOT / "site" / "worker.js").read_text(encoding="utf-8")
TW = timezone(timedelta(hours=8))


def node(names, js):
    src = ""
    for name in names:
        m = re.search(r"function %s\(.*?\n}\n" % name, W, re.S)
        assert m, name
        src += m.group(0)
    out = subprocess.run(["node", "-e", src + js], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


class LiveEvents(unittest.TestCase):
    """12/16 即時訊號：只用收滿的柱子、舊事件不補發、同一份輸入結果一致。"""
    def _rows(self, n, shift):
        import txh_signal as T
        raw = json.loads((ROOT / "data" / "txh_raw.json").read_text())
        ks = sorted(raw["TX"])
        return raw, ks

    def test_unclosed_bar_and_stale_events_not_emitted(self):
        import txh_signal as T
        raw = json.loads((ROOT / "data" / "txh_raw.json").read_text())
        ks = sorted(raw["TX"])
        ev = T.detect(*T.series(raw))
        # 現在時間設在最後一根柱子之後 5 小時：所有事件都超過 40 分鐘，不能補發
        last = datetime.strptime(ks[-1], "%Y%m%d %H").replace(tzinfo=TW)
        out = txlive.live_events([], [], last + timedelta(hours=5, minutes=20))
        self.assertEqual([e for e in out if not e["key"].startswith("night|")], [])

    def test_text_format(self):
        e = {"type": "weak", "to": "綠", "bar": "20260105 09", "v": 0.42, "S": 0.6, "px": 23150.0, "also": ["extreme"]}
        t = txlive.text_of(e)
        self.assertIn("即將翻綠", t); self.assertIn("🔴→🟢", t); self.assertIn("準確度未驗證", t); self.assertIn("10:00", t)

    def test_bar_end(self):
        self.assertEqual(txlive.bar_end("20260105 13").strftime("%H:%M"), "13:45")
        self.assertEqual(txlive.bar_end("20260105 08").strftime("%H:%M"), "09:00")


class Build(unittest.TestCase):
    def test_label_is_minute_end(self):
        # 15:01 這根其實是 15:00–15:01，16:00:00 那根屬於 15 點
        now = datetime(2026, 12, 15, 22, 0, tzinfo=TW)
        tk = [["150100", "10", "12", "9", "11", "1"], ["155900", "11", "13", "10", "12", "1"], ["160000", "12", "15", "8", "9", "1"], ["160100", "9", "9", "9", "9", "1"]]
        h = txlive.hourly(txlive.assign_dates(tk, now))
        self.assertEqual(h["20261215 15"], [10, 15, 8, 9])
        self.assertEqual(h["20261215 16"], [9, 9, 9, 9])

    def test_cross_midnight(self):
        # 現在台灣 12/16 00:30：23:59 那根還是 12/15，00:10 是 12/16
        now = datetime(2026, 12, 16, 0, 30, tzinfo=TW)
        tk = [["235800", "1", "1", "1", "1", "1"], ["001000", "2", "2", "2", "2", "1"]]
        b = txlive.assign_dates(tk, now)
        self.assertEqual(b[0][0].strftime("%Y%m%d %H%M"), "20261215 2357")
        self.assertEqual(b[1][0].strftime("%Y%m%d %H%M"), "20261216 0009")

    def test_after_session_next_morning(self):
        # 隔天早上 06:00，夜盤最後一根 04:59 還是「今天」凌晨，第一根 15:01 是昨天
        now = datetime(2026, 12, 16, 6, 0, tzinfo=TW)
        tk = [["150100", "1", "1", "1", "1", "1"], ["045900", "2", "2", "2", "2", "1"]]
        b = txlive.assign_dates(tk, now)
        self.assertEqual(b[0][0].strftime("%Y%m%d"), "20261215")
        self.assertEqual(b[1][0].strftime("%Y%m%d"), "20261216")

    def test_stale_weekend_session_skipped(self):
        # 週一 14:56，期交所還留著週五夜盤（報價日期週五）→ 日期對不上（差 2 天），略過
        now = datetime(2026, 12, 14, 14, 56, tzinfo=TW)       # 週一
        tk = [["150100", "1", "1", "1", "1", "1"], ["045900", "2", "2", "2", "2", "1"]]
        def fetch(mt, cid):
            return ("%sL6-M" % cid, "20261211", tk) if mt == 1 else (None, "", [])
        self.assertEqual(txlive.build(now, fetch), [])

    def test_ef_use_last_trade_and_tx_full(self):
        now = datetime(2026, 12, 15, 15, 45, tzinfo=TW)       # 最後一根 15:41 結束，距今 4 分鐘＝正在交易
        def fetch(mt, cid):
            if mt == 0:
                return (None, "", [])
            if cid == "TXF":
                return ("TXFL6-M", "20261215", [["150100", "10", "12", "9", "11", "1"], ["154000", "11", "11", "10", "11", "1"]])
            if cid == "FXF":
                return ("FXFL6-M", "20261215", [["151000", "50", "50", "50", "50", "1"], ["154000", "51", "51", "51", "52", "1"]])
            return ("EXFL6-M", "20261215", [])
        r = txlive.build(now, fetch)
        self.assertEqual(r, [{"k": "20261215 15", "o": 10.0, "h": 12.0, "l": 9.0, "c": 11.0, "f": 52.0}])

    def test_sparse_products_not_dropped_by_freshness(self):
        # 夜盤 02:30：大台正在交易；金融期最後一筆是昨晚 21:36（5 小時前）、電子期 23:59 與 00:00 標籤各一筆 → 都要收，且日期正確
        now = datetime(2026, 12, 16, 2, 30, tzinfo=TW)
        txf = [["150100", "10", "12", "9", "11", "1"], ["213700", "11", "11", "11", "11", "1"], ["235900", "11", "11", "11", "11", "1"], ["000000", "12", "12", "12", "12", "1"], ["000500", "12", "12", "12", "12", "1"], ["022900", "13", "14", "12", "13", "1"]]
        fxf = [["213600", "2870", "2870", "2870", "2870", "1"]]
        exf = [["235900", "2240", "2240", "2240", "2240", "1"], ["000100", "2250", "2250", "2250", "2250", "1"]]
        def fetch(mt, cid):
            if mt == 0: return (None, "", [])
            return ("%sL6-M" % cid, "20261215", {"TXF": txf, "FXF": fxf, "EXF": exf}[cid])
        r = {x["k"]: x for x in txlive.build(now, fetch)}
        self.assertEqual(r["20261215 21"]["f"], 2870.0)
        self.assertEqual(r["20261215 23"]["e"], 2240.0)       # 23:59 標籤 = 23:58–23:59 → 23 點
        self.assertEqual(r["20261216 00"]["e"], 2250.0)       # 00:01 標籤 = 00:00–00:01 → 16 日 00 點

    def test_monday_morning_old_friday_night_with_saturday_date(self):
        # Opus 審查必改：週一 09:00 期交所還留著週五夜盤，報價日期寫週六（差 1 天），照樣不能收
        now = datetime(2026, 12, 14, 9, 0, tzinfo=TW)
        tk = [["150100", "1", "1", "1", "1", "1"], ["045900", "2", "2", "2", "2", "1"]]
        fetch = lambda mt, cid: ("%sL6-M" % cid, "20261212", tk)
        self.assertEqual(txlive.build(now, fetch), [])

    def test_midweek_holiday_old_session_skipped(self):
        # 週三休市、週四 09:00 日盤剛開前還留著週二日盤（報價日期週三）→ 最後一根 13:45 距今太久，不收
        now = datetime(2026, 12, 17, 8, 50, tzinfo=TW)
        tk = [["084600", "1", "1", "1", "1", "1"], ["134500", "2", "2", "2", "2", "1"]]
        fetch = lambda mt, cid: ("%sL6-F" % cid, "20261216", tk) if mt == 0 else (None, "", [])
        self.assertEqual(txlive.build(now, fetch), [])

    def test_just_after_close_still_collected(self):
        # 13:55 的收尾那輪，最後一根 13:45 結束，距今 10 分鐘 → 要收
        now = datetime(2026, 12, 15, 13, 55, tzinfo=TW)
        tk = [["134400", "1", "2", "1", "2", "1"], ["134500", "2", "2", "2", "2", "1"]]
        fetch = lambda mt, cid: ("%sL6-F" % cid, "20261215", tk) if (mt == 0 and cid == "TXF") else (None, "", [])
        self.assertEqual([r["k"] for r in txlive.build(now, fetch)], ["20261215 13"])


class Worker(unittest.TestCase):
    def test_rows_filter(self):
        rows = [{"k": "20261215 21", "o": 100, "h": 105, "l": 95, "c": 102, "e": 2000, "f": None},
                {"k": "bad", "o": 1, "h": 1, "l": 1, "c": 1},
                {"k": "20261215 25", "o": 1, "h": 1, "l": 1, "c": 1},
                {"k": "20261215 22", "o": 100, "h": 90, "l": 95, "c": 102},       # 高低不合理 → 價格欄清空，只保留 e/f
                {"k": "20261215 23", "o": -5, "h": 1, "l": 1, "c": 1, "e": 2100}]
        r = node(["txRowsOk"], "console.log(JSON.stringify(txRowsOk(%s)))" % json.dumps(rows))
        self.assertEqual([x["k"] for x in r], ["20261215 21", "20261215 22", "20261215 23"])
        self.assertEqual(r[0]["h"], 105); self.assertIsNone(r[1]["h"]); self.assertEqual(r[2]["e"], 2100)

    def test_jobs_windows(self):
        def jobs(y, mo, d, h, mi):                     # 台灣時間 → UTC → jobsAt
            t = datetime(y, mo, d, h, mi, tzinfo=TW).astimezone(timezone.utc)
            return node(["jobsAt"], "console.log(JSON.stringify(jobsAt(new Date(%d))))" % (t.timestamp() * 1000))
        has = lambda *a: "txlive.yml" in jobs(*a)
        self.assertTrue(has(2026, 12, 15, 21, 30))     # 週二夜盤
        self.assertTrue(has(2026, 12, 16, 2, 10))      # 週三凌晨（週二夜盤）
        self.assertTrue(has(2026, 12, 15, 10, 0))      # 日盤
        self.assertFalse(has(2026, 12, 15, 14, 0))     # 收盤空檔
        self.assertFalse(has(2026, 12, 15, 7, 0))      # 盤前
        self.assertTrue(has(2026, 12, 19, 3, 0))       # 週六凌晨（週五夜盤）
        self.assertFalse(has(2026, 12, 19, 21, 0))     # 週六晚上沒有夜盤
        self.assertFalse(has(2026, 12, 14, 3, 0))      # 週一凌晨（週日沒有夜盤）
        self.assertFalse(has(2026, 12, 15, 21, 35))    # 只在整 10 分

    def test_txwin(self):
        def win(y, mo, d, h, mi):
            t = datetime(y, mo, d, h, mi, tzinfo=TW).astimezone(timezone.utc)
            r = node(["txWin"], "console.log(JSON.stringify(txWin(%d)))" % (t.timestamp() * 1000))
            return None if r is None else datetime.fromtimestamp(r / 1000, TW).strftime("%m%d %H:%M")
        self.assertEqual(win(2026, 12, 15, 10, 0), "1215 08:45")      # 日盤
        self.assertEqual(win(2026, 12, 15, 21, 0), "1215 14:55")      # 夜盤（當天）
        self.assertEqual(win(2026, 12, 16, 2, 0), "1215 14:55")       # 夜盤跨午夜，開始時間算前一天
        self.assertIsNone(win(2026, 12, 15, 14, 0))                   # 收盤空檔
        self.assertIsNone(win(2026, 12, 14, 3, 0))                    # 週一凌晨沒有夜盤
        self.assertEqual(win(2026, 12, 19, 3, 0), "1218 14:55")       # 週六凌晨（週五夜盤）
        self.assertIsNone(win(2026, 12, 19, 21, 0))                   # 週六晚上

    def test_pull_live(self):                          # 12/25 網站沒認出身分（pub）或連不上：回 None＝這輪不判斷訊號；真的沒資料才回空的
        import io
        from unittest import mock
        def get(body, ah):
            seen = {}
            def uo(rq, timeout=0): seen.update(rq.headers); return io.BytesIO(body.encode())
            with mock.patch.object(txlive.urllib.request, "urlopen", uo): return txlive.pull_live("https://x.test", ah), seen
        self.assertEqual(get('{"rows":[["a"]],"at":1}', {"Authorization": "Bearer x"})[0], [["a"]]); self.assertEqual(get('{"rows":[["a"]]}', {"Authorization": "Bearer x"})[1]["Authorization"], "Bearer x")
        self.assertIsNone(get('{"rows":[],"at":null,"pub":1}', {})[0]); self.assertEqual(get('{"rows":[],"at":5}', {})[0], []); self.assertIsNone(get("bad", {})[0])


if __name__ == "__main__":
    unittest.main()
