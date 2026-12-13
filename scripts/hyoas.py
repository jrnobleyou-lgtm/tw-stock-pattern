"""高收益債 OAS 利差（12/13 使用者要求；只放美股管理者頁。資料條款：只限內部使用、不得重製 → 只存 KV、不進公開 GitHub／紀錄）。
來源網址放機密設定 SRC_HYOAS（程式、文件不寫來源名稱）。輸出 site/us/oas.json：{"asof","rows":[[日期,利差%]…近 3 年]}。
失敗（讀不到、少於 500 筆、最新日太舊）不寫檔、結束代碼 1。"""
import csv, datetime, io, json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from srcs import base

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse(text):
    out = []
    for r in list(csv.reader(io.StringIO(text)))[1:]:
        try:
            out.append([r[0], round(float(r[1]), 2)])
        except Exception:
            continue                                 # 假日以「.」表示沒有資料
    return out


if __name__ == "__main__":
    b = urllib.request.urlopen(urllib.request.Request(base("SRC_HYOAS"), headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
    rows = parse(b)
    cut = (datetime.date.today() - datetime.timedelta(days=1100)).isoformat()
    rows = [r for r in rows if r[0] >= cut]
    if len(rows) < 500:
        sys.exit("資料筆數不足")
    if (datetime.date.today() - datetime.date.fromisoformat(rows[-1][0])).days > 10:
        sys.exit("資料太舊")
    os.makedirs(os.path.join(ROOT, "site", "us"), exist_ok=True)
    json.dump({"asof": rows[-1][0], "rows": rows}, open(os.path.join(ROOT, "site", "us", "oas.json"), "w"), separators=(",", ":"))
    print("OAS", len(rows), "筆")
