# 06｜BridgeCoach v2 整合交付手冊（唯一 Agent 排程）
2026-12-01，基準 14fcade4de058aa3e6d1b915536f79a8e547fe70。下列新入口、schema、數量與效能是**待驗收契約**，不是已存在的功能。AGENTS、安全、權利及原有發行關卡優先。

## 0. 現況與停止線
| 舊工作包 | 已有的 scoped 歷史證據 | 本版處置 |
| --- | --- | --- |
| WP00–02 | 5000 私人語料、689 annotated evidence index、458 source reviews（421 Q1 +37 Q2）、36 replay supplements（32 candidates/4 limited）；B05剩195 | 凍結批量語意研究。保留重跑、rights、hash；只補具體策略/benchmark缺口。不讓 B05/B06、全量抓取、模型訓練阻塞V1 |
| WP03 A–D | Dart bridge_coach_solver，真DDS2.9.0/endplay0.5.12、有限世界、isolated suit solver、weighted belief、shared-policy bounds；歷史61 tests（19 native DDS） | 重用；WP03-E/F證書、反例與sound scalability按 I01/I02需求整合；不無限追求所有牌型全域最優 |
| WP04–08 | 規格存在；基準 tree 未見 coach generator/session/API/app完整交付 | I02–I07實作；其他未提交工作樹不視為存在 |
| Core/Flutter/Gateway | Just Declare、BridgeFocusTable、PlayerView、歷史、server-owned session基礎 | 重用，隔離教學；不重造牌桌或規則 |

基準 [Feature Learning Gate](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/46584251236) FAILED：solver source changed without兩份implemented docs；gate unit 7 PASS。不是 solver CI PASS。I00先重新驗證；本次docs補登不能追溯改變舊CI。配額 UNKNOWN（工具缺失）。

## 1. 完成定義與產品邊界
V1 必須是未排名、實際可操作的完整主打訓練。學院選題→13墩→提示/診斷/另解/反例→重打/變化題→保存/恢復/進度；固定與adaptive明示。五級/技術/混合、有無將、雙語；混合題不露解。自動生成、驗證、撤題與改善閉環。優先少量真正可玩的題；最終工程目標100道合格原創完整題（五級均有題，建議每級至少10、L4/L5合計至少40；未校準只稱候選），100獨立benchmark；數量不足明示PARTIAL。防守引擎必要，不做獨立防守/叫牌教練、排名/多人。初版不含X/XX（Just Declare限制）。正式產品發行另需既有安全/授權/效能/人機QA關卡；不得解除HOLD。

## 2. 執行工作包與驗收
| ID / 依賴 | 交付與所有權 | 最小 Gate |
| --- | --- | --- |
| BC-I00 / 無 | Orchestrator：sync master、pin baseline、確認並行成果、既有 docs/CI缺口；scoped coach CI | solver native與non-native分開、corpus/Core/feature gate；真命令/版本/結果，缺native標BLOCKED；禁止held device |
| BC-I01 / I00 | Solver/Knowledge：現有Dart結果包裝私有versioned Evaluation/Certificate；獨立證書 replay及反例；首3 StrategySpecs | 原創合法 fixtures；同資訊策略一致、fusion反例、贏輸/相等/界重疊/timeout、證書篡改拒絕；sampled exact不升格全域保證 |
| BC-I02 / I01 | Generator：策略規格→原創deal→Core合法→DDS排除→共同策略→反例→去重/權利→candidate/validated/published；deterministic manifest | 交通/安全/多重機會各3道合格完整原創；至少1 NT、1有將；同等解接受、每題有教育性失誤見證、seed重現、無解/近重複/未驗證拒發；有限scope或經驗估計明示 |
| BC-I03 / I02 | Session：私有catalog、fixed/adaptive PuzzleSession、權威事件；Gateway獨立coach route、loopback auth/CAS/idempotency/持久化 | 固定及adaptive各至少一題全13墩、4座位回歸；W非空且單調縮減、fixed deal不變；非法/重試/stale/越權/timeout無錯誤mutation；reveal前公開投影/log無暗牌與解 |
| BC-I04 / I03 | Diagnosis/Hint：同資訊action bounds、first proven regret、等價解、反例/可補救性、四級提示、雙語facts-based explanation | 正確打法遇壞分布不判錯；bounds重疊/缺因果回UNKNOWN；合法反例重播；提示不洩漏答案、完成後完整復盤 |
| BC-I05 / I03+I04 | Flutter：學院入口、題目篩選、BridgeFocusTable重用、提示/復盤/重打/變化/保存恢復 | 真選題→13墩→復盤 Web/Flutter測試；Core/Gateway回歸、明手揭露/合法owner/timeout與恢復；zh-TW/en、320/375/768/1280、語意/鍵盤；不跑held QA |
| BC-I06 / I05 | Quality：30種可執行策略規格、100合格原創題、100獨立benchmark、難度、學習進度與推薦 | 題族隔離、原創provenance、跨五級、每題可重現；無/有knowledge與solver消融、真指標/樣本/unknown/資源；未盲審與人類資料只標estimated |
| BC-I07 / I06 | Product：生成→拒題→修改→回歸→heldout比較；manifest/撤回/版本/遷移備份恢復、完整E2E | 自動生成非人工抄牌；版本rollback與回歸；可獨立進行上線審核（不部署）；原有全部release gate仍需簽核 |

