# 06｜開發工作包、驗收與 Agent 交接
狀態：NOT STARTED（規格完成不等於功能完成）。所有命令是待建置的可重現入口，不是已執行記錄。以 owner 目前授權、AGENTS.md、現行 docs 優先。先讀基準並重新確認 CI；本機/CI 需實測環境與版本，不用歷史結果冒充最新。
| WP | 實作重點 | 必須提供的驗收證據 |
| --- | --- | --- |
| BC-WP00 | 原始碼/依賴稽核；查 Just Declare、Core、DDS、BEN、Gateway、學習/歷史、UI；重用決策，Python/DDS ABI PoC，權利與資源預算 | 明確檔案+SHA、原始測試基線、1 個已知 DDS fixture 真求解，開源 pin/license/相容性；不建空服務 |
| BC-WP01 | Source registry、discover/rights/manifest、PBN/HTML adapter、合法本機匯入 | 授權正例/禁止反例；重跑 idempotent、斷點、429/403、malformed/duplicate tests；列出全部候選來源及覆蓋缺口 |
| BC-WP02 | 知識 taxonomy、教材 schema、結構化 benchmark、train/dev/test group split | 先 20 道可用基準題，再目標 100；逐題合法/來源/解答審查；缺額如實，合成題另類別；不從被禁止來源抓取 |
| BC-WP03 | endplay/DDS、Core oracle、Belief、PIMC baseline、exact finite-world verifier | 真引擎 10+ diverse fixtures（NT/將牌/殘局/不完整墩/不同座位）；strategy fusion 反例、同資訊一致、timeout UNKNOWN；不冒充 full-world proof |
| BC-WP04 | 原創 generator/validator/solution policy | 先 3 個 template：交通/安全/多重機會，至少各 3 道合格原創完整題；正確/錯誤路線、另解、重複、反例與 seed 可重現；後續 100 道為目標 |
| BC-WP05 | Adaptive PuzzleSession、fixed mode、Core replay、private API | 13 墩逐張可玩，非法不 mutation，至少 1 個合法反例分支；每步世界集合單調縮減、同一 action id 重試安全、權限/暗牌 leakage 0 |
| BC-WP06 | 多標籤、五級 difficulty、診斷/分級提示/解說 | benchmark 盲評/holdout、相同策略接受、好決策宕約不判錯、第一錯誤與反例重播、未驗證明示；資料不足則估計等級 |
| BC-WP07 | Flutter Just Declare/Gateway/Coach integration、歷史與變化題 | 不重做牌桌；zh-TW/en、合法 actions、暗牌隔離、undo/retry/timeout/恢復；Web/Core/Flutter 回歸，QA HOLD |
| BC-WP08 | 自我改進閉環、專家回饋、個人化、版本治理 | 可重現一次 generation→reject→regression→revision→held-out 比較；首批 100 原創題（不足如實）；模型訓練為額外研究，不宣稱世界級 |
依賴：00→01→02；00→03；02+03→04→05；03+04→06；05+06→07→08。可在 WP03 做一個合法合成 smoke fixture；不須等整個網路匯入才開始做求解器。每個 WP 先做最小垂直切片再擴充。

## 測試契約
使用既有 CI 路徑與 skill；真引擎測試與 mock 分開；pytest unit/integration、Core dart test、Flutter test/analyze/Web permitted CI、必要 replay tool。設置新 CI path filter 只針對 coach，heavy benchmark 手動/明確 budget，不引入所有 PR 的大量下載。計畫 CLI：python -m bridge_coach verify --puzzle ID --seed 42；python -m bridge_coach generate --technique ID --count 3 --seed 42 --budget-seconds 60；python -m bridge_coach benchmark --manifest PATH --seed 42。新 CLI 必須含 --help/error code、fixture、實際結果與 timeout；不可空殼回 PASS。
Mandatory goldens:
- 52 unique / 13 each；跟牌、勝墩、將牌、不同莊家、首攻明手揭露。
- DDS remaining tricks vs total、方向/座位、已打部分墩、illegal input。
- 不完全資訊陷阱：兩個 world 分別可成但沒有共同第一策略，拒絕保證成約。
- 兩條同等正確策略均接受；沒有正確策略拒絕發佈；錯誤路線有合法見證。
- 同一 public history 下 policy 一致；adaptive W 不增、跟牌/缺門/歷史一致；任何 defense branch 能 Core replay。
- 固定牌局不能調整暗牌；正常對弈/排名不調用 coach omniscient API。
- 伺服器回應/日志/錯誤/Flutter snapshot 無未授權暗牌及解答；越權/猜 ID/stale CAS/duplicate action/timeout；資料權利撤回後下架。
- 來源無權→拒絕 fetch/train/publish；來源版本變化→重審；group split 無洩漏；LLM 錯誤標籤不自動發佈。
- 錯誤診斷 first regret、同等解、不可補救/可補救、概率失敗≠錯；提示 tier 不洩漏。
Benchmark 分開報 exact proof coverage / sampled estimates、合法率、有效原創率、false acceptance/rejection、反例 replay、解題率、難度校準、p50/p95 latency、RSS/CPU、source coverage；測試集版本固定、先 baseline 再候選；未校準的閾值不能稱正式牌力。正式題 gate：完整合法、權利可用、驗證狀態匹配目標、證據可重現、無近重複、難度版本/置信、所有未驗證區域標明；零容忍 illegal replay、未授權資料洩漏或偽造證據。
## 交接/發行
在既有 CURRENT_HANDOFF 記 WP/feature ID、branch/SHA、quota（UNKNOWN if unavailable）、changed files、命令、環境、結果、缺陷、rollback、下一小切片；已實現功能同時更新 FEATURES/ENGINEERING_NOTES（遵守 lesson gate），研究寫 RESEARCH_REPORTS，產品計畫寫 ROADMAP，不新增分散根 docs。遵守 direct master non-force、不得覆蓋工作。未核准的裝置/真人 QA 不跑；正式服務 NO-GO 直至原有各門檻 + coach privacy/licensing/performance/rollback 實際通過。禁止只以 model 名稱、文檔、mock 或單個 fixture 宣稱完美實作。
