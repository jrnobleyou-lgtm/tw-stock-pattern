"""外部行情來源的網址基底，全放環境變數（GitHub 機密設定／本機環境），程式碼與紀錄都不寫來源名稱。
SRC_CHART：日／分／小時 K 的路徑基底（後面接代號）；SRC_SPARK：多檔迷你走勢；SRC_RSS：新聞 RSS 基底。"""
import os


def base(name):
    v = (os.environ.get(name) or "").strip()
    if not v:
        raise SystemExit(f"缺少來源設定 {name}（請到 GitHub 專案的機密設定加入）")
    return v
