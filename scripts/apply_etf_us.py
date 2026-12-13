"""把使用者試算表分頁「ETF清單_美股」寫進 Cloudflare KV（state/etf_us.csv），不進公開的 GitHub。
用法：apply_etf_us.py <試算表內容.json>   （get_values 的二維陣列，欄位：代號、名稱、分類）
少於 30 檔就拒絕（避免讀壞清單把它清空）。印出新增／移除檔數（不印代號，美股資料不外露）。"""
import csv, io, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_groups as AG


def parse(rows):
    out, seen = [], set()
    for r in rows[1:]:
        c = str(r[0]).strip().upper() if r else ""
        if re.fullmatch(r"[A-Z][A-Z0-9.\-]{0,7}", c) and c not in seen:
            seen.add(c); out.append((c, str(r[1]).strip() if len(r) > 1 else c, (str(r[2]).strip() if len(r) > 2 else "") or "其他"))
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    new = parse(json.load(open(sys.argv[1], encoding="utf-8")))
    if len(new) < 30:
        sys.exit(f"ETF 清單只讀到 {len(new)} 檔，少於 30，不更新")
    acc = AG.account()
    old_b = AG.cf("GET", f"/accounts/{acc}" + AG.kv_key("state/etf_us.csv"))
    old = {r["代號"] for r in csv.DictReader(io.StringIO(old_b.decode("utf-8", "replace")))} if old_b.startswith("代號".encode()) else set()
    buf = io.StringIO(); w = csv.writer(buf, lineterminator="\n"); w.writerow(["代號", "名稱", "分類"]); w.writerows(new)
    d = json.loads(AG.cf("PUT", f"/accounts/{acc}" + AG.kv_key("state/etf_us.csv"), buf.getvalue().encode("utf-8")))
    if not d.get("success"):
        sys.exit(f"寫入 KV 失敗：{d.get('errors')}")
    cur = {c for c, _, _ in new}
    print(f"ETF 清單：{len(new)} 檔；新增 {len(cur - old)} 檔；移除 {len(old - cur)} 檔")
