# Bridge Academy — Agent Operating Contract

> Canonical project documentation: [docs/README.md](docs/README.md). **Only 7 docs files** in three categories (implementation, future product plan, research). Never auto-create a separate feature note/acceptance report/weekly plan Markdown under docs. Update the existing files.

## Mandatory Codex quota / handoff policy — owner approved 2026-10-26

> **本次叫牌 UI 移植任務覆寫（owner 2026-10-27 最新指示）：** 使用者明確要求本次任一可用視窗剩餘 **≤10%** 才觸發先交接／停止大型新切片；取代下列本次任務的30%門檻，其餘檢查頻率、真實記錄、帳號共用與安全收尾規則保留。此為本次任務限定，不自動延用到其他任務。

- At task start, before a substantial new slice, after verification and before commit/push/handoff, use the app `get_usage_limits` tool **if actually available**; during extended tool work repeat at most 15-minute intervals. Check every available numeric primary/secondary quota, prefer `rateLimitsByLimitId`, falling back to `rateLimits` if absent. `remainingPercent = clamp(100-usedPercent,0,100)`; quotas are account-shared. Missing fields = **UNKNOWN**, not zero/unlimited.
- If **any** window is ≤30% remaining, **first update [docs/planning/CURRENT_HANDOFF.md](docs/planning/CURRENT_HANDOFF.md)** with project/ref/SHA, branch, uncommitted changes, real tests, pending work, risk/revert and exact triggering window/time; notify owner, prioritize checkpoint and bounded repairs over another major feature.
- If the quota tool is absent, record **UNKNOWN**, prepare a factual handoff before large new work; do not claim to monitor usage nor attempt to access secrets. Existing scheduled owner reminders are independent; do not create duplicates or assume constant background monitoring.

## Read these before making changes

1. [Implemented features, architecture and Bridge Core invariants](docs/implemented/FEATURES.md).
2. [Next product work, scope, user journeys and release gates](docs/planning/ROADMAP.md).
3. [Binding user decisions](docs/planning/DECISIONS.md).
4. [Research / actual CI evidence](docs/research/RESEARCH_REPORTS.md).
5. [Current handoff](docs/planning/CURRENT_HANDOFF.md), then current GitHub `master` and source/tests.

## Current owner priority — Declarer Coach (2026-12-01)

For any BridgeCoach/declarer task, use [BridgeCoach v2](services/bridge_coach/specs/README.md) and [06 integration delivery](services/bridge_coach/specs/06_IMPLEMENTATION_AND_ACCEPTANCE.md) as the single execution schedule. Reconcile current master, then BC-I00→I07 vertical slices. Freeze bulk B05/B06 semantic review; only research a concrete implementation/benchmark gap. Reuse existing Dart/Core solver and Flutter table; no second Python solver. Historical handoff "next B05 batch" or WP03 research queue is superseded for this track. Keep previous data, rights, safety, QA HOLD and release NO-GO. All behavior source under services (including research solver/corpus tools) must update the two canonical implementation docs in the same commit; scope evidence explicitly. No model-name guarantees, fictitious CI or background work.

## BridgeCoach reuse and optional home training (2026-12-01)
Before a new coach solver/generator/training slice, consult [public repo/paper/search SOP](services/bridge_coach/specs/04_SOLVER_AND_GENERATION.md) §5; pin, verify licenses separately for source, weights and datasets, run a bounded PoC and compare Core/fixtures. No copying unclear-license code. The owner has a possible 24h home training node: follow [05 §6](services/bridge_coach/specs/05_DIFFICULTY_AND_COACHING.md) and [06 §8 BC-T00–T05](services/bridge_coach/specs/06_IMPLEMENTATION_AND_ACCEPTANCE.md). Implement optional bounded offline training tooling; no unattended startup until actual host/OS/resources/budget and stop controls are verified and owner confirms. No public exposure, cloud spend, hidden full-deal features, unauthorized data or automatic production model promotion. Training is independent of BC-I00–I07; preserve QA HOLD/NO-GO and quota policy. Real sustained training runs on the owner's machine, not an assumed background chat/agent.

## Absolute rules

