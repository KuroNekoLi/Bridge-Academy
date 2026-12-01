# Bridge Academy｜研究與驗收整合報告

> 更新：2026-10-27。此檔是現行唯一研究報告，整合 BEN、Precision、自訂約定、開源／授權、平台 UX。可用 Git 歷史還原先前 190 份文件的完整驗收與教學資料；刪除 docs 文字不等於移除原始碼／測試。

## 證據定義

| 狀態 | 能證明 | 不能代表 |
| --- | --- | --- |
| IMPLEMENTED | 有程式及可追測試 | 已正式營運或已上架 |
| SCOPED VERIFIED | 指定 SHA／環境／fixture 的實測成功 | 所有裝置／長時間／完整品質已過 |
| RESEARCH ONLY | 有獨立原生或模型可行性證據 | 正式可玩制度、競賽牌力 |
| NOT RUN／BLOCKED | 尚無完成證據 | 不能自動標成 PASS |
| RELEASE NO-GO | 尚缺發行要件 | 不等於證明技術不可能 |

## 精確來源與模型雜湊（規格追溯，不構成授權）

- BEN source：`lorserker/ben@ad8608af6e6bfe095863023f344f3cb2cbafec3d`。本次多制度研究使用候選固定版；既有 BEN smoke 的舊版 pin 不得未經驗收就取代。
- 21GF bidder：`BEN-21GF-8742_2026-10-22-E30.keras` SHA-256 `33ff95fe85ed29c9b1c1cd5ac8d6f9516f7d3d4547b17384fbdfadba56f69efd`。
- 21GF info：`BEN-21GF-8742-Info_2026-10-22-E30.keras` SHA-256 `486a692d9e517fc9dd96728f55040044af5fb787c3807605665f17fff3473cec`。
- SAYC bidder：`BEN-Sayc-8730_2025-04-20-E30.keras` SHA-256 `6824fb96264d6536709b3c4d3fa989f321f5886662cfcb3a0e5c1e3c5cb67c32`。
- SAYC info：`BEN-Sayc-Info-8730_2025-04-20-E30.keras` SHA-256 `b87513a3f40fbdee65bc53977f6746c3c9cd4816de276bf3adcbbd2d44113abc`。
- BBA Meckwell V1 原生 Convention Card：`BBA/CC/Meckwell.bbsa` SHA-256 `5c2a6c8d84094a0a9efd2cefe98a93983185140e6bde81b2520086b8b27d9cbc`。
- 逐項 SHA 由 [model inventory](../../scripts/ben_m12_inventory.py) 和原生研究 CI 驗證。**雜湊辨識與模型／native binary 商用託管／再散布權利完全不同**。


## BEN：2/1 與 SAYC 兩制度

固定 BEN 上游 `ad8608af6e6bfe095863023f344f3cb2cbafec3d`，Python 3.12.15／TensorFlow 2.21.0／Keras 3.15.1。BEN `playsSystems` 有 21GF-GIB、21GF、SAYC；`BEN:` 對手設定為 read-only，Precision 不屬於其 Neural 可玩制度。

