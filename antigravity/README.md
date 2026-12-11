# Academic Research Skills for Google Antigravity（含台灣本土資源）

這是把 [Academic Research Skills（ARS）v3.24.5](https://github.com/Imbad0202/academic-research-skills)（作者 Cheng-I Wu，授權 CC BY-NC 4.0）改寫成 **Google Antigravity** 可用版本的**非官方改作**，另外新增兩個台灣本土資源 skill。原作的研究方法、查核規則、代理角色提示詞都完整保留在 `ars-runtime/`，改的是「怎麼在 Antigravity 裡載入與執行」。

> 授權：沿用 CC BY-NC 4.0（僅限非商業用途，須標示原作者）。改了哪些地方寫在 `ADAPTATION_NOTES.md`。本改作與原作者無關，也不是 Google 官方套件。

---

## 1. 資料夾結構

```
academic-research-skills-agy/
├── plugin.json              Antigravity 外掛清單
├── install.py               安裝程式（只用 Python 標準函式庫，Mac / Linux / Windows 都可）
├── README.md                本檔
├── ADAPTATION_NOTES.md      改作說明（英文，授權要求標示修改處）
├── LICENSE                  原作授權（CC BY-NC 4.0）
├── skills/                  23 個 Antigravity skill（每個都能用 /名稱 呼叫）
│   ├── deep-research/            深度研究（8 種模式）
│   ├── academic-paper/           論文寫作（規劃、大綱、摘要、文獻回顧、修訂、揭露聲明…）
│   ├── academic-paper-reviewer/  模擬期刊審稿（多位審稿人 + 主編）
│   ├── academic-pipeline/        研究 → 寫作 → 審查 → 修訂 → 定稿 全流程
│   ├── sr-screener/              系統性回顧文獻篩選（雙盲審 + 仲裁）
│   ├── ars-*/                    原本 16 個斜線指令，改成 skill（/ars-full、/ars-lit-review…）
│   ├── taiwan-literature/        【新增】台灣本土學術文獻
│   └── taiwan-policy-news/       【新增】台灣政府政策、新聞與天下雜誌 + 台灣–國際對照分析
├── agents/                  5 個子代理（subagent）
├── rules/ars-antigravity.md 執行 ARS skill 時的共通規則（model_decision 觸發）
├── ars-runtime/             原作完整內容（ARS_ROOT）＋ ANTIGRAVITY_ADAPTER.md、LARGE_FILES.md
└── runtime-overlay/         GitHub 版用：從原始碼重建 ars-runtime 時要覆蓋上去的改作檔
```

## 2. 安裝

需要 Python 3.10 以上。在這個資料夾裡執行：

| 想要的安裝方式 | 指令 |
|---|---|
| 全域外掛（所有專案都能用，建議） | `python3 install.py` |
| 只裝在某個專案（外掛形式） | `python3 install.py --scope workspace --workspace "你的專案路徑"` |
| 不用外掛、直接放 skills/agents/rules（如果你的 Antigravity 版本不讀外掛資料夾） | 在上面任一指令後加 `--layout loose` |
| 先看會做什麼 | 加 `--dry-run` |
| 覆蓋舊版 | 加 `--force` |
| 移除 | 同樣的 scope 加 `--uninstall` |

安裝位置（依 Antigravity 官方文件）：

- 外掛：全域 `~/.gemini/config/plugins/academic-research-skills-agy/`，專案 `<專案>/.agents/plugins/academic-research-skills-agy/`
- loose：全域 `~/.gemini/config/{skills,agents,rules}/` ＋ `~/.gemini/config/ars-runtime/`；專案 `<專案>/.agents/{skills,agents,rules}/` ＋ `<專案>/.agents/ars-runtime/`

也可以用 Antigravity CLI：`agy plugin install <這個資料夾的路徑>`。不過這樣不會把 ARS_ROOT 的絕對路徑寫進檔案，skill 會改用「skill 資料夾往上兩層的 ars-runtime」這個相對規則，一般也能運作；子代理則需要呼叫它的 skill 在提示裡給路徑（skill 已經寫好這一步）。

裝完後重新開 Antigravity 或開新對話（CLI 用 `/skills reload`）。在對話輸入 `/` 應該看得到 `deep-research`、`ars-lit-review`、`taiwan-literature` 等。

**選用：** ARS 的確定性檢查（引用查核、流程完整性等）是 Python 腳本。要用的話，自己執行
`python3 -m pip install -r <ARS_ROOT>/requirements-dev.txt`（安裝程式不會替你裝任何套件）。沒裝時 skill 會照原作的降級流程，回報哪一步沒跑，不會假裝通過。

### 登入需要帳號的資料庫（不用 .env、不存密碼）

華藝全文、HyRead、天下雜誌會員文章這類需要登入的來源，**請不要把帳號密碼寫進 `.env` 或任何設定檔讓程式自動登入**。原因：

- 華藝、HyRead 多半是學校的機構授權。用程式自動登入或大量下載，常違反資料庫的使用條款，可能讓整個學校的存取被暫停。
- 明文存放的帳密容易跟著專案資料夾、備份或 git 外流。

做法：

1. 在 Antigravity 內建的瀏覽器（代理用的那個瀏覽器）**自己手動登入一次**：
   - 華藝、HyRead：從學校圖書館的資料庫入口進去，或先連學校 VPN，再用學校帳號登入。
   - 天下雜誌、親子天下：用你自己的會員帳號登入。
2. 瀏覽器會保留登入狀態（cookie）。之後 `taiwan-literature`、`taiwan-policy-news` 這兩個 skill 會直接在已登入的頁面裡讀你看得到的內容，不需要你提供密碼。
3. 如果被登出（例如 cookie 過期、學校要求重新驗證），再手動登入一次就好。代理遇到登入頁會停下來請你處理，不會自己輸入帳密、建立帳號或送出表單。
4. 不想讓代理進入已登入頁面時，也可以自己檢索後**匯出 RIS**，交給 `taiwan-literature` 的 `ris-to-corpus` 轉成文獻庫格式。

使用時請維持一般閱讀的速度與數量，只摘要、少量引用，不要整批下載全文。

## 3. 怎麼用

- 直接用中文講需求，Antigravity 會依 skill 描述自動選：例如「幫我做生成式 AI 在高教評量的文獻回顧，要納入台灣本土文獻」。
- 或明確呼叫：`/deep-research`、`/academic-paper`、`/ars-full`、`/ars-reviewer`、`/taiwan-literature`、`/taiwan-policy-news`。
- 原作的 `[direct-mode]` 前綴、各模式、檢查點、誠信關卡都照舊。

## 4. 每個 skill 改了什麼

| Skill | 改作內容 |
|---|---|
| deep-research、academic-paper、academic-paper-reviewer、academic-pipeline、sr-screener | 原本 SKILL.md 有 34–71 KB，超過 Antigravity 單一 skill 24 KB 的預載上限。改成 ≤ 22 KB 的「路由＋具約束力的摘要」：保留原文一字不差的路由核心、所有模式、流程階段、代理名冊、所有 MUST/NEVER/關卡/失敗路徑；細節以「完整規格索引」（原文章節與行號）指向 `ars-runtime` 裡的原檔，執行某模式前先讀對應章節，兩者不一致時以原文為準。描述欄改成 ≤ 1,000 字元、加入繁中觸發詞與「不適用」說明。deep-research、academic-paper、academic-pipeline 加上「台灣本土資源」段落。 |
| 16 個 `ars-*` 指令 | Antigravity 已不建議用 workflows，官方建議改成 skill，所以每個指令都變成同名 skill（仍可用 `/ars-xxx` 呼叫）。「呼叫 Skill 工具」改為讀取對應 skill；`${CLAUDE_PLUGIN_ROOT}` 改為 ARS_ROOT；`$ARGUMENTS` 改為「指令後面打的文字」；Python 腳本改用絕對路徑。原本設定為只能手動觸發的指令，描述中註明「只在使用者明確輸入時執行」。 |
| 子代理 | 原作外掛公開的 4 個代理改成 Antigravity 子代理格式（`name`、`description`、`tools`、`model`、`subagent: true`、`mainAgent: false`），提示詞全文保留：`ars-research-architect`、`ars-synthesis`、`ars-report-compiler`、`ars-screening-reviewer`（只給 `read_file`，維持唯讀盲審）。另新增 `ars-role-runner`：可載入原作 43 個角色中任一個，在獨立情境執行（審稿小組並行、寫作/評估分離等）。 |
| sr-screener 腳本 | 兩處小修改：把 `ars-screening-reviewer` 認定為唯讀審查代理；自動產生的方法段落改寫為「在 Google Antigravity 中執行」。 |
| ars-runtime | 原作內容不動。新增 `ANTIGRAVITY_ADAPTER.md`（Claude Code 工具 → Antigravity 工具對照、子代理派送方式、盲審規則、來源欄位怎麼記）與 `LARGE_FILES.md`（56 個超過單次讀取上限的大檔，列出分段讀取的行號）。移除開發用的 evals、tests、audits、測試腳本等。 |

Claude Code → Antigravity 對照重點：`Read/Grep/Glob → read_file`、`Write → write_file`、`Edit → edit_file`、`Bash → run_command`、`WebSearch/WebFetch → search_web`、`Task/子代理 → invoke_subagent / define_subagent`、模型分級 `opus → pro`（判斷型角色不降到 `flash`）。

## 5. 台灣本土資源（新增）

### taiwan-literature：學術文獻

| 來源 | 狀態（2026-12-11 查核） | 需要登入嗎 |
|---|---|---|
| 華藝線上圖書館 Airiti Library | 網站正常；書目與摘要免費 | **全文需學校授權或付費會員** |
| ERICDATA 高等教育知識庫 | 紀錄頁可用 | 全文需付費/學校授權 |
| 國圖 臺灣期刊論文索引系統 TPI | 正常 | 檢索免費；會員功能需免費帳號 |
| 臺灣人文及社會科學引文索引 TCI-HSS | 正常 | 檢索免費 |
| 臺灣博碩士論文知識加值系統 NDLTD | 紀錄頁可用；論文可用 hdl.handle.net/11296/… 引用 | 檢索免費；全文看各校 |
| HyRead 臺灣全文資料庫 | 無法確認目前網址 | **只能透過學校 IP/圖書館** |
| 國家教育研究院 TERIC、Research@NAER、樂詞網 | 正常 | 免費 |
| 教育部 教育百科 | 正常 | 免費 |
| 政府研究資訊系統 GRB（含國科會計畫） | 只從搜尋索引確認 | 免費 |
| 政府出版品資訊網 GPI | 正常 | 免費 |
| TSSCI / THCI 核心期刊名單（國科會人社中心） | 官方頁面擋自動讀取，改從鏡像 PDF 整理 | 免費 |

- 附 `resources/tssci_2025_education.csv`：2025 年名單教育學門 73 種期刊 ＋ 3 種心理學 TSSCI（機器協助轉錄，**做決定前請對照官方 PDF**）。例如 1 級：教育研究集刊、教育科學研究期刊、教育實踐與研究、當代教育研究季刊、課程與教學季刊、科學教育學刊、教育研究與發展期刊、教育與心理研究；2 級：數位學習科技期刊。TSSCI 只當品質訊號，不取代評讀。
- 附 `scripts/tw_lit_tools.py`：產生各資料庫檢索網址、查 DOI 註冊機構、比對期刊是否在 TSSCI/THCI 名單、把 RIS 匯出檔轉成 ARS 文獻庫格式、跨來源去重。
- 查到的重點：華藝的 DOI（如 10.6209、10.6173、10.6151）註冊在 **Airiti**，Crossref 查不到，ARS 原本的查核會判成「無法解析」。改作後的規則是：查不到不等於捏造，要到華藝/國圖/NDLTD 的原紀錄確認存在；確認不了仍然不能放進報告。另外發現 Crossref 有一筆台灣教育期刊的作者順序錯位一人、OpenAlex 照抄，所以作者資料要以原紀錄為準。

### taiwan-policy-news：政府政策、新聞與台灣–國際對照

- **已確認可用的 RSS**：教育部即時新聞、電子布告欄、即時新聞澄清、出版品（含教育統計國際比較）、教育部英文新聞；行政院本院新聞、**部會新聞（涵蓋所有部會）**、院會決議；國科會新聞稿與公告；國發會新聞稿與重大政策；數位發展部英文新聞（開放資料 XML）；中央社生活類（教育新聞歸在這裡）；報導者。
- **沒有 RSS、用網頁**：國家教育研究院最新消息、教育部統計處、天下雜誌、親子天下（教育現場）。
- **天下雜誌會員內容**：你自己在 Antigravity 的瀏覽器（或你自己的瀏覽器）登入，代理只讀你登入後看得到的文章；代理**不會**索取、輸入或儲存帳密，不繞過付費牆，不大量抓取，只摘要並以 APA 7 引用、少量引文。
- 每筆資料標註證據類型：`[GOV-RELEASE]`、`[GOV-DOC]`、`[GOV-STAT]`、`[NEWS]`、`[NEWS-PAYWALLED]`、`[OPINION]` 等，並區分政策是「宣布／編列預算／施行／已實施／已評估」。新聞與政策稿屬灰色文獻，不會被當成同儕審查證據。
- **台灣–國際對照分析**：把台灣政策/新聞/本土研究的主題，和 deep-research 找到的國際文獻並列，分成「共同需求／台灣特有／國際才有／落差或張力」，每格都要能追溯到來源，最後寫出對你研究問題的意涵。可在 deep-research 的綜整階段選用。
- 附 `scripts/tw_policy_feeds.py`：列出來源、抓 RSS（可設日期與關鍵字）、查 data.gov.tw 資料集。

### 需要你自己登入的步驟（做法見第 2 節「登入需要帳號的資料庫」）

- 華藝全文、HyRead、學校訂閱的資料庫：請連學校 VPN／圖書館代理，或在 Antigravity 瀏覽器自己登入；代理會把精確的檢索式給你，或讀你登入後的畫面，也可以由你匯出 RIS 再交給代理匯入。
- 天下雜誌／親子天下會員文章：你自己登入。
- 代理在任何情況下都不會替你登入、建立帳號或送出表單。

## 6. 已知限制

1. **寫入範圍守門 hook 沒有移植**：Antigravity 的 hook 收到的資料不會說是哪個子代理在寫檔，沒辦法區分角色。各代理檔內的 Phase Boundary 規範仍有效（原作中，內嵌執行的角色本來就是靠這一層）。
2. **sr-screener 的 Workflow 工具**是 Claude Code 專屬；改用原作內建的 `--emit-prompts` 路線，每份提示派一個新的子代理。流程中自動重試與同輪仲裁要手動重新產生待辦。批次大小建議設約 40,000 字元以符合讀取上限。
3. **跨模型查核**：Antigravity 本身是 Gemini，若要「不同模型家族」交叉查核，請設定非 Gemini 的 `ARS_CROSS_MODEL`（需要該服務的 API 金鑰）。
4. 原作的 SessionStart 載入提示、更新提醒、以 `claude` CLI 執行的校準測試腳本沒有移植（不是一般使用流程）。
5. 「長對話壓縮後檢查執行紀錄」這類依賴 Claude Code 行為的觸發點，在 Antigravity 可能沒有對應訊號。
6. 台灣來源的網址樣式與匯出格式，部分只從圖書館說明或搜尋索引確認，未在網站上實際看到（各 skill 的 `references/source_registry.md` 有「無法確認」清單）。本次建置環境的網路代理擋掉台灣政府與媒體網站，兩支腳本的實際連線沒有測到（離線與模擬伺服器測試都通過），第一次使用時請先各跑一次 `fetch` / `search-urls`。
7. Antigravity 規格來自 2026 年 12 月的官方文件（skills、subagents、plugins、hooks、rules、Claude Code 遷移指南）。官方標示 workflows 已淘汰；外掛資料夾在 IDE 擴充套件上的載入方式文件沒寫清楚，遇到不載入時請改用 `--layout loose`。

## 7. 授權與致謝

原作：Academic Research Skills © 2026 Cheng-I Wu，CC BY-NC 4.0。本改作同樣以 CC BY-NC 4.0 釋出，僅供非商業使用。
