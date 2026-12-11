# Academic Research Skills for Google Antigravity（含台灣本土資源）

> **來源與授權**
> - 本專案改作自 **Cheng-I Wu** 的 [Academic Research Skills（ARS）](https://github.com/Imbad0202/academic-research-skills) v3.24.5（upstream commit `82eb8c1`）。
> - 原作授權為 [CC BY-NC 4.0（姓名標示－非商業性 4.0 國際）](https://creativecommons.org/licenses/by-nc/4.0/deed.zh-hant)，本改作沿用同一授權：**僅限非商業用途**，使用、轉載或再改作時請標示原作者與本改作。
> - **本改作有修改原作**：改了哪些檔案、新增與移除了什麼，逐項列在 [`ADAPTATION_NOTES.md`](ADAPTATION_NOTES.md)。
> - 這是非官方改作，與原作者及 Google 無關。原作的 `LICENSE`、`NOTICE.md`、`THIRD_PARTY.md`、`CITATION.cff` 都保留在原作檔案中（repo 根目錄，或外掛資料夾的 `ars-runtime/`）。

這個專案把 ARS 改成 **Google Antigravity** 可以直接使用的外掛，另外新增兩個台灣本土資源 skill。原作的研究方法、查核規則和代理角色提示詞都完整保留，改的是在 Antigravity 裡怎麼載入和執行。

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

### 建議做法：clone 之後用 `install.py` 安裝

需要 git 和 Python 3.10 以上。`install.py` 只用 Python 內建功能，不會安裝任何套件。

```bash
git clone https://github.com/Richie1129/academic-research-skills-antigravity
cd academic-research-skills-antigravity
python3 antigravity/install.py
agy plugin validate ~/.gemini/config/plugins/academic-research-skills-agy
```

- 第三行把外掛裝到 `~/.gemini/config/plugins/academic-research-skills-agy/`，所有專案都能用（App、IDE、CLI 都讀這個位置）。它會組出完整的外掛資料夾，再把原作檔案的**絕對路徑**寫進每個 skill 和子代理。
- 第四行是 Antigravity 官方的驗證指令，會檢查 `plugin.json`、skill 與子代理能不能被找到。加 `--strict` 時，警告也會讓它失敗。
- 我在模擬的安裝目錄裡實際跑過安裝、移除和兩種安裝形式，都正常。這個環境沒有 `agy` 指令，所以**驗證指令沒有實際跑過**。

其他選項：

| 想要的安裝方式 | 指令 |
|---|---|
| 只裝在某個專案（App、IDE 用） | `python3 antigravity/install.py --scope workspace --workspace "你的專案路徑"` |
| 在某個專案的 **CLI** 使用 | 加 `--layout loose`（見下方說明） |
| 先看會做什麼／覆蓋舊版 | 加 `--dry-run`／加 `--force` |
| 移除 | 用同樣的設定再加 `--uninstall` |

**`--layout loose` 是什麼：** 不以外掛形式安裝，而是把 skills、子代理和規則直接放進 Antigravity 的一般自訂目錄（全域 `~/.gemini/config/{skills,agents,rules}/`，專案 `<專案>/.agents/{skills,agents,rules}/`），原作檔案放在同一層的 `ars-runtime/`。官方文件寫明 App 和 IDE 會讀專案裡的 `.agents/plugins/`，但 CLI 的說明只提到全域的 `~/.gemini/config/plugins/`。所以如果要在某個專案裡用 CLI，請用 `--scope workspace --layout loose`，因為 CLI 文件確定會讀專案的 `.agents/skills/`。

### 為什麼不能直接 `agy plugin install` 這個 GitHub 網址

官方文件說 `agy plugin install` 可以接 GitHub 網址，但外掛必須是一個自給自足的資料夾：`plugin.json`、`skills/`、`agents/`、`rules/` 都要在資料夾最上層。這個 repo 不符合：

- Antigravity 版放在 `antigravity/` 子資料夾，但 skill 要讀的原作規格、代理提示和 Python 腳本（約 900 個檔案）在 repo 根目錄，不在這個資料夾裡。
- 如果把整個 repo 根目錄當外掛，Antigravity 會把原作根目錄 `agents/` 裡給 Claude Code 用的代理檔當成子代理載入；格式和工具名稱都不對，可能讓子代理卡住。
- 官方文件沒有寫 GitHub 安裝能不能指定子資料夾。

所以需要先把「Antigravity 版＋原作檔案」組成完整的外掛資料夾，這就是 `install.py` 的工作。

### 另一種做法：組出外掛資料夾，再用 Antigravity 原生指令安裝（未實測）

```bash
python3 antigravity/install.py --bundle ../agy-bundle      # 只組出資料夾，不安裝任何東西
agy plugin install ../agy-bundle/academic-research-skills-agy
```

也可以不用 `agy`，直接把 `academic-research-skills-agy/` 整個資料夾複製到 `~/.gemini/config/plugins/`（或給 App、IDE 用的 `<專案>/.agents/plugins/`）。

這種裝法不會寫入絕對路徑，skill 會用相對路徑 `skill 資料夾/../../ars-runtime` 找到外掛資料夾裡的 `ars-runtime/`；我檢查過這個路徑解得到。不過 **`agy plugin install` 這一步沒有實際跑過**。

如果你拿到的已經是組好的外掛資料夾（例如別人給的 zip），解壓縮後直接做上面第二行即可，不需要 Python。repo 本身沒有放 zip。你可以在 GitHub 的 Releases 頁面自己建一個版本，把組好的資料夾壓成 zip 附上，方便別人下載。

### 裝完之後

- 重新開 Antigravity 或開新對話（CLI 用 `/skills reload`）。輸入 `/` 應該看得到 `deep-research`、`ars-lit-review`、`taiwan-literature` 等。
- **選用：** ARS 的確定性檢查（引用查核、流程完整性等）是 Python 腳本。要用的話，自己執行 `python3 -m pip install -r <ARS_ROOT>/requirements-dev.txt`（`ARS_ROOT` 是外掛資料夾裡的 `ars-runtime/`，loose 形式則在 `skills/` 旁邊）。兩種安裝方法都不會替你裝套件。沒裝時 skill 會照原作的降級流程，回報哪一步沒跑，不會假裝通過。
- 移除：`install.py` 裝的用 `--uninstall`；原生安裝的用 Antigravity 的外掛管理畫面（`/plugin`），或直接刪掉外掛資料夾。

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
- 每個 skill 能做什麼、會產出什麼，見下一節。

## 4. 每個 skill 與子代理：功能、何時用、怎麼叫、輸入與產出

先看總表，細節在表後。「怎麼叫」欄裡的斜線指令，在 Antigravity 對話輸入 `/` 就能選；不打指令、直接用中文描述需求也可以，Antigravity 會依描述自動挑 skill。

產出格式說明：除非另外寫出檔名，產出都是 **Markdown 文字**，會直接顯示在對話中；你可以要求存成檔案。需要寫檔的流程（流程紀錄、篩選紀錄、台灣來源紀錄等）會寫進**你的論文專案資料夾**，絕不寫進外掛資料夾。

### 4.1 總表

| Skill | 一句話功能 | 怎麼叫 | 主要產出 |
|---|---|---|---|
| `deep-research` | 13 個角色的研究團隊，8 種研究模式 | 直接描述，或 `/deep-research` | APA 7 研究報告、文獻回顧、PRISMA 系統性回顧等 |
| `academic-paper` | 12 個角色的論文寫作團隊，11 種模式 | 直接描述，或 `/academic-paper` | 論文初稿、大綱、摘要、修訂稿、引用查核報告、格式轉換檔 |
| `academic-paper-reviewer` | 模擬期刊審查（5 位審稿人＋主編） | 直接描述，或 `/academic-paper-reviewer`、`/ars-reviewer` | 5 份審查報告、編輯決定、修訂路線圖 |
| `academic-pipeline` | 從研究到定稿的 10 階段全流程 | `/ars-full` 或 `/academic-pipeline` | 研究資料、論文、審查與修訂紀錄、定稿檔、流程紀錄 |
| `sr-screener` | 系統性回顧的文獻篩選（雙盲 AI 審查＋仲裁） | `/sr-screener` | 篩選規則、決定紀錄 Excel、RIS 分組、PRISMA 數字、方法段落 |
| `taiwan-literature` | 台灣本土學術文獻檢索、匯入、TSSCI 檢查、引用查核 | 直接描述，或 `/taiwan-literature` | 台灣檢索紀錄、文獻庫檔、查核表 |
| `taiwan-policy-news` | 台灣政府政策與新聞，加上台灣–國際對照 | 直接描述，或 `/taiwan-policy-news` | 來源紀錄、RSS 原始資料、台灣–國際對照表與分析 |
| `ars-plan` | 蘇格拉底式逐章規劃論文 | `/ars-plan 主題` | 章節計畫＋洞見清單 |
| `ars-outline` | 只做大綱 | `/ars-outline 主題` | 詳細大綱＋證據對照表 |
| `ars-abstract` | 只寫摘要 | `/ars-abstract` ＋貼上論文 | 中英雙語摘要＋關鍵字 |
| `ars-lit-review` | 文獻回顧章節 | `/ars-lit-review 主題` | 附註書目＋綜整，寫成論文的文獻回顧段落 |
| `ars-revision` | 依審查意見修訂 | `/ars-revision` ＋稿件與意見 | 修訂稿＋逐點回覆審查人 |
| `ars-revision-coach` | 解讀審查意見、規劃怎麼改 | `/ars-revision-coach` ＋審查意見 | 修訂路線圖＋回覆信骨架（不代寫修訂） |
| `ars-rebuttal-audit` | 檢查你寫好的回覆信 | `/ars-rebuttal-audit` ＋意見與回覆稿 | 逐條覆蓋度、缺漏、風險的建議報告 |
| `ars-citation-check` | 查引用錯誤 | `/ars-citation-check` ＋論文 | 引用錯誤報告 |
| `ars-format-convert` | 轉格式、轉引用格式 | `/ars-format-convert` ＋論文與目標格式 | LaTeX、DOCX、PDF 或 Markdown 檔 |
| `ars-disclosure` | AI 使用揭露聲明 | `/ars-disclosure` ＋目標期刊或會議 | 該期刊是否要求揭露的判定＋揭露文字 |
| `ars-reviewer` | 模擬審查（同 reviewer 的 full 模式） | `/ars-reviewer`（可加 quick 等模式） | 同 `academic-paper-reviewer` |
| `ars-3w` | 用 WHY／HOW／WHAT 快速比較論文 | `/ars-3w 主題或論文清單` | 論文短名單比較表＋跨篇綜整 |
| `ars-full` | 跑完整流程 | `/ars-full 主題` | 同 `academic-pipeline` |
| `ars-mark-read` | 登記你讀過某篇文獻 | `/ars-mark-read 引用鍵 --scope full_text` | 寫進流程紀錄旁的閱讀紀錄 YAML |
| `ars-unmark-read` | 撤回閱讀登記 | `/ars-unmark-read 引用鍵` | 在閱讀紀錄 YAML 加一筆撤回 |
| `ars-cache-invalidate` | 清掉某篇文獻的查核快取 | `/ars-cache-invalidate 引用鍵` | 刪除本機查核快取中的該筆資料 |

以 `ars-` 開頭的 16 個 skill 是原作的斜線指令。其中 13 個在描述中寫明只在你**明確輸入**該指令時才執行，會載入對應的主要 skill 並指定模式；`ars-mark-read`、`ars-unmark-read`、`ars-cache-invalidate` 是流程紀錄的小工具，跟原作一樣沒有這個限制。

### 4.2 `deep-research`：深度研究

- **何時用：** 要研究一個主題、做文獻回顧、系統性回顧或後設分析、查核說法、比較論文，或研究方向還不清楚、想被引導。
- **輸入：** 研究主題或研究問題；`review` 模式要貼上或提供要評估的文本；`fact-check` 要提供待查的說法。
- **模式與產出：**

| 模式 | 適合 | 產出 |
|---|---|---|
| `socratic` | 想法還模糊（不確定時的預設） | 研究計畫摘要＋洞見清單 |
| `full` | 研究問題明確 | APA 7 研究報告，3,000–8,000 字 |
| `quick` | 約 30 分鐘的快速簡報 | 簡報，500–1,500 字 |
| `review` | 引用前想先評估一份文本 | 審查報告 |
| `lit-review` | 需要文獻回顧 | 附註書目＋綜整，1,500–4,000 字 |
| `three-way-scan` | 快速比較論文（`/ars-3w`） | WHY／HOW／WHAT 比較表＋跨篇綜整，800–2,000 字 |
| `fact-check` | 查核特定說法 | 逐條查核報告，300–800 字 |
| `systematic-review` | PRISMA 2020 系統性回顧／後設分析 | PRISMA 報告＋森林圖資料＋GRADE 證據等級，5,000–15,000 字 |

- **台灣在地：** 主題跟台灣有關或你要求本土文獻時，會加跑 `taiwan-literature` 和 `taiwan-policy-news`，並在綜整報告的「知識缺口」之後加一節「Taiwan Context and Alignment」。

### 4.3 `academic-paper`：論文寫作

- **何時用：** 規劃、撰寫、修改、檢查或轉換一篇論文。
- **輸入：** 主題、研究資料或既有稿件；修訂類模式要附審查意見；格式轉換要說明目標格式與引用格式（支援 APA 7、Chicago、MLA、IEEE、Vancouver 五種）。
- **模式與產出：**

| 模式 | 指令 | 產出 |
|---|---|---|
| `full` | （由 `/ars-full` 帶動） | 完整論文初稿：設定紀錄 → 檢索策略 → 大綱 → 論證藍圖 → 初稿 → 引用查核＋雙語摘要 → 審查 → 定稿格式 |
| `plan` | `/ars-plan` | 章節計畫＋洞見清單 |
| `outline-only` | `/ars-outline` | 大綱＋證據對照表 |
| `revision` | `/ars-revision` | 修改內容、修訂後全文、修改報告、引用建議 |
| `revision-coach` | `/ars-revision-coach` | 修訂路線圖＋回覆信骨架；若意見來自研究倫理審查（IRB），改產出委員會回覆追蹤表 |
| `abstract-only` | `/ars-abstract` | 雙語摘要＋關鍵字（預設繁中＋英文） |
| `lit-review` | `/ars-lit-review` | 附註書目＋綜整 |
| `format-convert` | `/ars-format-convert` | LaTeX、DOCX、PDF 或 Markdown 檔 |
| `citation-check` | `/ars-citation-check` | 引用查核報告 |
| `disclosure` | `/ars-disclosure` | 期刊或會議的 AI 揭露判定（必須／僅需動作／不需要／未知）＋揭露文字 |
| `rebuttal-audit` | `/ars-rebuttal-audit` | 回覆信的建議性檢查報告（不代寫新回覆） |

- **注意：** 產 DOCX 需要電腦上有 Pandoc，產 PDF 需要 LaTeX。完整寫作流程的寫作者與評估者會分成四次獨立的子代理呼叫，評估者看不到初稿以外的寫作過程。

### 4.4 `academic-paper-reviewer`：模擬期刊審查

- **何時用：** 投稿前想先被「審」一次、檢查修訂是否回應了意見，或練習當審查人。
- **輸入：** 稿件全文；`re-review` 要再附上修訂稿與上一輪意見。
- **流程：** 領域分析者先設定 4 張審稿人設定卡（要你同意），再由 5 位彼此隔離的審稿人審查（期刊適配、方法、領域、觀點、唱反調者），最後由主編綜整。
- **模式與產出：**

| 模式 | 產出 |
|---|---|
| `full`（預設） | 5 份審查報告＋編輯決定＋修訂路線圖＋給作者的信 |
| `re-review` | 修訂查核報告＋對照矩陣＋未解決問題＋新的編輯決定 |
| `quick` | 期刊適配快速評估＋主要問題 |
| `methodology-focus` | 深入的方法論審查 |
| `guided` | 一題一題對話式的引導審查 |
| `calibration` | 用已知結果的論文檢驗審查品質：3 篇為方向性讀數，5–20 篇為完整校準報告 |

### 4.5 `academic-pipeline`：研究到定稿全流程

- **何時用：** 想從研究一路走到可投稿的稿件，或從中途接上（已有稿件、已有審查意見）。
- **輸入：** 研究主題，或既有稿件、審查意見；也可以從上次的流程紀錄接續（`resume_from_passport`）。
- **10 個階段與產出：**

| 階段 | 做什麼 | 產出 |
|---|---|---|
| 1 研究 | `deep-research` | 研究問題、方法設計、書目、綜整 |
| 2 寫作 | `academic-paper` | 論文初稿 |
| 2.5 誠信檢查 | 查核引用與數據 | 誠信報告＋修正稿 |
| 3 審查 | `academic-paper-reviewer` | 5 份審查報告＋編輯決定＋路線圖 |
| 4 修訂 | `academic-paper` revision | 修訂稿＋回覆審查人 |
| 3' 再審 | reviewer re-review | 修訂查核報告＋未解決問題 |
| 4' 再修訂 | 需要時 | 第二次修訂稿 |
| 4.5 最終誠信檢查 | 查核定稿 | 最終查核報告 |
| 5 定稿 | format-convert | Markdown 以及你要的 DOCX、PDF、.tex |
| 6 流程紀錄 | 可略過 | 完整流程紀錄（Markdown，可另出 PDF） |

- **注意：** 每個階段結束都會停下來等你確認。開始前會先估算用量並請你同意。流程中會維護一份「Material Passport」（研究素材與查核狀態的紀錄檔），存在你的專案資料夾。

### 4.6 `sr-screener`：系統性回顧文獻篩選

- **何時用：** 做系統性、範疇或快速回顧，需要依納入／排除條件篩選大量文獻。
- **輸入：** 研究計畫書或 PROSPERO 計畫；資料庫匯出檔（RIS、PubMed `.nbib`、Web of Science、CSV）；全文篩選時提供 PDF。
- **模式與產出：**

| 模式 | 產出 |
|---|---|
| `protocol` | `screening_protocol.md`＋`screening_config.json`（要你確認） |
| `quick` | 對話中的決定表（約 30 筆以內，標示為單一審查初篩） |
| `pilot` | 與研究團隊標記結果比對的校準報告＋規則釐清 |
| `ta-screen` | 標題摘要篩選：決定、Excel 紀錄、EndNote／Zotero 用的 RIS 分組、PRISMA 數字、方法段落 |
| `ft-screen` | 全文篩選：每筆排除附一個原因（頁碼＋段落），列出納入研究 |
| `adjudicate` | 對人工篩選（Rayyan、Covidence）衝突提供第三審建議 |
| `audit` | 列出可能被誤排除、應該再看的文獻 |
| `report` | PRISMA 數字、方法段落、RIS、交給 ARS 文獻庫的檔案 |

- **注意：** 兩位盲審各自是獨立、唯讀的子代理（`ars-screening-reviewer`），彼此看不到對方的決定。

### 4.7 `taiwan-literature`：台灣本土學術文獻

- **何時用：** 研究需要中文或台灣情境的研究、要查期刊是否為 TSSCI／THCI、要查華藝或博碩士論文，或要查核台灣文獻的引用。
- **輸入：** 研究主題（skill 會建立中英文檢索詞與同義詞）；你從資料庫匯出的 RIS 檔（選用）。
- **做什麼：** 產出各資料庫的檢索方式（華藝、國圖 TPI、TCI-HSS、NDLTD、國教院、GRB、GPI），可以讀的直接讀，要登入的請你登入或匯出；把 RIS 轉成 ARS 文獻庫格式並去重；比對 TSSCI／THCI 名單；依 DOI 註冊機構、Handle 與原紀錄頁查核每一筆，絕不捏造。
- **產出（寫進你的專案資料夾）：**
  - `taiwan_search_log.md`：每個來源的日期、檢索式、篩選條件、筆數、存取方式，以及沒能檢索的清單
  - `taiwan_corpus.json`（＋`.extras.json`）、`taiwan_passport.yaml`、`taiwan_rejection_log.yaml`：可併入 ARS 流程的文獻庫
  - `taiwan_verification.md`：每筆台灣文獻一列，含 DOI 或 Handle、註冊機構、查核結果與日期
  - 給綜整步驟的短註：哪些發現是台灣特有、哪些與國際一致、哪些國際主題在台灣找不到證據
- **附帶工具：** `scripts/tw_lit_tools.py`（只用 Python 標準函式庫），子指令有 `search-urls`、`doi-ra`、`handle`、`check-list`、`ris-to-corpus`、`dedup`、`terms`。

### 4.8 `taiwan-policy-news`：台灣政策、新聞與台灣–國際對照

- **何時用：** 研究需要台灣政策脈絡、在地需求，或想比較台灣與國際關注的議題。
- **輸入：** 研究主題、時間範圍；國際文獻那一側用 `deep-research` 的綜整報告。
- **做什麼：** 先抓官方來源（教育部、行政院與各部會、國科會、國發會、數位部、國教院、data.gov.tw），再視需要加媒體（中央社、報導者、天下雜誌、親子天下）。每筆標示證據類型與政策狀態（宣布／編列預算／施行／已實施／已評估），新聞只當例證，不當作政策成效的證據。
- **產出（寫進你的專案資料夾的 `taiwan_context/`）：**
  - `source_log.md`：每筆來源的紀錄
  - `feeds.md` 或 `feeds.json`：RSS 與開放資料的原始輸出
  - `alignment.md`：台灣–國際對照表（每個主題分為共同需求／台灣特有／國際才有／落差或張力）＋分析，可直接放進綜整報告
- **附帶工具：** `scripts/tw_policy_feeds.py`，子指令有 `list-feeds`（22 個來源）、`fetch`、`datagov-search`、`datagov-get`。

### 4.9 子代理（subagents）

子代理不會由你直接呼叫，而是上面的 skill 在需要「獨立、看不到其他內容」的角色時自動派出。

| 子代理 | 由誰派出 | 做什麼 | 產出 | 可用工具 |
|---|---|---|---|---|
| `ars-research-architect` | `deep-research` 第 1 階段 | 為確定的研究問題設計方法藍圖：研究典範、方法、資料策略、分析架構 | 方法設計藍圖 | 讀、寫、改檔 |
| `ars-synthesis` | `deep-research` 第 3 階段 | 整合已查核來源的發現、處理證據衝突、找出知識缺口 | 綜整報告 | 讀、寫、改檔 |
| `ars-report-compiler` | `deep-research` 第 4、6 階段 | 把研究結果寫成 APA 7 學術報告 | 研究報告 | 讀、寫、改檔 |
| `ars-screening-reviewer` | `sr-screener` | 依確認過的篩選規則，對一批文獻或一份全文逐筆判定 | 每筆一個決定（含排除代碼） | **只能讀**（確保盲審不改檔） |
| `ars-role-runner` | 各 skill | 在獨立情境中執行原作 43 個角色之一（審稿小組並行、寫作與評估分離等） | 該角色規定的產出 | 讀、寫、改檔、執行指令、網路搜尋 |

## 5. 改作內容：每個 skill 改了什麼

| Skill | 改作內容 |
|---|---|
| deep-research、academic-paper、academic-paper-reviewer、academic-pipeline、sr-screener | 原本 SKILL.md 有 34–71 KB，超過 Antigravity 單一 skill 24 KB 的預載上限。改成 ≤ 22 KB 的「路由＋具約束力的摘要」：保留原文一字不差的路由核心、所有模式、流程階段、代理名冊、所有 MUST/NEVER/關卡/失敗路徑；細節以「完整規格索引」（原文章節與行號）指向 `ars-runtime` 裡的原檔，執行某模式前先讀對應章節，兩者不一致時以原文為準。描述欄改成 ≤ 1,000 字元、加入繁中觸發詞與「不適用」說明。deep-research、academic-paper、academic-pipeline 加上「台灣本土資源」段落。 |
| 16 個 `ars-*` 指令 | Antigravity 已不建議用 workflows，官方建議改成 skill，所以每個指令都變成同名 skill（仍可用 `/ars-xxx` 呼叫）。「呼叫 Skill 工具」改為讀取對應 skill；`${CLAUDE_PLUGIN_ROOT}` 改為 ARS_ROOT；`$ARGUMENTS` 改為「指令後面打的文字」；Python 腳本改用絕對路徑。原本設定為只能手動觸發的指令，描述中註明「只在使用者明確輸入時執行」。 |
| 子代理 | 原作外掛公開的 4 個代理改成 Antigravity 子代理格式（`name`、`description`、`tools`、`model`、`subagent: true`、`mainAgent: false`），提示詞全文保留：`ars-research-architect`、`ars-synthesis`、`ars-report-compiler`、`ars-screening-reviewer`（只給 `read_file`，維持唯讀盲審）。另新增 `ars-role-runner`：可載入原作 43 個角色中任一個，在獨立情境執行（審稿小組並行、寫作/評估分離等）。 |
| sr-screener 腳本 | 兩處小修改：把 `ars-screening-reviewer` 認定為唯讀審查代理；自動產生的方法段落改寫為「在 Google Antigravity 中執行」。 |
| ars-runtime | 原作內容不動。新增 `ANTIGRAVITY_ADAPTER.md`（Claude Code 工具 → Antigravity 工具對照、子代理派送方式、盲審規則、來源欄位怎麼記）與 `LARGE_FILES.md`（56 個超過單次讀取上限的大檔，列出分段讀取的行號）。移除開發用的 evals、tests、audits、測試腳本等。 |

Claude Code → Antigravity 對照重點：`Read/Grep/Glob → read_file`、`Write → write_file`、`Edit → edit_file`、`Bash → run_command`、`WebSearch/WebFetch → search_web`、`Task/子代理 → invoke_subagent / define_subagent`、模型分級 `opus → pro`（判斷型角色不降到 `flash`）。

## 6. 台灣本土資源（新增）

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
**TSSCI／THCI 名單來源：** 國家科學及技術委員會人文社會科學研究中心公布的「臺灣人文及社會科學期刊評比暨核心期刊收錄」期刊名單（官方頁面 `https://www.hss.ntu.edu.tw/zh-tw/thcitssci`）。官方頁面會擋自動讀取，所以 `tssci_2025_education.csv` 是從各校轉載的官方 PDF 整理：2025 年名單（教育學門，適用 2026-01-01 至 2028-12-31）取自國立東華大學轉載的副本，另收 2024 年名單中 3 種心理學 TSSCI 期刊。每一列的「來源」欄都記了出處與讀取日期，完整網址見 `skills/taiwan-literature/references/source_registry.md` §2。這是機器協助轉錄，**用來做決定前請對照官方 PDF**。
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

## 7. 已知限制

1. **寫入範圍守門 hook 沒有移植**：Antigravity 的 hook 收到的資料不會說是哪個子代理在寫檔，沒辦法區分角色。各代理檔內的 Phase Boundary 規範仍有效（原作中，內嵌執行的角色本來就是靠這一層）。
2. **sr-screener 的 Workflow 工具**是 Claude Code 專屬；改用原作內建的 `--emit-prompts` 路線，每份提示派一個新的子代理。流程中自動重試與同輪仲裁要手動重新產生待辦。批次大小建議設約 40,000 字元以符合讀取上限。
3. **跨模型查核**：Antigravity 本身是 Gemini，若要「不同模型家族」交叉查核，請設定非 Gemini 的 `ARS_CROSS_MODEL`（需要該服務的 API 金鑰）。
4. 原作的 SessionStart 載入提示、更新提醒、以 `claude` CLI 執行的校準測試腳本沒有移植（不是一般使用流程）。
5. 「長對話壓縮後檢查執行紀錄」這類依賴 Claude Code 行為的觸發點，在 Antigravity 可能沒有對應訊號。
6. 台灣來源的網址樣式與匯出格式，部分只從圖書館說明或搜尋索引確認，未在網站上實際看到（各 skill 的 `references/source_registry.md` 有「無法確認」清單）。本次建置環境的網路代理擋掉台灣政府與媒體網站，兩支腳本的實際連線沒有測到（離線與模擬伺服器測試都通過），第一次使用時請先各跑一次 `fetch` / `search-urls`。
7. Antigravity 規格來自 2026 年 12 月 antigravity.google 的官方文件（skills、subagents、plugins、build plugins、hooks、rules、Claude Code 遷移指南）。官方標示 workflows 已淘汰，所以原作的指令改成 skill。這個建置環境沒有 `agy` 指令，**`agy plugin install` 與 `agy plugin validate` 沒有實際執行過**；外掛資料夾結構與相對路徑是照官方文件做、並在模擬目錄中檢查過。如果你的 Antigravity 版本不載入外掛資料夾，請改用 `python3 install.py --layout loose`。
8. **工具名稱 `search_web`：** 子代理 `ars-role-runner` 的工具清單裡有 `search_web`。這個名稱出自官方 Claude Code 遷移指南的工具對照表，但官方子代理文件的範例沒有列出它。官方提醒工具名稱寫錯可能讓子代理卡住；如果你遇到 `ars-role-runner` 卡住，可以先把這一行從 `agents/ars-role-runner.md` 拿掉。
9. **只能手動觸發的 13 個 `ars-*` 指令：** 原作用 Claude Code 的 `disable-model-invocation` 欄位，限制 16 個指令中的 13 個只能手動呼叫（`ars-mark-read`、`ars-unmark-read`、`ars-cache-invalidate` 在原作就沒有這個限制，維持原樣）。Antigravity 的 skill 文件只寫了 `name` 和 `description` 兩個欄位，沒有對應的設定，所以改成在描述中寫明「只在使用者明確輸入時執行」。沒加上這個未記載的欄位，是為了避免驗證警告。

## 8. 授權與致謝

- 原作：Academic Research Skills © 2026 Cheng-I Wu，[原始 repo](https://github.com/Imbad0202/academic-research-skills)，授權 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.zh-hant)。
- 本改作同樣以 CC BY-NC 4.0 釋出，**僅限非商業使用**。轉載或再改作時，請同時標示原作者與本改作，附上授權連結，並說明你自己的修改。
- 本 GitHub repo 不是用 GitHub 的 fork 功能建立，而是匯入原作 v3.24.5 的快照（未含原作的歷史紀錄）再加上改作。原作者、原始 repo、授權與修改內容都標示在本檔開頭與 `ADAPTATION_NOTES.md`。
- 台灣 TSSCI／THCI 名單屬國科會人文社會科學研究中心公布的資料，本專案只做整理與引用，以官方 PDF 為準。
