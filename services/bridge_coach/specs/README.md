# BridgeCoach AI — 完整主打教練開發入口 v2.0
2026-12-01；owner 要求整合研究與實作，交由開發 Agent（含 Luna）完成真正可操作的主打教練。基準 master 14fcade4de058aa3e6d1b915536f79a8e547fe70。本版為待執行契約，非產品完成聲明。

**先讀 [06_IMPLEMENTATION_AND_ACCEPTANCE.md](06_IMPLEMENTATION_AND_ACCEPTANCE.md)：唯一執行排程。** 先做 BC-I00，逐步完成 I01–I07。舊 B05/B06 下一批研究、WP03 無限擴張與 Python-first 規劃不再是本軌下一步；AGENTS.md、權利、安全與 owner hold 永遠優先。保留歷史研究不覆寫。

## 最終產品
學院選題（五級、技術/混合、有無將）→合約/公開資訊→首攻→合法操作莊家與明手→固定或自適應防守→13墩→分級提示、第一個可證明失誤、另解及反例→重打、變化題、歷史與個人進度。離線自動生成、驗證、發布、撤題及改進原創題。參考 Bridge Master 體驗，不複製題庫。防守引擎必要，獨立防守/叫牌教練、排名/多人不在本次範圍。

- [01 產品契約](01_PRODUCT_REQUIREMENTS.md)
- [02 語料與可執行知識](02_CORPUS_AND_KNOWLEDGE.md)
- [03 架構與 API](03_ARCHITECTURE_AND_CONTRACTS.md)
- [04 求解與生成](04_SOLVER_AND_GENERATION.md)
- [05 難度、診斷與教學](05_DIFFICULTY_AND_COACHING.md)
- [06 Agent 執行手冊](06_IMPLEMENTATION_AND_ACCEPTANCE.md)
- [既有 solver](../solver/README.md)、[私人語料管線](../corpus/README.md)

## Agent 啟動
讀根 AGENTS.md、現行 docs/README.md 與其全部既有文件、上述六份規格；核對最新 master、source/CI 與並行改動，選最早未完成依賴。每一切片先契約測試→實作→真實驗收→交接；直到完整工程交付或實際阻塞/額度門檻才停，不只寫空殼/文件。不得以模型名稱保證牌力，不以假資料湊數，不承諾背景執行。每次功能 commit 同步 FEATURES、ENGINEERING_NOTES、CURRENT_HANDOFF，研究證據寫 RESEARCH_REPORTS，不新增根 docs。direct master non-force；配額工具缺失標 UNKNOWN。QA HOLD / Production NO-GO 不變。

## v2.1：開源研究與家用主機自訓
Agent 遇到具體搜尋/生成/訓練阻塞，先看 [04 §5 開源、論文及搜尋 SOP](04_SOLVER_AND_GENERATION.md)，以 pin、授權、最小PoC及benchmark選擇重用，不重新漫無目的研究。[05 §6 家用訓練節點](05_DIFFICULTY_AND_COACHING.md) 與 [06 §8 BC-T00–T05](06_IMPLEMENTATION_AND_ACCEPTANCE.md) 定義可選持續自訓軌；專用小模型、合法原創資料、teacher與student資訊隔離、checkpoint/資源限制、candidate/champion評估。Owner提供24hr主機不代表已確認硬體或啟動常駐；I00–I07仍是產品主線，T軌不阻塞。