I01–02先只三策略；I03–05不等剩195或全牌型精確求解。WP03-E/F按實際阻塞融入I01/I02。I06以benchmark錯誤優先補knowledge/solver。資源耗盡返回UNKNOWN、保存最小重現及阻塞，轉不依賴事項；不得灌充門檻。每個工作包更新唯一next action，舊handoff僅歷史。

## 3. 可執行知識
versioned StrategySpec：id/revision、雙語術語、objective、public predicates/preconditions（entries/loss budget/threat/assumptions）、generator constraints、candidate action/policy IDs、failure predicates、diagnosis code、verification method、positive/negative fixture、lineage/rights。candidate→verified_within_scope→published 分離；純文字不算可執行。每策略至少一正例、一只改關鍵條件的反例。從公開觀察辨識，不用暗牌標籤定解。用規則/solver驗證而非LLM自評。
首批 entry-preservation、safety/loss-direction、combining-chances（免費機會先於失磴機會）。後續30種含計數、飛牌、長門、忍讓、危險家、解阻塞、拔將、將吃、交叉將吃、將控制、投入、擠牌等；不是只改名字。私有研究依權利用於內部分析，不把未許可原文/題目/改作送Git、runtime或外部模型。holdout使用獨立原創或授權題，不能流入規則修正。

## 4. 證據契約與防守
- DDS固定完整世界最佳總莊方磴數，只用離線教學bounds/反例初篩，不當單明手提示真值。
- 明確分完整support、題面向玩家明示的有限scope、抽樣worlds；sampled exactWithinScope只為樣本內結果。PIMC是perfect-information指標，不是可執行policy或人口機率上界。權重假設、seed、coverage/ESS、model revision記錄；估計策略另用獨立樣本實際policy replay。
- Guarantee需覆蓋明確公開完整scope及防守假設、共同策略所有分支、獨立Core replay。缺世界、timeout/未證明不得稱保證。達成目標即停止的證書仍須合法完成剩餘牌墩；無超磴目標不虛構後續regret。
- 每張合法牌比較同scope/objective的lower/upper；best lower > chosen upper（有版本化容差）才判嚴格次優。有保證及合法反證才能判first loss of guarantee。界重疊、樣本不穩或無足夠證據INCONCLUSIVE；等價解接受。
- 反例分特定policy的完整world+合法防守線（可Core replay）與反證某首選擇不存在共同保證策略的資訊集合adversarial certificate；不能拿一副固定世界或一路任意差打法代替後者。失去保證不等於必宕。
- adaptive W'只能從原W保留相容公開歷史的子集，非空，不注入/調牌；固定牌型不改。已驗證policy未覆蓋分支合法繼續但UNKNOWN，不造罰分。對抗防守非實戰最可能；明示。禁止normal game/ranking調教學全知路徑。

## 5. 工具入口及測試
既有命令（本次未重跑）：
```sh
cd services/bridge_coach/solver
dart pub get
dart analyze
dart test --reporter expanded
# 按 solver/README.md 釘選原生環境
COACH_PYTHON=/tmp/bridge-coach-dds/bin/python COACH_DDS_REAL=1 dart test --reporter expanded
```
```sh
# repo root
python3 -m unittest discover -s services/bridge_coach/corpus -p 'test_*.py'
python3 -m unittest discover -s scripts -p 'test_check_feature_lessons.py'
python3 scripts/check_feature_lessons.py --base <base> --head <head>
# packages/bridge_core: dart pub get && dart test
# services/bridge_gateway: dart pub get && dart analyze && dart test
# apps/bridge_academy_flutter: flutter pub get && flutter analyze && flutter test && flutter build web
```
I01–02待建CLI（solver/tool/coach.dart或等效Dart入口；目前不存在）：
```sh
dart run tool/coach.dart verify --puzzle <id> --seed 42 --budget-seconds 60
dart run tool/coach.dart generate --technique <id> --count 3 --seed 42 --budget-seconds 60
dart run tool/coach.dart benchmark --manifest <holdout> --seed 42
```
--help、JSON結果、failed/invalid非零exit、UNKNOWN不算pass；engine/hash、seed、scope/coverage、budget、policy/witness digest、reject taxonomy。CI只合成/授權fixture，私料不作依賴；native缺失標BLOCKED/skip，與mock分開。heavy benchmark有界手動、不得無授權支出/部署/設備。

