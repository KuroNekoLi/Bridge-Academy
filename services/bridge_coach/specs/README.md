# BridgeCoach AI — Declarer Play implementation specification
版本：2026-12-01 / v1.0；狀態：PROPOSED / NOT IMPLEMENTED。基準 master：b8c3c0c5790f862fa130ad838276753c52614835。
目標：在 Bridge Academy 內建立能自主學習、出題、驗證、分級、逐墩教學與診斷失誤的主打教練。先主打，防守教練/叫牌教練不在 V1（防守引擎則是必要元件）。
本目錄是獨立模組的開發契約，不增加根 docs/ 文件數、不取代 AGENTS.md。所有規格均須實作、測試及留下證據，不是現有功能聲明。

## 閱讀順序
1. [01_PRODUCT_REQUIREMENTS.md](01_PRODUCT_REQUIREMENTS.md) — 可觀察的產品行為及目標。
2. [02_CORPUS_AND_KNOWLEDGE.md](02_CORPUS_AND_KNOWLEDGE.md) — 全面教材盤點、合法匯入、分類及資料集。
3. [03_ARCHITECTURE_AND_CONTRACTS.md](03_ARCHITECTURE_AND_CONTRACTS.md) — Dart/Python、API、資料模型、安全、既有模組重用。
4. [04_SOLVER_AND_GENERATION.md](04_SOLVER_AND_GENERATION.md) — 主打求解、自適應防守、題目生成、驗證及反例。
5. [05_DIFFICULTY_AND_COACHING.md](05_DIFFICULTY_AND_COACHING.md) — 難度校準、錯誤診斷、教學、持續學習。
6. [06_IMPLEMENTATION_AND_ACCEPTANCE.md](06_IMPLEMENTATION_AND_ACCEPTANCE.md) — 工作包、依賴、可重現命令、品質閘門。

## 給開發 Agent 的起始指令
先讀根 AGENTS.md、現行 docs/README.md、FEATURES、ENGINEERING_NOTES、ROADMAP、DECISIONS、RESEARCH_REPORTS、CURRENT_HANDOFF 和上述全部規格，核對當前 master SHA 及原始碼/CI。使用適用的 repository skill；舊 skill 中已移除的 docs 路徑以現行 docs 索引為準。先執行 BC-WP00，再按依賴完成垂直切片。不可只建立空類別、mock API 或文件後標完成。每次提交必須包含真實功能、負面測試、可重現證據與既有文件更新；研究結果和 handoff 寫原有文件，不增逐功能報告。使用明確的 PASS / FAILED / BLOCKED / NOT RUN；沒有配額工具就標 UNKNOWN。不得把假設數據寫作真實模型或實測。保留 QA HOLD、Production NO-GO 與既有直接推 master/禁止 force push 規則。外部下載只限符合授權、網路與成本限制；未獲許可的資料、模型、秘密不提交到公開 repo。不得用模型名稱當能力保證。
