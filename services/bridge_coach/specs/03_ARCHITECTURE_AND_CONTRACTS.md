# 03｜架構、資料模型、API 與既有模組重用
狀態：v2 架構收斂；solver已有部分實作，其他依06交付。先核對 repo 原始碼與現行 AGENTS.md。基準查證：packages/bridge_core/lib/src/game.dart 已有 GameState.justDeclareStart、BridgeGame.apply、legalCards、dummyExposed、actorToPlay；packages/bridge_dds_adapter 的公開 export 為完局分析與 Python process；BEN adapter 為 seat-limited。禁止第二套規則權威。

## 1. 模組邊界
- apps/bridge_academy_flutter：重用 Just Declare / BridgeFocusTable、雙語、合法出牌與既有 history UI。新增選題、提示、復盤頁；只接 PlayerView 及公開教學投影。
- packages/bridge_core：保持純 Dart，驗證每條完整分支與事件，不引入 Python/AI/DB。必要增量須回歸。
- packages/bridge_ben_adapter、bridge_dds_adapter：重用已釘選介面，先檢查可擴充的版本與權利，勿把完局 DDS 解封為一般 live hint。
- services/bridge_gateway：權威 session、身份、CAS、actionId、重試；教學 session 獨立路由。不得把訓練路由暴露成一般對弈分析後門。
- services/bridge_coach/solver：重用現有 Dart package bridge_coach_solver，TeachingPosition/OfflineDdsSolver、BeliefProvider/ConditionalBeliefProvider、FiniteWorldVerifier、SuitCombinationSolver、AdvancedSingleDummySolver。新增knowledge/generator/validator/diagnosis/session先在私有Dart模組，確有依賴隔離才拆package。Python僅既有DDS position_worker.py及離線corpus；不另造Python solver/Core/FastAPI。DDS3完局adapter不變，先釘選已驗DDS2.9.0/endplay0.5.12，DDS3 arbitrary-position是後續實證工作。
- packages/bridge_coach_client：若確有共用需求才抽 Dart client，否則先最小 Gateway adapter；不能為架構而造空 package。
- services/bridge_coach/corpus：既有Python離線管線，保留原始5000及語意/牌序/情境overlay；改為按需策略與benchmark研究，不另建training service。離線與runtime分權；大型資料、權重、私牌、DB gitignore，公開manifest僅非敏感metadata/hashes。模型訓練需另經owner核准。
持久化先本機 SQLite（分庫或表權限隔離）；正式多租戶/伺服器持久化另驗收。migration、transaction、backup/restore、rollback 必測。不得擅自部署 4GB VPS；保留容量/安全/授權/真人裝置 gates。

## 2. Domain contracts（JSON schema v1，實作需有 schema/golden fixtures）
PublicPuzzle: puzzle_id, revision, mode(FIXED/ADAPTIVE), objective, public_context {contract, declarer, vulnerability, auction|null, opening_lead, scoring_context}, level, difficulty_confidence, visible_hand_projection。不得包含 W/E、解答、內部分支 ID、隱藏 technique tag（綜合模式）。
PrivatePuzzle: public ref + source/rights, exact world definition, fixed_deal OR candidate worlds, weights/model, solution_policy, counterexamples, technique_ids, validation_evidence, published_version.
PolicyNode: public_history_hash, actor, admissible_actions, action→observation→next, objective_result, proof_scope；相同資訊集合必須共用策略。完整策略可以是 DAG/可執行 policy，不必物化整棵巨樹。
ValidationEvidence: status, objective, assumptions, engine/version/hash, seed, world count/coverage, search bound, timeout, policy_hash, witness/counterexample, exact/approx flags, date。
Attempt: session_id, puzzle_revision, actor, version, action_id, public_event_log, mode, hints, first_attempt, outcome, diagnosis_revision; 原始紀錄 append-only；重打/undo 另開 branch。
Diagnosis: event_version/card_index/trick_number, classification, chosen_value, best_equivalent_actions, regret/bound, assumptions, confidence, witness_ref, explanation_facts。
建議 SQLite tables source_registry, corpus_items, technique_records, puzzle_revisions, validation_runs, policies, attempts, attempt_events, diagnoses, difficulty_versions, model_registry；FK、唯一鍵、immutable revisions、權利撤回/下架狀態；資料庫只保留核准內容。

