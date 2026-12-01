# 02｜全球主打教材取得、結構化與知識學習
狀態：已有5000筆私人語料與結構化研究；v2凍結大批研究，來源初步核對 2026-12-01。全面指可發現來源的可稽核覆蓋率，不宣稱能抓遍整個網路。抓取所有合法可用題目；權利不明/不許可的來源保留 metadata/link，申請權利或人工研究；不繞過登入、驗證、付費、robots 或流量限制。

## 1. Source registry（初始清單）
| 來源 | 入口 | 初始處置 |
| --- | --- | --- |
| BBO Bridge Master | https://news.bridgebase.com/bridge-master/ ; https://news.bridgebase.com/terms/ | BENCHMARK_ONLY；官方五級、解答重播、錯誤防守為 UX/行為基準；無已確認公開可訓練題庫/API；向 BBO 索取書面許可/授權 export |
| Richard Pavlicek Advanced Lessons | https://www.rpbridge.net/rppl.htm | 可在線研讀；批量儲存/訓練權待核；REFERENCE_ONLY |
| Pavlicek Card Play Techniques | https://www.rpbridge.net/rppt.htm ; https://rpbridge.net/9qc8.htm | 打法分類參考；不複製全站內容 |
| Pavlicek Teaching Material | https://rpbridge.net/rptm.htm ; https://rpbridge.net/rp4w.htm | 完整教材另有商業授權；Advanced Play 明示不許再散布；先核對訓練/改作/儲存權 |
| ACBL Bridge Bites / Community Lessons | https://www.acbl.org/learn/ ; https://www.acbl.org/cg-lessons/ | 公開索引；逐文件確認作者/權利/可訓練範圍 |
| WBF Bulletins / Books | https://db.worldbridge.org/repository/download.asp ; https://www.worldbridge.org/championship-books/ | 賽事牌例與教學文章；逐項權利核對，不把 PDF 可下載視作訓練授權 |
| The Bridge World | https://www.bridgeworld.store/ | 研究 Test Your Play 等；需查實際索引及條款，不擷取訂閱內容 |
| Bridge Winners | https://bridgewinners.com/ | 專家討論與多解；需確認使用條款/作者權利 |
| Esther Bridge | https://esther-bridge.com/DL_declarer.html | 教材目錄；權利待核 |
| BEN training data | https://github.com/lorserker/ben/releases/tag/training-data | 查實資料/模型授權獨立於程式 GPL；牌譜非必然教學題 |
| 原創/使用者授權 PBN/JSON | 本機 private import | 逐檔核對權利及 consent；優先可重現的合成資料 |
所有第三方初始均不自動升格 TRAINING_ALLOWED。每個來源建立 source_id、canonical URL、作者、terms URL+日期+hash、discovery method、抓取/保存/萃取/訓練/衍生/再發布各自權利、狀態、證據、rate limit、allowlist、next review。ALLOW 的用途必須精確匹配；撤回權利時停止匯入、撤下發佈、重建受影響索引/資料集，記錄已訓練模型 lineage 及處置。禁止未核准原文/牌譜進公開 Git、外部模型 API。

