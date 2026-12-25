"""盤中程式共用的抓價：向自己網站的 /api/mis2 分批取報價（約晚 20 分鐘），一批一批依序問、不同時問。"""
import json, os, time, urllib.request
from oidc import auth_headers

SIZE = 45                                             # 伺服器一次最多處理 45 檔


def get_batch(site, chs):
    req = urllib.request.Request(site + "/api/mis2?ex_ch=" + "%7C".join(chs), headers={"User-Agent": "Mozilla/5.0", **auth_headers()})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8")).get("msgArray") or []


def fetch_all(site, chs, budget=240, get=get_batch, clock=time.time):
    """chs＝['tse_2330.tw', ...]。先整份問一遍，沒拿到的再用小批（20 檔）補問一次；連續 5 批失敗或超過時間就停。回傳報價列"""
    t0, out, got, bad, n = clock(), [], set(), 0, 0
    key = lambda x: x.split("_")[1].split(".")[0].upper()
    for size in (SIZE, 20):
        todo = [x for x in chs if key(x) not in got]
        for i in range(0, len(todo), size):
            if bad >= 5 or clock() - t0 > budget:
                print(f"停止抓取（{'來源連續失敗' if bad >= 5 else '時間用完'}），還缺 {sum(key(x) not in got for x in chs)} 檔"); return out
            try:
                rows = get(site, todo[i:i + size]); bad = 0
            except Exception as e:
                bad += 1; print("  這批沒拿到", repr(e)[:80]); continue
            n += 1
            for m in rows:
                if key("_" + str(m.get("c", ""))) not in got:
                    got.add(key("_" + str(m.get("c", "")))); out.append(m)
    print(f"抓到 {len(got)}／{len(chs)} 檔，{n} 批、{clock() - t0:.0f} 秒")
    return out


def pos(x):
    try:
        v = float(str(x).replace(",", ""))
        return v if v > 0 else None
    except ValueError:
        return None


def bar(m):
    """一列報價 → (日期, 時間, 開, 高, 低, 收, 量〔股〕)；今天還沒成交或缺價回 None"""
    d, o, c = str(m.get("d", "")), pos(m.get("o")), pos(m.get("z"))
    if len(d) != 8 or not o or not c:
        return None
    return f"{d[:4]}-{d[4:6]}-{d[6:]}", str(m.get("t", "")), o, max(pos(m.get("h")) or 0, o, c), min(pos(m.get("l")) or 1e18, o, c), c, int((pos(m.get("v")) or 0) * 1000)


def cap_hms(hms, now_hm):
    """報價約晚 20 分鐘：13:55 以前開始抓的那一輪，還不是每一檔都有收盤價，時間最多標 13:29（標 13:30＝全部是收盤價）"""
    return "13:29" if hms >= "13:30" and "09:00" <= now_hm < "13:55" else hms