## 3. API（擬定路徑，沿用 Gateway 現有認證/版本慣例）
GET /coach/v1/puzzles?level=&mode=&objective=&technique= （metadata/允許的篩選，不傳牌譜或 token URL）
POST /coach/v1/sessions {puzzle_id, revision, mode, action_id}
GET /coach/v1/sessions/{id} → PlayerView + public progress
POST /coach/v1/sessions/{id}/actions {expected_version, action_id, owner, card} → committed public events + projection
POST /coach/v1/sessions/{id}/hints {expected_version, tier, action_id}
POST /coach/v1/sessions/{id}/finish（放棄需標記，不偽造打完） /review（僅已完成或明示揭曉）
POST /coach/v1/sessions/{id}/retry → new attempt
POST /coach/v1/feedback {attempt_id, decision, note, consent}
同 action_id/相同 payload 回原 ack；不同 payload 409；stale version 409；非法牌 422 且不 mutation；無權 403/404；引擎 timeout 503 或可重試 job，不默默 random fallback；機密資料不放 GET query/log、trace 或錯誤。中止/cancel/timeout 不宣稱完成。列舉題目、提示、復盤和原始世界權限分離；解答在 reveal 後才提供，無權不得靠猜 ID 得到。
對 normal GameState 不採自適應模式；教學 PuzzleSession 有自己的候選世界集合、public event log、version 與已公開牌狀態，Core 對完整 candidate 做 deterministic replay。不得修改既有 GameState.deal 欄位或將 adaptive score 加入排名。

## 4. v2 實作位置與整合邊界
現有 `packages/bridge_core/lib/src/game.dart`、`player_view.dart` 為規則與公開投影權威。教練服務持有私有worlds/policy，禁止把TeachingPosition/WorldSet/solver result/raw PBN/完整答案manifest編譯進Flutter或Web bundle。Flutter只接公開DTO與action intent；重用 `apps/bridge_academy_flutter/lib/src/widgets/bridge_focus_table.dart`、`bridge_session.dart` Just Declare、`academy/academy_page.dart`、`review/review_timeline.dart`、`learning_progress/`；新增獨立coach controller/API adapter，不改normal BEN。Gateway `services/bridge_gateway/lib/src/gateway_service.dart`、`authoritative_game.dart`、`encrypted_session_store.dart` 為auth/session/持久化重用檢查點，獨立coach namespace/storage，若不適合最小增量，不繞過安全。
PublicPuzzle開局前只metadata；首攻後明手揭露；混合題隱藏技術與解。World digest私有（防字典推測）；完成或明示放棄/reveal後只對授權owner提供允許的解與反例。Evaluation私有含status/exact scope/assumptions/world digest/objective/每合法牌lower-upper/policy digest/witness/budget/model_version；PublicDiagnosis只允許投影facts、classification、evidence_id、confidence與已授權解。Public JSON採allowlist schema/golden，錯誤/日志/analytics不得返回私有物件。Session/revision綁不可變catalog；CAS+actionId。預驗證policy優先，未知分支合法完成但不造regret。

## 5. 家用訓練節點（可選獨立邊界）
待建 services/bridge_coach/training/ Python package/CLI，與Dart產品runtime分離；使用既有Core/solver的有界離線JSONL teacher接口，不重寫規則。不將家用主機當公開Gateway、正式服務或Flutter必要依賴。訓練資料/模型/checkpoint在本機私有目錄，Git僅程式/合成小fixture/匿名manifest schema與aggregate。訓練輸出candidate模型需版本化評估、原子champion registry、明確批准及回退；推論模型只作候選排序/value/估計，Core合法、solver/獨立證據才判策略。預設local-only、無自啟，實際OS/硬體/資源確認後依05 §6及06 §8驗收。
