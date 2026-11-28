# 實驗：在 Colab 上微調「新聞上修／持平／下修」小模型（給在使用者電腦上的 Claude 讀）

使用者 11/27 要的：照「Claude × Google Colab 教學」那條路，在他的 Windows 電腦開 Colab A100 跑，不要繞去雲端機器。
**這是研究實驗，不是上線功能：不改網站、不推 main、不動排程、結果只回報給使用者。** 回覆一律用繁體中文白話，不夾英文句子。

## 目的
現在新聞判讀是免費 Gemini（flash-lite）逐篇判。想知道「自己微調的小模型」能不能跟 Gemini 的判斷一樣準，之後也許擺脫 Google 忙碌／額度。
雲端機器 11/27 先做了兩個粗略底線（100 篇）：**關鍵字規則與 Gemini 一致 70%、不微調的小模型特徵 64%**。微調要超過 70% 才有意義，最好接近 80%+，並且「下修」要抓得到。
資料量只有 100 篇太少，這次擴到約 1000 篇（下修取全部約 190 篇、上修 400、持平 400）。

## 前提（使用者已做）
- 使用者已在自己電腦登入 Colab（`colab --auth=oauth2 sessions`），有 Google AI Pro 每月額度。登入、付款、授權碼只有使用者能做，授權碼不要貼到對話。
- 本分支（`claude/keen-tesla-fzuzrw`）只用來放這份說明與 `scripts/research/news_ft/`；不要合併到 main。

## 步驟
1. 先看 `colab usage` 的餘額，A100 約 7 單位／小時，這次預估 20～30 分鐘；餘額不夠就停下來回報使用者。
2. 取得程式（使用者電腦沒有 git，不要裝；專案是公開的）：下載 `https://github.com/jrnobleyou-lgtm/tw-stock-pattern/archive/refs/heads/claude/keen-tesla-fzuzrw.zip`（PowerShell：`Invoke-WebRequest -Uri <網址> -OutFile repo.zip`，再 `Expand-Archive repo.zip .`），解壓後用裡面的資料夾當專案根目錄（要有 `scripts/news.py`、`scripts/research/news_ft/`）。
3. 抓樣本（本機，約 10～20 分鐘）：`pip install trafilatura`，Windows 先設 `PYTHONIOENCODING=utf-8`，再 `python scripts/research/news_ft/mk_sample.py --out sample.json`。
   結果印「存好 sample.json N」；N 若遠少於 1000（例如付費牆太多），照實回報並用現有的跑。**sample.json 有新聞內文，不可 commit 或推上 GitHub。**
4. 開機上傳訓練：照使用者交接包 `colab-claude-handoff` 的 `CLAUDE_COLAB.md` 與 scripts（含 Git Bash 要設 `MSYS_NO_PATHCONV=1`、exec 要 `--timeout 0`、程式每行立刻印 log）：
   `colab new -s ft1 --gpu A100` → `colab upload -s ft1 sample.json /content/sample.json` → 上傳 `scripts/research/news_ft/train_ft.py` → 在 VM 上跑 `python -u /content/train_ft.py --data /content/sample.json --out /content/runs`（VM 已有 transformers、scikit-learn，缺再 `pip install`）。
   跑法放在終端機分頁／用交接包的監看腳本，Claude 重開也不影響。訓練中改用 `colab download` 取 log，不要在訓練中再下 exec。
5. 看到 log 最後一行「完成」後：`colab download -s ft1 /content/runs/results.json results.json`，**然後一定 `colab stop -s ft1`，再 `colab usage` 確認每小時用量回到 0**。訓練中途出錯也要先下載最後存檔再關機。
6. 回報使用者（✅／❓ 格式、白話）：微調一致率 vs 關鍵字 70%（`results.json` 的 `ft_acc`、`kw_acc`）、下修／上修／持平各抓到幾篇（`ft_table`，列＝Gemini，欄＝模型）、用了多少額度與多久、建議（值得繼續／結案）。`results.json` 的 `pred` 有每篇預測，可挑幾篇判錯的下修給使用者看。

## 判斷標準
- 微調一致率 ≥ 80% 且下修抓得到一半以上：有希望，下一步談怎麼放（GitHub 排程沒有顯卡，要另外想）。
- 70～80%：跟簡單規則差不多，除非使用者很想擺脫 Gemini，不建議投入。
- < 70%：結案。
- 注意標準答案本身是 Gemini 判的，「一致」不等於「正確」；使用者若要更可靠，需要他抽查人工標註。

## 不要做
- 不要改 `scripts/news.py`、`site/`、排程；不要 push main；不要把 `sample.json`、權重、results 推上 GitHub（`.gitignore` 已排除 `sample*.json`、`runs/`）。
- 不要讀、印、搬使用者的 Colab 憑證。

## 進度與下一步（11/28 凌晨更新，新對話先讀這段）
- **結果**：全部 981 篇微調（hfl/chinese-roberta-wwm-ext）：隨機 5 折一致率 79.6%、時間切分（最近 197 篇）81.2%（關鍵字 73.1%），下修 18 篇抓到 16 篇。int8 量化一致率只剩 59%，不可用；改 fp32 ONNX（約 400MB，`model.tar.gz` 約 380MB），與原模型一致率 1.0。
- **速度**：GitHub 4 核處理器每篇約 0.12 秒、每天 2,200 篇約 4.5 分鐘，不需要顯卡，Colab 只用來訓練（T4 約 4 分鐘、約 0.15 單位，一個月一兩次）。Gemma（gemma-4-31b-it）實測也回 503 忙碌，不當備援；3.5-flash 備援已在 11/27 移除。
- **已做、在工作分支 `claude/keen-tesla-fzuzrw`（commit 926ef15，還沒 review、沒推 main）**：`scripts/nlp_small.py`（onnxruntime＋tokenizers，載不到模型就停用）、`news.py` 影子模式（Gemini 判成一篇一檔事件／法人的文章，小模型也判，只記一致率到 `daily.json` 的 `shadow`、`meta.json` 的 `shadow`，不顯示、不影響文章資料）、`news.yml`（裝套件、cache `nlp-model-nlp-v1`、用 `NLP_TOKEN` 從私人專案 `jrnobleyou-lgtm/tw-stock-model` 的 Release `nlp-v1` 下載 `model.tar.gz*`，多塊 `.part01…` 自動接回）、`scripts/tests/test_nlp_small.py`（109 項測試過）。
- **使用者已完成**：建私人專案 `tw-stock-model`、細部金鑰（只讀 Contents，365 天，約 2027-11-28 到期）、Secrets `NLP_TOKEN`。
- **還沒做（卡在使用者）**：把 `C:\temp\model.tar.gz`（379,857,243 位元組；OneDrive 裡那份同步失敗不要用）傳到 `tw-stock-model` 的 Release（tag `nlp-v1`，單檔上限 2GB；不行就傳 `C:\temp\model.tar.gz.part01～03`）。
- **上線步驟**：①確認 Release 有檔案→②用 `mp-code-review` 檢查影子模式改動→③非盤中推 main→④看下一輪 `news` 工作有下載模型、`meta.shadow.on=true`→⑤跑兩週看對帳（7 天一致率 ≥73%、下修召回率 ≥60% 才談正式分流；一致率過低自動停用）。正式分流、設定頁顯示對帳數字、去重（同事件只判一次）都還沒做，使用者要的方向＝「分流」（優先文章 Gemini、其餘小模型），小模型判的文章理由欄可空白。
- 使用者不願做人工標註、已選私人放模型。文章內文（`sample.json`）不可上 GitHub。
