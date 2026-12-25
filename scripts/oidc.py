"""GitHub Actions 身分憑證（11/26）：呼叫自家 Worker 的 /api/mis2 時帶上，Worker 用它確認是本專案 main 分支的工作流程。
憑證約 5 分鐘到期，所以每次呼叫都重新取。不在 Actions 裡（沒有環境變數）就回空，照舊不帶。"""
import os, urllib.request, json

def auth_headers(audience="tw-stock-us"):
    u, t = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"), os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
    if not (u and t):
        return {}
    try:
        rq = urllib.request.Request(u + "&audience=" + audience, headers={"Authorization": "Bearer " + t})
        return {"Authorization": "Bearer " + json.loads(urllib.request.urlopen(rq, timeout=20).read().decode())["value"]}
    except Exception as e:
        print("  取 GitHub 身分憑證失敗（照舊不帶）：", repr(e)[:80])
        return {}