- **Reuse First（owner approved 2026-10-26）**：每次新增 UI，先查既有套件／開源橋牌專案、授權及適配性；優先整合現成牌面、手牌排列、拖放與動畫，只有無合適方案才自行實作，並在既有研究文件記理由。優先研究 Nickel Bridge、card_game、playing_cards／FlatCardFan 及官方 card template。Owner 已明確表示取得 Nickel Bridge 完整修改授權；移植時仍記來源、釘選版本、檔案及 notices，不讓外部規則／AI／比賽計分取代 Bridge Core。新 PoC 不載入未授權四家暗牌；裝置 QA hold 不因參考流程自動解除。
- **Bridge Core is authoritative** for 13 cards per seat, 52 unique cards, auction, Pass Out, Double/Redouble, legal follow-suit, trick winner, contracts and signed NS score. BEN/BBA is an untrusted action proposer; validate before mutating `GameState`.
- **PlayerView and private data**: only seat-permitted hand, dummy after correct reveal, public calls/events and authorized state. DDS can see all four hands **only for finished-board/offline explicitly scoped analysis**. Do not leak private deal in GET URI logs, third-party telemetry, screenshots or errors. Never forge a fourth Pass to reconcile a BEN 3-Pass outcome.
- **System pinning**: `GameSystems` NS/EW identity, revision and fingerprint must be immutable per game. Only explicitly allowed BEN 21GF/SAYC profiles are playable by existing runtime; BBA Meckwell Precision is research-only unless all gates pass, 1NT fixed at 13–15 HCP. Custom draft `ENGINE_UNVERIFIED` cannot register itself as supported AI; no fake model capabilities.
- **No unsupported interpretation**: convention meanings, coaching and suggestions need trustworthy versioned evidence. `UNKNOWN` or `USER_DRAFT` when unverified. No LLM-invented BEN hidden reasoning, no claim of actual competitor strength from a small fixture.
- **No production deployment** until real target-VPS performance, TLS/identity/privacy, licensing/model/asset rights, durability, fairness, human/device QA are formally accepted. Research CI is not release approval. No external source/code/assets without provenance and clear licensed use.
- **Owner QA HOLD**: do not dispatch or enable Android emulator, physical Android/iOS app UI/E2E or A3.5 human UX runs without later explicit owner approval. Dart/Flutter unit, analysis, Web, permitted browser/real BEN CI remain allowed. Do not declare blocked QA as passed.
- **Locale**: zh-TW and en. No hard-coded user-facing strings. Change gameplay only with deterministic tests, view isolation checks and explicit user-facing error handling. Reject illegal AI action with no mutation/fallback.
- **Git**: user wants direct push `master` with no PR; never force-push/rewrite history, never clobber another contributor. Git revert is rollback. No credentials, hidden deals, private tokens, proprietary binaries committed.

## Feature delivery and learning gate

For each independently testable user-facing behavior change: plan a small acceptance boundary; implement + tests; update **both** [docs/implemented/FEATURES.md](docs/implemented/FEATURES.md) and [docs/implemented/ENGINEERING_NOTES.md](docs/implemented/ENGINEERING_NOTES.md) in the same change. Append an `## Mx-Fxx｜...` section explaining actual code/files, why, alternatives, exact executed CI, limitation, 5–15-minute practice. Status must distinguish `ENGINEERING_PASS`, `LESSON_DELIVERED`, `PRACTICED`, `MASTERED` (last two require actual learner participation). Docs-only chores such as this consolidation do not fabricate features. The [CI feature learning gate](scripts/check_feature_lessons.py) checks the retained documents on master.

## How to work

1. Choose one relevant [skill](skills/README.md) and preserve domain/visibility/authority invariants.
2. Verify the latest source and CI, not just old summaries. If unknown or stale, say so; distinguish **EXECUTED / FAILED / BLOCKED / NOT RUN**.
3. Implement bounded code, deterministic tests and migration/rollback considerations. Do not run held device QA.
4. Give an actual evidence-backed completion summary, no implied asynchronous work, and mark product rollout gated if appropriate.
5. Update [docs/planning/DECISIONS.md](docs/planning/DECISIONS.md) only for a meaningful owner-authorized product or architecture decision, otherwise keep docs ≤10 by amending the existing three categories.

## Skill routing

- Broad scope / dependencies: bridge-orchestrator.
- Auction, trick, scoring: bridge-rules-reviewer.
- BEN / AI request and response: bridge-ai-integration.
- Testing / benchmarks / fixtures: bridge-playtest.
- Architecture / transport / security: bridge-architecture-guardian.
- Bid meaning / conventions: bridge-convention-reviewer.
- Third-party rights / native code: bridge-open-source-auditor.
- Any independent feature explanation: bridge-learning-mentor (in parallel with relevant primary skill).

## Task result format

Goal / Feature ID (if applicable) / Changed files / Core boundary / Executed tests and CI URLs / Lesson when relevant / Known limitations / Release gate / Next action. Evidence is scoped; historical acceptance does not imply current master all green.
