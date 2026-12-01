# 03｜架構、資料模型、API 與既有模組重用
狀態：待實作。先核對 repo 原始碼與現行 AGENTS.md。基準查證：packages/bridge_core/lib/src/game.dart 已有 GameState.justDeclareStart、BridgeGame.apply、legalCards、dummyExposed、actorToPlay；packages/bridge_dds_adapter 的公開 export 為完局分析與 Python process；BEN adapter 為 seat-limited。禁止第二套規則權威。

## 1. 模組邊界
- apps/bridge_academy_flutter：重用 Just Declare / BridgeFocusTable、雙語、合法出牌與既有 history UI。新增選題、提示、復盤頁；只接 PlayerView 及公開教學投影。
- packages/bridge_core：保持純 Dart，驗證每條完整分支與事件，不引入 Python/AI/DB。必要增量須回歸。
- packages/bridge_ben_adapter、bridge_dds_adapter：重用已釘選介面，先檢查可擴充的版本與權利，勿把完局 DDS 解封為一般 live hint。
- services/bridge_gateway：權威 session、身份、CAS、actionId、重試；教學 session 獨立路由。不得把訓練路由暴露成一般對弈分析後門。
- services/bridge_coach：Python offline + private inference worker；選題、知識、generator、solver、validator、difficulty、diagnosis；不自行修改 Core GameState。Python 版本與 endplay/DDS ABI 在 WP00 實測釘選；可用 FastAPI 但先核對是否已有可重用 HTTP 層。
- packages/bridge_coach_client：若確有共用需求才抽 Dart client，否則先最小 Gateway adapter；不能為架構而造空 package。
- research/bridge_coach_training：離線採集、訓練、benchmark、registry；與 runtime 分開 process、權限、資源。大型資料、權重、私牌、DB 檔 gitignore，artifact manifest 只存非敏感 metadata/hashes。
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