| 階段 | 實測與證據 | 判斷 |
| --- | --- | --- |
| M1.1 | systems.conf／模型／Mock 靜態驗證 | 靜態通過，不是 API |
| M1.2 | 真 BEN `GET /`、模型 SHA；[CI #40075250217](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40075250217) | 開機 9.03 秒、RSS 輪詢約 879MiB；當時尚未跑 /bid |
| M1.3 | [真 BEN CI #40076846012](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40076846012)，16 組情境 × 21GF／SAYC | **32/32 /bid**、基本合法性與未知制度 400 檢查通過、3 個抽樣 forcing 未出現 PASS、1 組差異 |
| M1.4 | 同版本單 Worker 並行 1／2／4、雙 Worker 監測 | GitHub Runner 限定小樣本，非 VPS |
| M2.1～M2.5 | 不可變 NS/EW `GameSystems`、Gateway/Adapter/Flutter 選型、[真雙局 CI #40087851963](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40087851963) | 兩種相反配對各完整 52 張／13 墩，有效計分；不是專家制度品質認證 |

## M1.4 效能觀察

[CI #40076200888](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40076200888)，單 Worker 每組 16 requests：c1/c2/c4 p50 = 26.0／35.3／78.7 ms，p95 = 89.2／98.2／126.1 ms，throughput = 28.6／38.3／42.3 req/s。兩個 Python Worker 合計輪詢 RSS 約 **1.95 GiB**，單 Worker 約 **1.01 GiB**。較新 [CI #40076846012](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40076846012) 也 success，c1/c2/c4 p95 約 110.3／130.5／161.0ms；顯示短時測量會波動，不能拿來推定穩態 SLO。CPU 時間主／次約 2.25／1.71 CPU-seconds（不是實機 CPU %）。

測試使用降低模擬負擔的 NN-biased BEN 配置，BBA/PIMC/SuitC 停用；不是 2vCPU／4GB VPS 實測，亦不是完整版 BEN。研究初步傾向**單 Worker 多模型＋有界 queue**；公開服務仍 **NO-GO**。

## 限制與重現

16 組情境未經橋牌專家逐一審核，兩制度只有 `1S–P–2H–P` 情境回應不同（曾觀察 21GF `4H`，SAYC `3H`）。**不同不等於更好或正確**。100+ expert golden、完整服務成本、長時真 bid/lead/play、模型權重與 native binaries 的商用再散布權利仍是 release gate。

工具：[benchmark](../../scripts/ben_multisystem_benchmark.py)、[fixtures](../../scripts/fixtures/ben_multisystem_m13.json)、[CI](../../.github/workflows/ben-m13-m14.yml)。原始詳表可查前一版 Git 歷史／Actions artifact。

## Precision Club 研究

**ENGINEERING RESEARCH PASS／COMPETITIVE PRODUCT NO-GO**。

## 已確認的制度與引擎

產品唯一釘選變體 `BA-PRECISION-MECKWELL/r1`，原生 BBA／EPBot `Meckwell.bbsa`，**1NT＝13–15 HCP**。這與外部 Meckwell Lite 13–16 不相容，不得混版。BEN Neural `playsSystems` 不含可玩 Precision，也沒有經證明的 Precision neural opponent reader；本研究透過獨立 [bridge_precision_adapter](../../packages/bridge_precision_adapter/) 與 [原生 sidecar](../../scripts/precision_m33_sidecar.py) 提出叫牌，再交 Bridge Core 判合法。

## 真實測試

| 測試 | 實際證據 | 限制 |
| --- | --- | --- |
| 原生 Precision spike | [CI #40092096757](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40092096757)：8 次開叫、4 個強 1♣ 候選 | 非整局，不是正式最優叫牌 |
| 原生 Provider | [precision-m33-provider](https://github.com/KuroNekoLi/Bridge-Academy/actions/workflows/precision-m33-provider.yml) | 只在固定真 BBA artifacts 且白名單下執行 |
| mixed partnership | [CI #40103865733](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40103865733)：SAYC／Precision 及 21GF／Precision 配對研究，固定整局 52/13 | 出牌是合法訓練策略，不代表高牌力 |
| 原生開叫效能 | [CI #40102968596](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40102968596)：1000/1000 次原生 **開叫 API**，p50 9.46ms、p95 12.96ms、約 77MiB RSS；[重測 #40103865733](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40103865733) p50 7.05ms、p95 10.03ms | **不是 1000 副完整牌局**，也不是 BEN 全模型記憶體 |
| 出牌推論研究 | [CI #40105701070](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40105701070)：使用真 BBA `find_info` 推估各座位花色長度，再只在 `PlayerView.legalCards` 選牌 | 研究啟發式，非訓練好的 Precision-aware neural cardplayer |

## 證據不足之處

尚無專家審核的充分 forcing／競叫／Alert Golden corpus、同牌同種子 MP/IMP 對照、1000 副完整隨機牌局、目標 VPS 長時負載、Android/iOS QA 或完整發布授權檔。使用者已表示 BBA 許可涵蓋必要使用，**仍須逐一保存原始許可條款、版本、SHA 和 notices**；不以口頭授權自動推定所有其他原生 binary 與模型 weights 可再散布。

相關 [固定 Precision 規格](RESEARCH_REPORTS.md)、[產品下一階段](../planning/ROADMAP.md)、[發布門檻](../planning/ROADMAP.md)。

## 自訂約定與公開叫牌教練

**工程功能已實作，完整可玩自訂 AI／最佳叫品教練未完成。**

## M4：安全的本機草稿

已實作 SAYC／2/1 有限 Convention Card 編輯、碰撞／Schema 驗證、不可變 SHA 鏈結 revision、版本 diff、fast-forward-only 備份匯入、公開 auction 上的使用者規則意義預覽、專家審查待辦。Gateway 對 `customDraft`、偽造 `SUPPORTED`、不符合法定 allowlist 的 profile 明確拒絕；已編輯卡標 `ENGINE_UNVERIFIED`，**不能改 BEN/BBA 的真實模型決策**。

實測：[M4 Domain 30/30 + Flutter 6/6 #40139400430](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40139400430)；[Gateway 49/49 #40139293120](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40139293120)。專家審查包的所有情境 **NOT REVIEWED／NOT RUN**，不是 100 個 expert Goldens。

## M5：來源可核對的公開叫牌教練

已實作 `PublicAuctionCoach`、雙語 Flutter 頁面、Gateway 完局公開 auction review。根據 dealer、公開叫品、NS/EW 固定 profile 與 fingerprint 顯示來源；無已驗證規則回 `UNKNOWN`，本機草稿標 `USER_DRAFT`。不讀別人的隱藏手牌，不宣稱解釋 BEN 內部推理。

[真 M5 CI #40154923631](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40154923631)：Conventions 36/36、Flutter Widget 5/5、analyzer PASS。真 AI 候選比較、來源專家核准、使用者手機完整 E2E 尚 **NOT RUN**。

## 仍未解決

需要可信的自訂約定引擎能力白名單、雙向 opponent-reader、artifact hash、迫叫／競叫／Alert 100+ 專家 Golden，才能准入可玩自訂制度。AI Coach 若要提供最佳叫品，須有可重現 BEN/BBA 及專家評分，不能虛構。

下一步與發行障礙見 [Roadmap](../planning/ROADMAP.md)／[Release](../planning/ROADMAP.md)。

## 模型／原生授權與目標 VPS

截至 2026-10-26，**研究通過 ≠ 正式商業發布授權**。

| 元件 | 目前用途／版號 | 未通過的發行條件 |
| --- | --- | --- |
| [BEN](https://github.com/lorserker/ben) | NN，候選 `ad8608af6e6bfe095863023f344f3cb2cbafec3d`，source GPL-3.0 | 模型 weights／native binaries 權利逐項審核 |
| BBA／EPBot | Meckwell Precision V1 本機 native 研究 | 使用者說明已取得許可；仍需留存原文、再散布/託管許可及 notice |
| DDS | 完局雙明手分析 | 終局視角、元件來源與發布 license |
| `playing_cards 0.4.1+11` | Flutter 牌面 render-only，registry SHA256 `392d5e42317ec657f6814a282e6bb70942c6599d22dac89cdc741a8b2b095d09`，package Apache-2.0 | bundled Wikimedia 圖像可能被打包；需逐張查授權或排除 |
| `card_game 2.0.0` | 動畫套件候選 | **未安裝／未核准** |

## 模型身份與核驗

[SHA inventory](../../scripts/ben_m12_inventory.py) 對模型與 native 依賴逐項計算 SHA256；[真 BEN CI #40075250217](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40075250217) 已成功開機與宣告 systems。21GF bidder `33ff95fe85ed29c9b1c1cd5ac8d6f9516f7d3d4547b17384fbdfadba56f69efd`；SAYC bidder `6824fb96264d6536709b3c4d3fa989f321f5886662cfcb3a0e5c1e3c5cb67c32`。**Hash 只能證明檔案身份，不能當作商用授權**。完整 info/native 清單在整理前 Git 歷史的 `BEN_M12_PINNED_ASSETS.md`。

## 真 4GB VPS 尚未驗證

[CI benchmark](RESEARCH_REPORTS.md) 是 Ubuntu Runner、短時 NN-biased、BBA/PIMC/SuitC disabled。單 Worker 觀測約 1.01 GiB RSS、雙 Worker 約 1.95 GiB，**不能推定**目標 2vCPU/4GB VPS 可行或不可行。

發布前在目標主機逐組測 concurrency 1/2/4/8、整局 bid/lead/play、冷啟與長時 CPU/RSS/p50/p95/p99/429/5xx、重啟與備援。成本還需 DAU、每局 requests、供應商實際報價（日期／幣別）、TLS、儲存、備份與監控。不假設免費。

**Production NO-GO**：TLS、identity、模型權利、隱私、VPS 真測、A3.5/Android/iOS hold 均未解除。發行準則：[RELEASE_CHECKLIST](../planning/ROADMAP.md)。

## 平台與 UX 真實測試

將零散 Flutter／Chrome、A1～A6、B1～B6、C1～C3 驗收濃縮為玩家體驗與平台研究。完整功能清單在 [FEATURES](../implemented/FEATURES.md)。

## 已觀察到的進展

| 面向 | 受控證據與解讀 |
| --- | --- |
| Bridge Core | [CI](https://github.com/KuroNekoLi/Bridge-Academy/actions/workflows/bridge-core.yml) 覆蓋 Auction、合法出牌、終局及計分；歷史 Pass Out 三次紀錄缺口不可自動補造 |
| 真 AI 完整牌局 | [Chrome → localhost Gateway → 真 BEN #38849429500](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/38849429500) 有一副固定 52 張、13 墩端到端成功；不是公開主機多使用者 |
| 牌桌與工作區 | [Flutter Web／Chrome #40255094253](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40255094253)：198 個測試、Web build／Chrome scoped PASS，新增打牌/學院/複盤/我的工作區、牌面 renderer 和叫牌手牌 |
| 窄屏牌列 | [後續 #40256171652](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40256171652)：200 個測試、Web／Chrome scoped PASS，手牌可橫向捲動、保留點擊大小；不是全桌動畫 UX 完成 |
| 本機持久化／歷史 | 有加密 checkpoint、replay、PBN 輸入輸出、搜尋統計及練習；不能當成 remote durable history |
| 練習與教學 | 四局、Just Declare、叫牌練習、非排名每日練習、學院、DDS 事後複盤已逐步有 scoped 工程驗收 | 

## 重要限制

Flutter Web 受控測試、Android 模擬器、Android/iOS 實機各是不同驗收層級；**使用者目前要求暫緩 A3.5 與裝置 QA**，不可在未明確批准前啟動，也不能稱為發行已通過。

`playing_cards 0.4.1+11` 已用於可見牌渲染，來源與 Apache-2.0 package license 已初審；未使用的內建 Wikimedia 圖像仍可能被打包，公開二進位檔發行前須逐項排除／查核。Flutter Widget 不接管發牌、Bridge Core 法則、完整暗牌或網路認證。

## 後續 UX 研究題目

U3：單屏佈局、可中止出牌/收墩動畫、合法目標與錯誤重試、320/375/768/1280px、2×字體及輔助科技。U4：持久 Gateway session/雲端 history，不能冒用本機 checkpoint 的測試成果。正式準入規格見 [產品路線](../planning/ROADMAP.md)。

## Precision V1 制度身分（不可默默更換）

- 唯一 profile：**BBA Meckwell Precision V1**，`BA-PRECISION-MECKWELL/r1`，native `System type=3`，上方固定 `Meckwell.bbsa`，不可冒充 BEN 的可玩 Neural `PRECISION` 模型。
- **1NT 開叫＝13–15 HCP**；不是 Meckwell Lite 的 13–16 HCP。外部 Meckwell Lite 文章只能做差異參考。
- 來源卡已確認的設定 flag：`Precision 2D=1`、`1M-3M blocking=1`（inviting=0）、`Jacoby 2NT=1`、`Drury=1`、`Blackwood 0314=1`、`Weak natural 2M=1`。**卡片設定不等於專家已核准所有策略語義**。
- 1♣、1♦、1NT 13／15／16 邊界、競叫、迫叫、Double/Redouble 與 Alert 尚須 ≥100 專家 Golden 牌例及對手 reader 能力證據。版本與 card SHA 變更需要新修訂版，不可破壞既有 GameSystems 重播。
- 專案擁有人表示 BBA 使用權涵蓋商業託管／修改／散布；repo 仍需留存逐元件授權原文與正式 notices。**原生研究 ≠ 精準制度競賽級牌力或正式發布許可**。
- 相關程式：[PrecisionBiddingProvider](../../packages/bridge_precision_adapter/lib/src/precision_bidding_provider.dart)、[EPBot sidecar](../../scripts/precision_m33_sidecar.py)。


## 代表性 CI 與範圍

| 局部驗收 | 實際 CI | 未驗證的延伸 |
| --- | --- | --- |
| Core 規則／計分 | [Bridge Core CI](https://github.com/KuroNekoLi/Bridge-Academy/actions/workflows/bridge-core.yml) | WBF 認證競賽／正式裝置 |
| 真 BEN 52 張／13 墩 | [Chrome→Gateway→BEN #38849429500](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/38849429500) | 公網安全／持久多人服務 |
| 21GF／SAYC 兩側不同制度 | [兩局真 BEN #40087851963](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40087851963) | 專家 100+ goldens 與進階競叫牌力 |
| BEN M1.3/M1.4 A/B 和容量 | [真 BEN CI #40076846012](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40076846012) | 實際 OVH 4GB VPS 與完整模擬 SLO |
| 原生 Precision 開叫 | [CI #40092096757](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40092096757) | 所有 Precision 叫牌分支 |
| 1000 次 native 開叫 benchmark | [CI #40102968596](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40102968596) | 1000 副完整 13 墩比賽 |
| Precision 混合合法整局 | [CI #40103865733](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40103865733) | 競賽級神經出牌實力 |
| Flutter 工作區／牌面 | [198 測試 #40255094253](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40255094253) | 手機真人測試／完整動畫 |
| Flutter 窄屏手牌 | [200 測試 #40256171652](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40256171652) | 全牌桌 320px UX 完工 |
| M4 本機自訂草稿與 Gateway 防注入 | [CI #40139553945](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40139553945) | 可執行自訂 AI／專家 Goldens |
| M5 公開叫牌 Coach | [CI #40154923631](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40154923631) | 真 BEN/BBA 最佳叫品解釋 |
| Gateway 真 BEN 全牌局＋Chrome 明手互動 | [CI #40437523925](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40437523925)，SHA `9c6de50` | 該 SHA 的 Gateway 13 墩／52 張全牌局及明手互動流程成功；非 owner-held 真人 UX 或發布核准 |

**來源規範**：GitHub Actions 必須看明確 SHA、環境、fixtures、status 和 logs；舊成功 run 不等於最新 commit 的端到端全面放行。完整版的歷史逐檔報告在刪除前的 Git 歷史中仍可檢索。

## 競品與技術借鑑的著作權界線

### Reuse First 核對（2026-10-26）

### Reuse First 實作核對（2026-10-26）

| 候選／immutable identity | 使用與實際結論 |
| --- | --- |
| [Nickel Bridge](https://github.com/brannondorsey/nickel-bridge/tree/92a81b5e81cb7aac2eabc147e82f18e0040b512e)，SHA `92a81b5e81cb7aac2eabc147e82f18e0040b512e`，commit 2026-09-26 | 已讀 HandFan、PlayingCard、AuctionGrid、BidBox 的互動契約，追查 Board 與 TrickArea 的 staging／legalCards／motionOK。React TSX 不能直接充作 Flutter Widget；其 selected/confirm、public projection 可借鑑；inFlight／staged myTurn false 的演出鎖不能照搬，因本專案動畫不應延遲合法回合。此輪不複製程式／CSS／素材，不使用其 AI／計分。Owner 完整修改授權聲明仍有效，實際移植另記對應檔案／notices；上游 README 的 glossary CC BY-SA 與模型／DDS 權利不由 UI 授權推定。 |
| `playing_cards 0.4.1+11`，既有 registry archive SHA256 `392d5e42317ec657f6814a282e6bb70942c6599d22dac89cdc741a8b2b095d09`；FlatCardFan source SHA256 `c0c6e35f95fcfafc648a299340e49c982ca159811797e74e32ff621bda6c6717` | **ACCEPT_SCOPED／M2-F60**：直接呼叫已安裝 package 的 FlatCardFan，不 vendoring 原始碼；Apache-2.0 LICENSE 已讀，保留 package notices 與 Flutter license registry。只在可見步距 ≥48px 的寬度使用；窄屏／大字體退回可及捲動。正式 app 無新依賴，原有 Wikimedia 資產發行核對仍開放。 |
| [card_game 2.0.0](https://pub.dev/packages/card_game/versions/2.0.0)，published 2025-04-28，archive SHA256 `d5f0720c3f320fda8adc17f02f155f94fea799efa6dd557091fc60ca4f8055d9`，repository [JLogical-Apps/card_game](https://github.com/JLogical-Apps/card_game) | **ISOLATED RESEARCH／正式採用 BLOCKED**：archive checksum 已自行核對，MIT LICENSE（Copyright 2025 JLogical）已讀；不修改／複製上游 source。獨立 experiments package 釘選版本與 lockfile；app 不依賴它。三項 probe 測試保留重現，不代表上游已修復。 |

**Nickel 來源檔案（上述 SHA）：** `web/src/components/game/{HandFan.tsx,PlayingCard.tsx,BidBox.tsx,AuctionGrid.tsx,TrickArea.tsx,fanLayout.ts}`、`web/src/pages/Board.tsx`；`docs/design-brief.md` 明示其舊狀態描述不能取代已出貨 source。M2-F61 參照 `TrickArea.tsx` 的 seat compass、public state diff glide 與 collect sweep 互動概念，依本專案 PlayerView 在 Flutter 實作；沒有複製 TSX／CSS／素材，亦未採用上游延遲操作的 staging。這是來源／契約核對，沒有宣稱逐行移植或完成其整個 app 授權 inventory。

**card_game 真實相容性結果：**

1. `CardLinearGroup.getDraggableCardValues` 以尾端 stack 長度判定 maxGrabStackSize；設 1 時非最後一張回 null，不能直接當橋牌「任意合法單張」。PoC 以公開 API subclass 改成只提議一張允許牌，沒有自訂橋牌法則。
2. 實際拖放後同步鎖住同版本提案，上游 `lib/src/cards/card_game.dart:200` 在 drag-end 重新呼叫已停用的 grab getter 並 `!`，重現 TypeError。測試先驗證只送一次 proposal、Core version 仍為 1，並明確捕捉這個既知錯誤；沒有把測試綠燈說成產品可玩。
3. `card_game.dart` 的 AnimatedPositioned／DateTime 判定使用固定 300ms；MediaQuery disableAnimations=true 時 probe 仍觀察到非零 duration。尚無可用的上游 public duration override，因此必須有受測 upstream fix／明確 patch 才能通過我們的取消／reduce-motion gate。

PoC custom style 只顯示已授權 Card.code，沒有匯入 52 張 SVG 到主 app；上游 package 自帶 assets，未逐張驗證其獨立授權，正式 binary 採用前仍需 inventory／排除。直接相依 collection（BSD 類 LICENSE）、equatable、flutter_svg、provider 及 nested（MIT LICENSE）已讀 installed LICENSE；完整 transitive list／版本／hash 在 [probe lockfile](../../experiments/card_game_probe/pubspec.lock)。CVE／全平台與長期維護評估 **NOT RUN**，不推論沒有問題。保留原 package LICENSE 義務，不宣稱 GitHub 公開即任意授權。

**可重現命令／環境：** Windows、Flutter 3.47.8／Dart 3.13.7；在 `experiments/card_game_probe` 已執行 `flutter pub get --enforce-lockfile`、`flutter analyze --no-pub`、`flutter test --no-pub --reporter expanded`；analyze 無問題、probe 3/3 PASS＝已重現 gate，不是正式採用 PASS。主 app 最終 220/220、Web release PASS；新 SHA Chrome／probe CI 待 push。後續先決定是否做小型 upstream patch（必須保留 exact source/license/patch/test），再考慮接管拖放；暫不為替換而重寫全部現有 UI。

Owner 已授權 Reuse First 與 Nickel Bridge 修改；實際釘選、授權界線、相容性探查及 M2-F60／F61 結論以上表為準。[Flutter 官方 card template](https://github.com/flutter/games/blob/main/templates/card/README.md) 可作後續參考，bridgegui 尚未釘選或複製；bridge_game 不因 UI 需要引進第二套規則。Nickel 完整依賴／素材 inventory、card_game package SVG 獨立權利與發行核對仍未完成。

驗收 PoC：只餵公開固定 fixture 或 seat-filtered PlayerView → 自訂牌面 adapter → 點擊／拖曳 action intent → 原 Session／Gateway → Core validation → 新投影驅動動畫。保留 BEN 制度、計分與 server action ID。四人隱藏手只顯示數量／牌背，不把真暗牌塞進 isCardFlipped。Web 52 unique／13 tricks、明手控制、非法動作無 mutation、stale drag／取消、同 ID 重試與 reduced-motion 必測；裝置 QA 不在此 PoC 自動解除。來源、版本／SHA、license、notice、使用邊界及實測結果寫本節，沒有合適方案才記理由自製。

BBO、新睿、BBO Trainer 可以當作練習分類、牌桌操作與玩家旅程的比較對象，不授權複製其程式、API 私有協定、素材或教材。Flutter `playing_cards 0.4.1+11` 採用於可見牌面渲染，Apache-2.0 package 仍有未使用的內附 Wikimedia 圖像可能被打包，正式釋出要排除或逐項查核；`card_game 2.0.0` 僅是備選，未正式採用。


### 2026-10-27 手機扇形與公開墩座標適配

**M2-F65 視角適配：** 已重新讀取 pinned Nickel `92a81b5e81cb7aac2eabc147e82f18e0040b512e` 的 `web/src/components/game/TrickArea.tsx`；其 flipped 時用 `seats` 對應畫面 slot 並讓 glide／collect 依同一座位定位。本次沿用此顯示契約，把既有 Flutter BridgeTrickGeometry 擴為四座位 viewer mapping；無新相依、無複製 TSX／CSS／素材。純座位轉換不需另一套牌桌／規則 framework；真實座位和 PlayerView 權限保留。上方明手面板繼續以真實座位標示，防家時不假裝其為上方搭檔。測試與限制見 M2-F65 工程導讀。

重新核對上述 pinned Nickel 的 `HandFan.tsx`：其 selected card lift、第二次點牌提交，以及 `TrickArea.tsx` 的共用 slots／flight layer。本次將互動契約寫成 Flutter 的本地 `_selected`、FlatCardFan preview overlay 與 BridgeTrickGeometry；沒有複製 TSX／CSS／資產，也沒有引入上游 action staging、AI 或完整暗牌。正式app仍使用原版本 playing_cards；card_game 的正式採用缺口沒有因此消失。手機由完整扇形＋確認解決原48px gate導致無法同屏看完13張的問題，寬牌列與大字體退路仍可用。實測詳見 M2-F63／F64 工程導讀；Android／A3.5 仍 HOLD。

### 2026-10-27 叫牌同等程度移植：來源與缺口（尚未實作）

重新讀取Nickel pinned SHA `92a81b5e81cb7aac2eabc147e82f18e0040b512e` 的 `web/src/components/game/BidBox.tsx` 與 `AuctionGrid.tsx`。BidBox將38叫品按合法集合停用，以最低合法叫品開始的最多4階窗口呈現、折疊較高階；選取與確認分開，busy／waiting鎖整盒，最低合法階改變時折疊展開失效。AuctionGrid按N/E/S/W四欄、dealer前補空格、pending位置、固定欄頭與自動捲到最新行，公開叫品可inspect。以上是本次已讀source的行為，不表示已搬入Flutter；未複製上游source／CSS／資產，owner授權與其他第三方權利仍依前述範圍。

現行Flutter BridgeBiddingBox仍為階數／花色Dropdown及直接Pass/X/XX，三處caller是一般Local桌、Gateway桌、專注桌；歷史toolbar仍是Chip串列。PlayerView沒有legalCalls，JSON欄位檢查嚴格；Core的合法性位於BridgeGame._applyCall。下一實作需先提供Core共用的公開auction合法叫品介面，讓UI依Core合法集合呈現；避免Flutter再寫一套規則，亦避免未處理Gateway schema就硬加欄位。另須移轉a3_bidding_box_test及browser_ben/browser_gateway_real中操作bid_level的舊流程。上游叫品inspect的SAYC說明不能直接套在本專案任意NS/EW制度，未知仍UNKNOWN。secondary30%門檻已觸發，此輪只完成研究／交接，功能與新測試NOT RUN。

### 2026-10-27 CI 範圍精簡：隔離 card_game probe

`experiments/card_game_probe` 是獨立研究程式，不是 Flutter app 的依賴或 release gate。過去任何 app、Core 或 BEN adapter 路徑變更，都會在 Flutter 主 CI 額外執行該 probe 的 dependency fetch、analysis 和相容性測試，造成與該變更無關的重複成本。現將它移至 `.github/workflows/card-game-probe.yml`，只在 probe 變更時執行或手動派發；workflow 定義本身可手動驗證。主 Flutter CI 保留 app analyzer、完整 app tests、Web release build 與 Chrome UI／checkpoint 驗收。probe gates 未刪除，仍可獨立重現；新 workflow 在 SHA `d5f9a634e0834ecd4d68a915904585d21f1f405a` 的 run [#40485202644](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40485202644) **success**。

同一輪 path audit 發現共用 `app_copy.dart` 會無關地啟動 M4、M5 及 Precision research tests。專項 workflow 現只由各自 domain／feature／test source 觸發，不因通用牌桌文案更新而重跑；重型 workflow 定義變更不再自動啟動整套測試，可從 workflow_dispatch 手動驗證。Core、M4/M5/Precision 功能檔與專項 tests 的 path gates 保留。這是減少誤觸發，不是移除產品驗收。


### M2-F66／F67 實際Flutter適配（2026-10-27）

**來源：** Nickel Bridge `92a81b5e81cb7aac2eabc147e82f18e0040b512e`，`web/src/components/game/BidBox.tsx`、`AuctionGrid.tsx`。本輪已實作成熟互動契約，不再只停留研究。新Flutter BridgeBiddingBox／BridgeAuctionGrid的檔頭有來源指引；沒有複製TSX/CSS/圖像，也無新第三方runtime。Owner修改授權聲明沿用；這不替模型、DDS、其他圖像授權作保證。

BidBox移植直接叫品、最低合法階4階窗口／高階展開、所有Call先選再確認、等待整盒鎖與過期狀態清除；適配Flutter以固定短viewport內捲避免手機dock長高。合法集合不是上游規則，而由本專案Core同一validator產生，不改投影JSON。AuctionGrid移植N/E/S/W四欄、dealer padding、pending/本人、固定header、最新列追蹤、公開call inspector；最新call以背景高亮，未照搬上游逐口動畫排程或SAYC意義。第三方素材inventory仍是獨立待辦。實際測試／CI與限制以F66/F67工程導讀及CURRENT_HANDOFF為準；舊「尚未實作」段落是前一配額checkpoint，非現況。

### M2-F69 教學遮罩套件評估（2026-10-29）

採用 `overmark 0.2.0`（MIT；[pub.dev 套件與版本](https://pub.dev/packages/overmark)、[授權](https://pub.dev/packages/overmark/license)、[GitHub 原始碼](https://github.com/Firdan16/overmark)）做 spotlight 與 action-gated 教學外殼。其 action step 能讓 spotlight 洞口接收原控制項輸入，並由宿主在真實操作完成後呼叫 `completeAction`；符合叫牌與出牌不能因單純點擊／送出 callback 就視為 Core 接受的需求。已釘版本並在 app dependency lock；未複製套件原始碼或資產。套件是新且採用度有限，這次只採用其教學 overlay，不依賴其狀態持久化；若套件 API 不適用，可退回 Flutter `OverlayEntry`，維持同一個投影 ack gate。此套件不是規則、牌面或 hand-fan 引擎。

### M2-F71 Flutter 牌面套件實際整合（2026-10-30）

依 Reuse First，使用 lockfile 中的 `playing_cards 0.4.1+11` `PlayingCardView` 呈現完整牌面，`BridgeCardFace` 只轉換已授權 Core card；FlatCardFan 繼續處理手牌排列。本次把標準桌與專注桌的明手流程統一為四欄花色總覽 → 單一花色完整牌列 → 返回總覽，玩家扇形手牌也共用。

這是元件與互動整合，不是程式碼逐行移植 Nickel，也不宣稱與 BBO／新睿畫面相同。套件 Apache-2.0 授權只說明套件程式碼；其內附 Wikimedia 圖像的個別授權仍需釋出盤點。本次定向互動測試 28/28 PASS；analyzer、Web/Chrome、遠端 CI 與 owner-held 裝置 QA 未執行。


## 2026-12-01 BridgeCoach 教材匯入首批（BC-IMPORT-0001）

[研究資料集](../../services/bridge_coach/corpus/README.md) 實際手工結構化匯入 12 條公開教育牌例（3 完整、4 雙手、5 殘局），9 個 Wikipedia 固定 revision、CC BY-SA 4.0 歸屬與條款記錄（含 1 個拒絕來源）。JS 結構檢查 12/12 PASS；Grand Coup 原文重複 H4 被拒絕，未補牌。Core replay／DDS／single dummy／難度／訓練及 CI 均 NOT RUN，訓練與發布可用數 0；BBO Bridge Master 僅基準，Pavlicek 19 類主打索引僅參考，未大量下載受限制內容。資料為公開教材例子，不涉及活動私牌；不可打包到正式客戶端。QA HOLD/Release NO-GO 保留。


## 2026-12-01 BridgeCoach BC-IMPORT-0002 — 自動匯入 613 筆研究資料

實作 corpus/importer.py、import_realbridge.py、test_importer.py。Baker Bridge 固定 SHA 37c8c66fda0ac45d0bebe0e7872fc2200b26f6a2 的 50 份 PBN（宣告 1173 副）；排除純叫牌及防守課（修正初次 80 筆防守誤分類）後 339 筆。RealBridge 官方教師資源 16 份 PBN，274 筆。合計 613 筆 rotation-family unique，238 專題主打、214 綜合主打練習、161 附打牌分析的實戰研究；413 有明確合約與莊家，200 尚缺其一，保留 null，不猜測。613 是研究資料數，不等於 613 道已驗證題，分類仍待專家審核。Python 3.15.2 本機 13/13 tests PASS；offline 重跑 SHA256 ca8ee4319c2541fe923e93b7820bf1d0035e4afa25ca51e208b6c9c4b7379b5d 完全相同。原始及結構化資料留本機 Downloads/BridgeCoach-Corpus，不公開提交；repo 僅收錄程式、來源與統計。Baker 上游聲明取得網站作者同意；RealBridge 教材明示可供教學使用；AI 訓練與再散布尚未清權，全部 false。NSW HTTP 403 未繞過；Bridge Training 自動批量擷取受條款限制；BBO/Pavlicek 維持索引。Core/DDS/single dummy/CI/發布/訓練未執行，QA HOLD/Release NO-GO 保留。


## 2026-12-01 BridgeCoach BC-IMPORT-0004 — 高水平競技研究資料累計 1008 筆

以 BC-IMPORT-0002 的 613 筆作為固定 baseline（不含另存的 Wiki 12 筆），從 ContractBridge/pbn-files 固定 SHA baa1b3df9b54d071c155670a85cbb45727c5916c 選擇成局/滿貫、有明確合約與莊家、合法首攻和至少四完整墩的競賽牌例（有專家註解的案例至少一墩）。新增 395 筆：歐洲青年團體錦標賽 162、百慕達盃 76、威尼斯盃 88、世界團體奧林匹克 66、Cap Gemini 世界頂級賽註解 3。31 滿貫，12 有完整 13 墩紀錄；395 已通過 Python PBN seat-column 重播、跟牌、勝墩與已記錄結果範圍檢查；不是 Core replay。48 份來源中 44 解析完成、4 因不支援行內註解後內容而隔離；821 筆紀錄拒絕、338 筆牌型重複。累計 1008 唯一 rotation families；21/21 本機單元測試 PASS、離線重建 SHA256 2e3617c417e03f131c9ea99e4e1faa4b92274ecf7de39b4562af1f87e1616f6c 一致。新增競技實戰非已認證高難度題，392 無專家解說，未校準難度；DDS、Single Dummy、CI、訓練及正式發布 NOT RUN。公開 archive 無已確認資料授權，僅本機研究，training/publish=false。原始 PBN/JSONL 不提交；repo 僅保存程式、索引與無原文報告。QA HOLD/Release NO-GO 保留。


## 2026-12-01 BC-IMPORT-0005 — 5,000 unique local research records

基底 1,008，新增 3,992；總數 5,000。固定來源 ContractBridge/pbn-files revision baa1b3df9b54d071c155670a85cbb45727c5916c，官方 repository ZIP SHA256 7011b26be4c3c8f1744d4a5b9431471a37fbdf29e410578c70bcba1806e12e95。1,394 PBN，排除不明比較/單張/未選年代 63 檔，4 檔解析問題，1,327 檔成功解析、44,470 記錄，25,062 拒絕、884 基底重複、10,021 候選重複；8,503 唯一候選選 3,992。新增 73 具主打相關註解候選（heuristic）、474 完整 13 磴、3,518 部分合法重播、346 滿貫，57 賽事資料夾。不能稱 5,000 道已證明國手級主打題。23/23 Python 3.15.2 unit tests PASS；離線重跑兩次同 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f。本機 ~/Downloads/BridgeCoach-Corpus/corpus_5000.jsonl（12,605,415 bytes）、batch5_report.json。原始及整理資料留本機，公開 repo 只保存程式/測試/統計。研究用途；訓練、發布權利尚未清權；Core、DDS、single dummy、難度校準、CI NOT RUN。Bridge Training CC0 但禁止未授權批量擷取，未爬取。原 QA HOLD/NO-GO 不變。下一步優先驗證有教學解說的材料、取得授權資料及訓練權利，不再以競技牌譜數量冒充教練品質。


## 2026-12-01 BridgeCoach BC-CURATE-0001 — 全 5,000 筆整理

使用者要求先整理既有 5000 筆，不擴量。實作 corpus/curate_corpus.py、test_curation.py；基底資料 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f 未變。逐筆重新 canonical deal/rotation family、首攻持牌、原始來源 SHA256（1024 個 URL，5000/5000 相符）、Python 合法重播及結果範圍；486 完整、3901 部分、613 無出牌紀錄，12 個舊標籤以新 curation 欄位修正，原始欄位保留。Q1 457、Q2 232、Q3 483、Q4 3828、Q0 0。缺 contract/declarer 各 200、lead 232；來源難度 339 筆（45 advanced、75 intermediate、20 beginner、199 mixed），4661 未標，全部教練難度未校準。527 筆有候選標籤，1022 關聯；140 原始主打課題與解說關鍵字區分，不等於已確認解法。產出本機 organized_v1/ JSONL/SQLite/CSV/report，原資料不覆寫。30/30 本機測試 PASS；兩次重跑 JSONL/CSV/report hash 一致；5000 SQLite offset 逐筆讀回 PASS，integrity_check ok。公開 Git 只提交程式、測試及統計。Core/DDS/single dummy/難度/CI/訓練 NOT RUN；全 5000 仍研究用途、training/publish false；QA HOLD/Release NO-GO 不變。下一步 Q1 深度語意整理與實際引擎驗證、Q2 補缺及逐項清權，不以詞頻冒充技術正解。


## 2026-12-01 BridgeCoach C04-A — 全部 689 筆解說證據分段

基底 organized_v1 SHA256 1d70b0256ce1614333fa7f1e92468686f660cb0f0c24a33ca356dda95ea196d9；實作 extract_lesson_evidence.py、test_lesson_evidence.py。689/689 原文非空白字符完整覆蓋、每段 offset/hash，11,299 段（6,747 敘述、4,549 控制指令、3 圖示）；339 Baker、274 RealBridge、76 競技 archive。224 筆有腳本牌張候選；所有 script 僅來源控制資料，非合法實戰出牌序列。策略候選 676 筆、條件 652、防守 575、錯誤警示 331、替代 514、目標 346；分類可重複、否定/歷史/防守文字也會命中。237 歷史或混合報告不視為最佳打法；13 無策略文字命中；2 合約提及不一致、1 首攻提及不一致（僅待查警示，不宣稱來源錯誤）。合約與首攻提及分別 353/359 筆，未自動補缺。第一輪 escaped newline 覆蓋測試失敗後修復，腳本牌張 regex 經測試修正。37/37 unit tests PASS，兩次離線重跑 JSONL/CSV/report SHA256 一致。輸出本機 knowledge_c04_v1/；原始、curated hash 不變。此僅 C04-A 機械證據萃取與候選語意路由，沒有逐題專家精煉或 LLM 分析；C04-B 仍須人工/經授權本機模型審查、明確策略/條件/錯誤關聯及引擎驗證。權利未清，training/publish=false；Core/DDS/single dummy/CI/難度 NOT RUN。QA HOLD/NO-GO 不變。


## 2026-12-01 C04-B B01 — ChatGPT 逐題研究基準

Owner 選擇 ChatGPT-driven semantic review，不使用本機小模型作知識權威。實際讀取 20 筆 Q1 Baker 專題原文及牌型（消去投入、交通、飛牌、忍讓、擠牌、建立花色、將牌管理；來源 advanced 6/intermediate 12/beginner 2）；每題撰寫目標、策略、條件、錯誤與後果四欄，80 項解讀、243 證據連結，20 個獨立原創出題假說。三個概率型、16 個條件式、1 個來源疑義；未把來源斷言升格證明。例：一張缺失大牌與兩張缺失大牌的投入適用性不同，自動/位置擠牌、調整失磴、交通優先的拔將/超吃。Baker Entries-001 原文 CQ 座位疑義待獨立重播。未執行 DDS/SD/專家認證，所有分類/錯誤/反例屬待驗證分析。此前 3 筆本機模型試驗輸出未納入 B01；本次未使用本機模型。新增 bind_semantic_reviews.py、test_semantic_reviews.py、c04b_b01_summary.json；44/44 Python tests PASS，重綁定 JSONL/CSV/report SHA256 一致。資料/解讀僅本機 knowledge_c04b_chatgpt/，權利狀態不變，未提交教材文字或逐題解答。剩餘 669，Q1 437/Q2 232；下一批 B02 擴充至累計 100（須實際逐題研究）。QA HOLD/NO-GO 保留。


## 2026-12-01 C04-B B02 — 累計 100 筆逐題語意研究

依使用者選定 ChatGPT-driven 方案，實際閱讀新增80筆 Q1 Baker 專題手牌及解說，四個20題批次，寫入目標/策略/條件/錯誤因果與出題假說，綁定原文段落 ID、offset、SHA256。累計100筆唯一ID及family、400項解讀、1305證據連結、100出題假說。來源專題：投入25/25、交通20/20、擠牌20/20、忍讓15/15、將牌15/20、飛牌2/20、建立花色3/20。來源難度 advanced45/intermediate53/beginner2，非教練難度校準。研究重點：部分消去及目標防家無安全退出、保留敵大將投入、無將投入、Vienna Coup、雙擠、Suicide Squeeze 的兩分支、Bath Coup 依防守行為、首墩取牌與己方交通、以小將點數改變安全打法。來源策略與分析推論仍未獨立求解；累計84條件式、15機率式、1來源疑義（B01）。新增 merge_semantic_reviews.py、test_incremental_reviews.py、c04b_b02_summary.json，49/49 tests PASS，100唯一review及family、兩次重跑hash一致、B01與原始資料不變。原文及逐題分析不提交GitHub；私有研究輸出維持 training/publish=false。DDS/SD、expert certification、反例、難度、CI NOT RUN。B03目標累計200，剩589（357 Q1、232 Q2）；先完成140專題的剩40再研究具完整情境的其他教材，依實際證據，不假設已完成。QA HOLD/NO-GO 不變。


## 2026-12-01 C04-B B03 — 累計200筆逐題語意研究

新增100筆 Q1 Baker 教材（40剩餘專題、60綜合主打），逐題讀手牌與來源解說後寫入目標/策略/條件/錯誤因果及出題假說。累計200唯一ID與family、800項解讀、2253證據連結、200出題假說，140專題全覆蓋（投入25、擠牌20、交通20、忍讓15、將牌20、飛牌20、建立花色20），綜合60。來源難度45 advanced/75 intermediate/20 beginner/60 mixed，非教練校準。研究要點：必要失磴與進手成本、缺J與JT之4–0將牌安全處理、限制選擇須考慮防家選牌政策、反向飛牌、免費與非免費多重機會、快慢失磴與防家既有贏磴、長門交通及安全失磴方向、無法成約時的損失控制。新標記兩個來源疑義（牌張文字、座位旋轉文字），累計162條件式、35機率式、3來源疑義，皆待獨立確認。新增 merge_b03_reviews.py、test_b03_reviews.py、c04b_b03_summary.json；54/54 tests PASS，重跑JSONL/CSV/report hash一致，B01/B02與原始5000不變。全部私人研究內容留本機，僅公開程式及非敏感統計。DDS/SD、專家認證、反例、難度、CI NOT RUN；training/publish=false。B04累計457，剩257 Q1（13其他教學、149綜合、95附解說競技牌例），需區分來源作者教學與歷史實戰，不能視為最佳策略。QA HOLD/NO-GO維持。


## 2026-12-01 C04-B B04 — 261筆研究中途檢查點

新增61筆 Q1（Baker綜合40、RealBridge教學13、精英競技解說8），累計261唯一ID與family、1044項解讀、2771證據連結、261出題假說。140道Baker專題與100 Deals系列全部研讀完成。研究重點：九張缺Q時安全失磴方向優先於跌落口訣、長門與將牌交通、不同首攻改變進手順序、深飛與所需贏磴、擠牌末局點數與解除阻塞、實戰安全線與超磴取捨。競技牌例明確標示歷史評論非最佳策略；四筆只有叫牌/結果或贏磴組成而無足夠主打過程，列NEEDS_PLAY_EVIDENCE_NOT_REVIEWED，不計完成。累計207條件式、46機率式、8來源疑義，尚未獨立驗證。merge_b04_reviews.py、test_b04_reviews.py、c04b_b04_summary.json；61/61 tests PASS、重跑hash一致、B01–B03與原始5000不變。證據完整性非語意或策略證明。B04未完成，剩196 Q1（109綜合、68精英、19競技參考，含4待補證據）、232 Q2。DDS/SD/專家認證/反例/難度/CI未執行，training/publish=false。私人資料本機保留；QA HOLD/NO-GO不變。


## 2026-12-01 C04-B B04 — 300筆累計研究檢查點

承接261筆，新增39筆Baker 100NT（001–040，固定去重語料無014）。累計300唯一ID/family、1200解讀、3186證據連結、300出題假說；233條件式、56機率式、11來源疑義（本批新增3）。研究重點：空位理論與叫牌點力條件、只求指定磴數的安全花色處理、深飛與防家拆大牌、進手點數及解除阻塞、忍讓與危險改攻、先讓旁門保留多重機會、部分消去及投入。來源文字疑義保留待查，未將其視為已證明錯誤或修正。61/61測試通過、deterministic rebuild PASS、前261筆序列雜湊與上一checkpoint一致；固定5000及689證據庫不變。剩157 Q1（70綜合、68精英、19競技參考，含4先前待補證據），232 Q2。DDS/SD/專家認證/難度/CI未執行，training/publish=false。B04仍未完成，QA HOLD/NO-GO不變。


## 2026-12-01 C04-B B04 — 360筆累計研究檢查點

承接300筆，新增60筆Baker 100NT 041–100，完成固定語料99/99（缺014）。累計360唯一ID/family、1440解讀、3907證據連結、360出題假說；278條件式、66機率式、16來源疑義（新增5）。新增研究：Trump Coup/Trump Elopement、Jettison Play、automatic squeeze、雙進手忍讓順序、精確失磴預算、交叉將吃先送將的時序、依已見牌點與開叫制度讀牌、大小滿貫長門建立差異。來源牌張、座位、贏磴數等疑義保留待查，非確證錯誤。61/61測試與重跑一致通過；前300筆及原始5000保持原雜湊。剩97 Q1（10綜合、68精英、19競技參考，含先前4待補證據），232 Q2。DDS/SD/專家認證/反例/難度/CI未執行，training/publish=false；B04未完成，QA HOLD/NO-GO維持。


## 2026-12-01 C04-B B04 — Q1 全數處置，421筆逐題研究、36筆待補證據

承接360筆，新增61（最後10綜合、42精英競技、9競技參考），另新增32筆triage。Q1固定457筆逐一處置完成，421逐題語意研究+36證據待補互斥且聯集等於Q1，非457筆主打策略已研究完成。累計1684解讀、4195證據連結、421出題假說、326條件式/73機率式/22來源疑義。362教學與綜合全數研讀；95競技中59有研究、36待補（26精英、10參考）。研究重點：雙明手可成線與單明手合理決策差異、欺敵與防家改攻政策、錯誤後損失控制、超磴與成約目標、競叫先驗與實戰結果、擠牌末局和解阻塞。部分來源只談叫牌、結果、其他合約或防守，不硬寫主打策略。初查36待補者的本機資料欄位：26 archive有非空recorded_tricks（其中1筆full_replay=true），10 RealBridge有非空play_evidence；未驗合法性/完整性/座位與主打因果，下一批應先核對這些候選證據，再處理未能補足者，Q2 232尚未開始。61/61 tests、deterministic rebuild、前360與固定原始5000雜湊不變。DDS/SD/專家認證/反例/難度/CI未執行，training/publish=false。QA HOLD/NO-GO不變。

## 2026-12-01 BC-WP03 — true DDS position integration and strategy-fusion regression

New offline solver at services/bridge_coach/solver. Endplay 0.5.12 installed privately with Python 3.13.5 on arm64 Mac; high-level import timed out, documented native DDS legacy ABI single-thread works (actual DDS 2.9.0, dylib hash 7f9d5e6f82b2d3f9fb442cc0b5bc00d5056414247b734fcc479b0b88deba1ddf). Existing pinned DDS3 postgame adapter not changed; no native binary committed. References https://pypi.org/project/endplay/0.5.12/ and https://github.com/dds-bridge/dds/blob/develop/doc/dll-description.md ; endplay MIT and upstream DDS Apache-2.0; full redistribution audit pending. Core validates fixture replay/legal moves; worker normalizes total declarer tricks and expands equivalent cards. 28/28 solver tests (15 real, 13 non-engine), analyze/py_compile PASS; Core 58/58, old adapter 6/6 contracts, 1 native DDS3 skipped. Synthetic 1H: 20 legal worlds, two selected worlds CK=100% perfect-info target fraction, common 7-trick policy refuted (376 nodes), common 6-trick policy 47 decision nodes. Bounded <=4 tricks, max64 worlds, explicit UNKNOWN/truncation, no likelihood model or global proof. Full 3NT, pinned DDS3 position backend, independent replay/witness, suit combo, CI/performance/device QA NOT RUN. No corpus used/modified or rights change.


## 2026-12-01 C04-B B04 Evidence Recovery — 原始PBN證據補強

36待補證據案例全部從本機固定來源PBN重新定位，校驗來源SHA256、牌型/family、board、評論、叫牌、合約與莊家。10筆RealBridge原始PBN出牌被原匯入器省略，全部補回私人overlay（尚未改動原匯入器或全量5000）。4完整13墩與結果相符、32合法prefix與結果上下界相容；234完整墩、16未完整墩牌張、478莊方出牌。獨立重播檢查持牌、座位、跟牌、勝者與磴數。ChatGPT逐筆寫36份歷史觀察及研究假說，158實際牌張證據錨點，32具歷史決策研究候選、4決策證據有限；修正先前把明手CA動作視為座位不符的誤判，保留舊triage與hash。421語意研究不升格、不灌充457；36補查為獨立研究層，4僅適用局面/損失控制研究。71/71測試、deterministic rebuild、原始5000與前421雜湊不變。下一階段B05處理Q2 232，優先採來源PBN補查，再做逐題語意/歷史決策區分。本批未執行DDS/SD/專家/難度/CI，training/publish=false；QA HOLD/NO-GO維持。保留並承接其他開發者WP03求解器提交。


## 2026-12-01 C04-B B05 — Q2來源全量稽核、首批16筆研究

Q2 232筆（85專題、5綜合、142競技參考），皆RealBridge 13份本機PBN，逐一核對hash/ordinal/board/牌型family/評論/叫牌。原始PBN皆無Play/Result，32有明確合約莊家，184筆由合法叫牌還原（含32中的有效叫牌），45無叫牌，3含未完成的+占位符不推測。新增獨立context overlay，保留原始空欄、叫牌推導、作者教學情境及建議首攻（查持牌，不當歷史）。首批完成Set1及Set2各8題，16筆、64解讀、108證據連結，2來源疑義；累計437語意+36獨立歷史補查。研究重點：先計所需額外贏磴、雙重進手、短手解阻塞、首攻改變拔將/長門時序、交叉將吃、高將吃、將吃飛牌、無將投入與多重機會。79/79測試、重跑一致、原始5000/B04不變。B05剩216，先接續boot-camp-april系列，其他競技教材按實際來源證據分類，不虛增。DDS/SD/專家/難度/CI未驗，training/publish=false。

## 2026-12-01 BC-WP03-B — bounded exact isolated suit combination research

Added SuitProblem/SuitCombinationSolver under solver/lib/src/suit_combination.dart.
Core Rank/Seat vocabulary; no new full-game rule authority. Abstract suit
rounds, target/loss budget, forbidden defender winner, entries and conditional
vacancies; no ruff/side-suit defense. Weight C(e+w-m,e-k), exchangeable other
cards. Exact Pareto success-world sets, common public policy, adversarial
defender moves, branch intersection; budget exhaustion UNKNOWN, no partial
proof. All tied positive first actions; selected partial success certificate.
10 new tests, independent exhaustive subset AND/OR and fixed-world policy
replay on 18 seeded cases. AQ/32 missing KJ zero losses South lead no entries:
13/13 slots 52%; 2/2 slots perfect-info 5/6 vs common 4/6; 1/1 guaranteed.
J82/AT6 missing K75 target 2 zero losses 1 entry each 13/13 slots A 26%,
T/6 zero; target 1 guaranteed. Executed dart format/analyze and full suite
COACH_DDS_REAL=1: 38/38 PASS (15 genuine DDS 2.9.0, 23 non-DDS).
Default 64-world cap and node/frontier/memo/time limits; no calibrated
likelihood, full-board proof or full suit catalogue. No corpus modification,
model training, CI/device QA or release approval.


## 2026-12-01 C04-B B05 — 37/232 checkpoint

完成Q2範圍Boot Camp April 2023全部21筆（新增84解讀、235原文claim links），B05累計37唯一ID/family、148解讀、343證據連結、37出題假說；30條件式、3機率式、4來源疑義（新增2）。累計458來源語意+36 B04歷史補查=494/689已處置。研究重點：Bath Coup及假牌誘導回攻（非最佳防守保證）、主動選擇危險家、不同失磴方向的對照題、墊失張解除花色阻塞、兩次明手進手及點數保留、5–0安全打法、先收集完整旁門分布再選飛牌方向。新增來源疑義均待核對；原始PBN無歷史牌序/結果，作者首攻僅教學情境。79/79 tests、deterministic rebuild、前16及固定context/B04/5000不變。剩195 Q2，下一批September 24、May 2024 24、Slam Zone 5。保留並行WP03 bounded exact suit-combination solver提交，未對本批執行求解；DDS/SD/專家/難度/CI未驗，training/publish=false。

## 2026-12-01 BC-WP03-C — conditional belief counting and weighted sampling

Implemented independent ConditionalBeliefProvider, BeliefRange/Hint,
ConditionalBelief, WeightedWorld, WeightedPimcEstimate in
solver/lib/src/conditional_belief.dart. Suit-grouped integer DP counts
original defender allocations after public ownership/void constraints,
then uniformly unranks exact small supports or iid samples with replacement.
Explicit hard initial HCP/length bounds and positive uncalibrated soft
factors; dedup multiplicity, normalized weights, per-draw importance ESS,
distinct allocation coverage, private reproducibility hashes, fail-closed
UNKNOWN. Core validates replay; source hidden defender cards unused.
Opening 3NT: 5,200,300 support, constrained example 524,290, 64 distinct draws
each; independent shape-only count 1,701,700; exact 20-world set equals prior
Core enumeration, four seat rotations, forced public void, source hidden
invariance, 4096-draw weighted estimate compared to exact. Weighted genuine
DDS aggregation tested on exact late worlds and 8-draw full 3NT (D2/D4
0.8333333333333333 under synthetic prior, not contract probability).
12 new tests, dart format/analyze PASS, full suite COACH_DDS_REAL=1
50/50 PASS (17 real DDS, 33 non-DDS) on Mac arm64 Dart 3.14.0/Python
3.13.5/endplay 0.5.12/DDS 2.9.0. No calibrated auction/lead/carding
likelihood, full-game common-policy proof, statistical confidence bounds,
performance benchmark, CI/device QA or release approval. Sample fractions
are not population bounds; existing WorldSet and weighted PIMC max64
distinct worlds; aggregate DDS budget is cooperative between calls.
No corpus or generator changes or model training.

## 2026-12-01 BC-WP03-D — weighted achievable-set single-dummy search

Original implementation inspired by alpha-mu/achievable sets:
https://arxiv.org/abs/1911.07960 and https://arxiv.org/abs/2101.12639.
AdvancedSingleDummySolver uses Bridge Core transitions, Pareto success
masks under shared observations and omniscient defense, BigInt weights,
local transposition cache, exact target cutoff, horizon lower/upper
fronts. No fixed four-trick cap; max 52 plies and 64 worlds, bounded
resources fail closed. Root-only DDS upper tightening, no DDS leaf policy
or claim of published alpha-mu reproduction. WP03-C integer likelihoods
retained exactly, sample digest representation changes (private research).
Tests: 61/61 PASS (19 genuine DDS 2.9.0, 42 non-DDS), 11 new, analyze PASS.
Four-world exhaustive subset oracle 15 subsets x 3 targets; fixed-world
adversarial replay for 20-world certificates; CK in fusion pair weight
1:3 robust 3/4 (DDS 1), 386 nodes/55 hits; 20 worlds C5/C9/CK 14/20,
1710 nodes/239 hits. Synthetic 3C five remaining tricks, already won eight,
target 9 exact in four plies, five legal leads. Full 3NT after lead with
eight sampled worlds synthetic hint: D2/D4 0..5/6, horizon one, no policy.
Scope only; no full 3NT proof, performance/holdout benchmark, complete
alpha-mu leaf/pruning implementation, production replay/witness, calibrated
likelihood, pinned DDS3, CI/device QA or release. No corpus or generator
modification, model training or publication approval.

## 2026-12-01 BridgeCoach v2 收斂稽核（docs-only）
基準 14fcade4de058aa3e6d1b915536f79a8e547fe70（14fcade WP03-D、f6d9357 WP03-C、b8e901c suit、e57c158 native DDS、8a99299 B05 37）。查核 tree、solver README/public classes、Flutter/Core/Gateway位置及CI。歷史本機 solver61/61（19 native、42 non-native；Dart3.14/Python3.13.5/endplay0.5.12/DDS2.9.0），corpus79/79；458語意+36歷史，均非本次重跑。基準 [Feature Learning Gate](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/46584251236) FAIL：兩份implemented docs未更新；gate unit 7 PASS。本次補列已存在研究功能及限制，不追溯改變舊CI，不宣稱新CI通過。完整13墩非平凡3NT共同策略證明、校準、generator/session/coach app E2E/發行均未驗收。
保留歷史研究，停止以逐題語意數量作KPI；先3策略可執行化、獨立證書重播、9原創完整題，再全13墩縱切，100原創與100 heldout benchmark、A/B/C/D消融及五級估計/校準。未新跑本機測試，未寫產品code，未改私料。下一步I00，詳見[06](../../services/bridge_coach/specs/06_IMPLEMENTATION_AND_ACCEPTANCE.md)。

## 2026-12-01 BridgeCoach v2.1 — OSS and home-training design audit
Checked public README/abstracts/official documentation: DDS https://github.com/dds-bridge/dds, endplay https://github.com/dominicprice/endplay, BEN https://github.com/lorserker/ben, OpenSpiel https://github.com/google-deepmind/open_spiel, bridge_learning https://github.com/hanyuu11/bridge_learning (playcc PIMC/alpha_mu, pysrc, rlcc, rela; no root license confirmed in viewed page), ACE https://github.com/Ark223/ACE (GPL-3.0), PyTorch https://docs.pytorch.org/docs/stable/, Aleexm/bridge https://github.com/Aleexm/bridge (reference-only pending rights). OpenSpiel bridge examples not established declarer strength. Papers: GIB https://arxiv.org/abs/1106.0669, alpha-mu https://arxiv.org/abs/1911.07960, optimization https://arxiv.org/abs/2101.12639, planning https://drum.lib.umd.edu/items/09cf43f9-4a7e-4301-b761-22b935e002e0, incomplete-information search https://www.sciencedirect.com/science/article/pii/S0004370297000829, bidding https://doi.org/10.1109/JAS.2024.124488 and opening-lead https://doi.org/10.1016/j.ins.2025.122794 (adjacent, not declarer validation). No full replication, source/license audit or dependency upgrades executed. Detailed actionable research/search plan in 04 §5.
Owner reports possible 24hr home host; design only, no host access/hardware confirmation/training. Added T00–T05, original/authorized positions, separate DDS and shared-policy teacher labels, legal observation masks, family splits, sealed holdout, champion/candidate, bounded checkpoints/runner and resource/stop/restart gates. No rights changed, no cloud/deployment/autostart, no runtime promotion. Prior convergence SHA 9a80deb09e2b99a0b0a54eb940b4b7bb8674e91e Feature Learning Gate [success](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/46587201676), not new engine or product evidence.