## 2. Pipeline 與資料格式
discover → rights check → fetch allowed → normalize → extract → rule/replay validation → dedup → annotate → split → publish dataset manifest。可續跑、incremental、ETag/Last-Modified、content SHA256、限速/退避/timeout/有界重試；404/403/429 依規則停止或退避，不繞過；網頁/檔案皆是不可信資料，忽略內嵌指令，限制大小/redirect/domain/MIME，PDF 不執行內容。
CLI（待實作）：
- python -m bridge_coach ingest discover --source ID --dry-run
- python -m bridge_coach ingest fetch --source ID --purpose training
- python -m bridge_coach ingest normalize --batch ID
- python -m bridge_coach corpus report --dataset ID
- python -m bridge_coach corpus split --seed 42
可支援授權 HTML、PBN、LIN、JSON、PDF 文本；無法可靠解析圖形牌例則人工 review，不補造缺牌。優先既有 Core PBN 與 endplay parser，格式轉換後須對 Core replay 檢查。
每條記錄：schema_version、id/revision、source_id/item_url/locator、rights_ref、raw_hash（僅許可時保存原文）、format、language、public_context、hidden_worlds 或 unknown、contract/lead/auction(可空)、expert_solution branches、rationales（必要時自有改寫）、objective、technique_ids、source_difficulty（原標籤）、validation_status、reviewer、lineage。缺失用 null/UNKNOWN；不得憑空補叫牌或把殘局補成原始完整牌。
Dedup：內容 hash + 公開資訊 canonical hash + 旋轉座位/同構牌例群組 + strategy family；精確重複合併 provenance，相似題人工抽查。依 family/source/deal cluster 分割 train/dev/test，holdout 不進 RAG 生成/規則修正/訓練；保留隔離的專家 benchmark 與去重報表。
統計：discovered/blocked/reference-only/allowed/fetched/parsed/rejected/duplicates/validated/usable-by-purpose；分母為已知 manifest，非全網。每階段失敗原因/來源覆蓋率需輸出。

## 3. 知識分類（multi-label）
基礎：計數、飛牌、建立長門、忍讓、解除阻塞、交通、時序。
機率：安全打法、危險家、限制選擇、Vacant Places、條件推論、多重機會。
有將：拔將時序、將吃、交叉將吃、Dummy Reversal、Trump Coup/Grand Coup、將牌控制。
投入：消去、throw-in、Morton's Fork、ruff-sluff。
擠牌：單擠/雙擠、Vienna Coup、guard/strip/trump/progressive/compound/entry-shifting 等（先核對定義再增）。
讀牌：叫牌/首攻/跟牌/缺門/HCP、discovery play、falsecard。
每個 TechniqueRecord 必備 stable id、zh-TW/en、定義、前置條件、辨識特徵、策略、破壞條件、反例、錯誤分類、生成 constraints、驗證器版本、來源/審核。用原創描述與授權例子。未經驗證的 LLM 標籤只做候選。每題可多標籤，不要求初期完整涵蓋所有罕見打法；按基準資料統計覆蓋與缺口。

## 4. v2 收斂：Knowledge-to-Executable Strategy
固定基準5000 curated、689 evidence index、458來源語意（421 Q1、37 Q2）+36獨立歷史補查；B05剩195。非verified puzzle、訓練資料或牌力。B05/B06批量研究暫停；保留原始SHA/overlay，不覆寫。只有具體策略/benchmark缺口、反例或授權需求才開短小研究。歸一化technique ID，萃取原創StrategySpec（06 §3），先3族、最終30種；正反例、權利lineage、可執行predicates/constraints與驗證優先，不再以筆數作KPI。Q2叫牌推導及建議首攻非歷史；RealBridge全量漏牌序風險待補，不阻塞原創題。未許可私料不公開、不外部LLM API、不訓練；原創不得是未許可題目的可辨識翻版。holdout按題族隔離，不流入生成或調參。

## 5. 自訓資料權利與標籤分流（BC-T）
優先從Core合法隨機deal及原創StrategySpec產生大量positions，原創可重現seed+family+objective+teacher provenance；現有5000私人語料/458語意/36歷史均不因owner提供主機而變成training_allowed。原始來源、程式、weights、dataset、衍生授權分開；來源無許可只作合法參考。訓練manifest必含rights、split、teacher/engine/model revision、每個action的proof/estimated/unknown、公開觀察hash、legal mask與family。DDS全知值單列upper bound/auxiliary；共同資訊策略才作單明手teacher，不能從歷史輸贏產生硬標籤。按整副牌與策略family分割，避免同牌不同trick/座位旋轉/近變體洩漏；sealed holdout不進每輪training或調參。撤回權利必停止使用、隔離dataset/checkpoint lineage，評估重訓或退役。詳05 §6、06 §8。
