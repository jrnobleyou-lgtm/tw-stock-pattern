"""研究快照的 KV 存取層（三種實作）：
- MemStore：測試用的假 KV，可模擬「寫到第 N 次失敗」「寫入後延遲才讀得到（最終一致）」「兩個寫入者交錯」。
- DirStore：本機資料夾當 KV（做本機整合測試與離線試跑，檔案內含私人資料，資料夾不進版控）。
- IngestStore：經 Worker /api/us-ingest 讀寫（GitHub 工作流程的 OIDC 身分；台股、美股用）。
- CfStore：經 Cloudflare API 讀寫（雲端排程用；五國與對照層用）。
只有 Budget 包裝會計數寫入次數（免費額度每天 1000 次），超過上限直接中止。
鐵則：這個檔案不印任何內容。"""
import os, sys, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class WriteBudgetExceeded(RuntimeError):
    pass


class Store:
    def get(self, key):
        raise NotImplementedError

    def put(self, key, data):
        raise NotImplementedError


class MemStore(Store):
    def __init__(self, fail_put_at=(), lag=0):
        self.d, self.writes, self.reads = {}, 0, 0
        self.fail_put_at = set(fail_put_at)       # 第幾次 put 要失敗（從 1 算起）
        self.lag = lag                            # 寫入後要再經過幾次「讀取」才看得到（模擬最終一致）
        self.pending = []                         # [(剩餘讀取次數, key, data)]
        self.log = []

    def _tick(self):
        self.reads += 1
        keep = []
        for left, k, v in self.pending:
            if left <= 1:
                self.d[k] = v
            else:
                keep.append((left - 1, k, v))
        self.pending = keep

    def get(self, key):
        self._tick()
        return self.d.get(key)

    def put(self, key, data):
        self.writes += 1
        if self.writes in self.fail_put_at:
            raise IOError("模擬寫入失敗")
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.log.append(key)
        if self.lag:
            self.pending.append((self.lag, key, data))
        else:
            self.d[key] = data

    def flush(self):
        for _, k, v in self.pending:
            self.d[k] = v
        self.pending = []


class DirStore(Store):
    def __init__(self, root):
        self.root = root
        self.writes = 0

    def _p(self, key):
        return os.path.join(self.root, key.replace("/", os.sep))

    def get(self, key):
        p = self._p(key)
        if not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            return f.read()

    def put(self, key, data):
        self.writes += 1
        p = self._p(key)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        os.replace(tmp, p)


class IngestStore(Store):
    """經 Worker /api/us-ingest。身分：GitHub OIDC（工作流程；不需要存金鑰）或本機環境變數 INGEST_KEY。內容不印出。
    （不 import us_sync：那個檔案在被 import 時就會依命令列參數執行主流程。）"""
    def __init__(self):
        import json, urllib.request, urllib.error
        self.json, self.rq, self.er = json, urllib.request, urllib.error
        self.site = os.environ.get("SITE_URL", "https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev").rstrip("/")
        self.api = self.site + "/api/us-ingest"

    def _headers(self):
        h = {"User-Agent": "Mozilla/5.0"}
        if os.environ.get("INGEST_KEY"):
            h["X-Ingest-Key"] = os.environ["INGEST_KEY"]
        elif os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"):
            import time
            c = getattr(self, "_tok", None)
            if c and c[1] > time.time():                     # 憑證快取 4 分鐘（重建月分片要讀約 31 次，不要每次重新申請）
                h["Authorization"] = c[0]
                return h
            req = self.rq.Request(os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=tw-stock-us", headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
            h["Authorization"] = "Bearer " + self.json.loads(self.rq.urlopen(req, timeout=30).read())["value"]
            self._tok = (h["Authorization"], time.time() + 240)
        else:
            raise RuntimeError("沒有上傳身分（INGEST_KEY 或 GitHub OIDC）")
        return h

    def get(self, key):
        try:
            return self.rq.urlopen(self.rq.Request(self.api + "?key=" + key, headers=self._headers()), timeout=60).read()
        except self.er.HTTPError as e:
            if e.code == 404:
                return None
            raise

    def put(self, key, data):
        import time
        data = data if isinstance(data, bytes) else data.encode("utf-8")
        for i in range(4):
            try:
                self.rq.urlopen(self.rq.Request(self.api + "?key=" + key, data=data, method="PUT", headers={**self._headers(), "Content-Type": "application/octet-stream"}), timeout=120).read()
                return
            except self.er.HTTPError as e:
                if e.code < 500 or i == 3:
                    raise
                time.sleep(3 * (i + 1))


class CfStore(Store):
    """經 Cloudflare API（金鑰由雲端環境自動帶入）。"""
    def __init__(self):
        import json, apply_groups as AG
        self.AG, self.json = AG, json
        self.acc = AG.account()

    def get(self, key):
        raw = self.AG.cf("GET", f"/accounts/{self.acc}" + self.AG.kv_key(key))
        if raw.startswith(b"{") and b'"success":false' in raw[:200].replace(b" ", b""):
            if b"10009" in raw[:300]:
                return None                       # key not found
            raise IOError("Cloudflare KV 讀取失敗")
        return raw or None

    def put(self, key, data):
        d = self.json.loads(self.AG.cf("PUT", f"/accounts/{self.acc}" + self.AG.kv_key(key), data if isinstance(data, bytes) else data.encode("utf-8")))
        if not d.get("success"):
            raise IOError("Cloudflare KV 寫入失敗")


class Budget(Store):
    """包住真正的 Store，計數寫入；超過上限就中止（不寫第 max_writes+1 次）。"""
    def __init__(self, inner, max_writes=10):
        self.inner, self.max_writes, self.writes, self.reads = inner, max_writes, 0, 0

    def get(self, key):
        self.reads += 1
        return self.inner.get(key)

    def put(self, key, data):
        if self.writes >= self.max_writes:
            raise WriteBudgetExceeded("單次快照寫入次數超過上限")
        self.writes += 1
        self.inner.put(key, data)


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode("utf-8")).hexdigest()