## 6. Benchmark 與完成 Gate
必測52唯一/13每手/四座位/NT將牌/部分墩/明手揭露、Core replay、非法/越權/重試/stale/timeout、同資訊一致及暗牌置換不影響公開建議、strategy fusion、等價解、合法反例、UNKNOWN、權利撤回、混合題不露解、fixed/adaptive隔離、normal game不調全知API；安全/合法性零容忍。
- 按技術/難度/合約報正確策略、first error、false accusation、unknown、等價解、反例replay（已發布題100%）、可證明範圍及估計置信。不能以實戰輸贏或DDS單世界當真值。
- 生成attempts、reject、有效率、去重、五級coverage；candidate/validated/published分開。題族隔離100 holdout；未滿明示。
- A deterministic baseline、B+strategy registry、C+solver、D+兩者；同觀察/seed/budget/目標，盲評教學文字；不需未授權LLM API。比較策略正確率、誤診、解釋、有效出題率與耗時。知識無改善則修規格，不增加更多文字。
- 難度盲審與首次無提示成功率/耗時/失誤/樣本數，無人類校準標estimated；首次與重打分離。
- p50/p95、RSS、CPU、timeout、設備；初始工程目標（待實測）預驗證回牌/提示loopback p95≤1s、離線生成搜尋≤60s/題有界，runtime不無界等搜尋。未達標如實報，不降低正確性。

## 7. Agent交付與終止
每切片：核對master/並行diff、bridge-orchestrator及必要specialist、失敗測試→實作→回歸→提交。任何services行為source改動同commit更新FEATURES/ENGINEERING_NOTES（新功能依AGENTS分配不衝突的Mx-Fxx與BC ID，研究標offline）、RESEARCH_REPORTS、CURRENT_HANDOFF（SHA/scope/命令/CI/quota/缺陷/next/rollback）。按AGENTS額度政策；direct master expected SHA/non-force；HEAD前進先檢查衝突；git revert回退。禁止自spawn或假裝背景。QA HOLD/Production NO-GO、原生/素材權利、正常對弈回歸、目標VPS及人機驗收不變。此文不取代實作與實測。

## 8. BC-T00–T05｜選配家用訓練軌（與 I00–I07 並行，不阻塞）
Owner 提供常開家用主機的可能性；硬體/OS/可用資源尚未確認。先完成可重現的本機訓練工具和小規模smoke，再由owner確認目標主機、資源限額與自動啟動。不得將訓練或GPU視為產品交付前置，不得自動發布模型。
| ID / 依賴 | 交付 | 最小驗收 |
| --- | --- | --- |
| BC-T00 / I00 | inventory、硬體probe、版本與安全配置；Reuse First研究入口見04 §5 | 實際CPU/RAM/OS/GPU/磁碟可用性、CPU與可用accelerator smoke、資源預算/停止策略，未確認標BLOCKED |
| BC-T01 / I01 | 原創position生成及teacher標註、權利manifest、family split | Core replay、公開feature與legal mask；相同觀察換暗牌feature不變；DDS-only與共同策略label分離、unknown不冒充最優；train/dev/holdout零題族重疊 |
| BC-T02 / T01 | 小型policy/value supervised baseline（PyTorch） | 原創小批資料可重跑，legal mask、多解soft target、loss/校準、固定dev、checkpoint/resume與OOM/損壞測試；目標1萬→10萬positions，非硬性假數 |
| BC-T03 / T02 | search-guided distillation、belief head（按需）；合法固定牌型self-play/對手池 | 同budget/seed paired比較Core solver/BEN可用基線；主打資訊隔離、同等解、對手不共享私牌；DDS全知與正常self-play分離；先有實測改善再擴RL |
| BC-T04 / T02 | bounded runner、registry、local monitor、原子checkpoint、pause/stop/restart | 中斷/崩潰/磁碟不足/OOM/重複作業/壞checkpoint/rollback；不暴露端口、不自啟，直到owner確認OS與預算 |
| BC-T05 / T03+T04 | 持續生成、訓練、dev評估及候選模型報告；promotion gate | 合法/私牌/證據零容忍；paired CI、不劣化容差及主指標預先固定；sealed holdout獨立評估，未提升不換champion。正式使用需owner與原有release gates |
訓練軌工具待建（名稱可調整，但同等功能與CLI測試必須落地）：`python -m bridge_coach_training probe`、`generate --seed 42 --max-positions 1000`、`train --config PATH --max-steps N`、`evaluate --manifest DEV --candidate ID`、`run --config PATH --max-hours H`、`status/pause/resume/stop`。每次job有硬上限，預設dry-run/no autostart；輸出可機讀報告，單instance lock、非零exit、復原與資源防護；權重/私牌/資料/完整log留家用主機。訓練、部署、排程不是本文件已完成事項。依05 §6。主線next action仍I00；T軌有自己的next欄位，不能把T當I完成。
