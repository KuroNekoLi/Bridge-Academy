# Bridge Academy 目前交接：叫牌 UI 已實作，交付收尾

## 2026-10-29 使用者優先 UX 延續：明手合法花色提示

- **使用者指示：** 跳過 X01–X04 參考圖幾何比對，繼續剩餘互動驗收並以玩家操作體驗為優先改善 UI/UX。
- **配額起始檢查：** `get_usage_limits` primary used 5%／remaining **95%**、secondary used 11%／remaining **89%**。配額帳號共用。
- **Git：** `master`；M2-F70 功能與學習文件已提交並推送，SHA `7e48e2ea5d57b6017df4540afde522a3469e34a0`。本 handoff 狀態更新待提交。
- **完成切片 M2-F70：** 明手合法花色現在以青綠邊框、淡底與勾記提示；不合法的非空花色在玩家控制明手的可操作回合淡化。語意啟用旗標及 zh-TW/en 標籤都與 `PlayerView.legalCards` 同源。大字體隱藏小勾記並限制標頭寬度，保留語意名稱，修正驗收中發現的橫向溢位。未改規則、資料或狀態。
- **本輪驗證：** `flutter test --no-pub test/m2_focus_table_test.dart --reporter expanded` **21/21 PASS**，包含非法花色點擊不展開且不改牌局版本；`flutter test --no-pub test/bridge_app_test.dart --plain-name "make bid -> demo lead -> exposed dummy card is playable" --reporter expanded` **1/1 PASS**；在 app 目錄執行 `flutter analyze --no-pub` **No issues found**；lesson gate 與 `git diff --check` PASS。失敗後修復：最初大字體標頭溢出 41px，收斂後大字體案例及全檔通過；semantics 初次編譯／句柄錯誤與 deprecated API 已修正。曾在 repo 根目錄誤執行 analyzer，因其他子專案依賴未安裝回報 1001 issues；該命令不作為 Flutter app 驗收依據，app 範圍分析通過。`flutter test integration_test/browser_table_test.dart -d chrome --plain-name "REAL BROWSER: card renderer completes a full Demo board" --reporter expanded` **BLOCKED／NOT RUN**：Flutter 回覆 Web devices are not supported for integration tests yet。全量 suite、Web production build、真人 usability／Android/iOS QA 未執行。
- **視覺／互動範圍：** 本輪未操作瀏覽器；依使用者要求跳過 X01–X04 幾何比對。widget 測試驗證 Core 合法集合對應的可用語意和視覺勾記，不宣稱真人可用性已驗收。
- **最新程式 SHA CI：** [Real ChromeDriver end-to-end (demo, not BEN)](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40815703808/job/123256124212)、[analyze-test-build](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40815703808/job/123256124041)、[Real BEN + Flutter Chrome UI](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40815703795/job/123256124114) 查詢時 **in_progress**；[feature-learning](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40815703729/job/123256123823) **success**。查詢時間 **2026-10-29 12:06 Asia/Taipei**；pending 不代表通過。
- **下一步：** 等最新 SHA CI 完成後更新實際結果；Web ChromeDriver Demo workflow 正在驗證完整公開牌局。若需本地互動，從有 ChromeDriver 支援的既有流程執行，不再嘗試 Flutter `integration_test -d chrome`。保留 X01–X04 為跳過；Core 仍拒絕錯誤行動。裝置 QA HOLD。
- **狀態：** 本地互動案例涵蓋叫牌→Demo 首攻→揭露明手→可打明手牌，以及 13 墩 Core fixture 互動；完整真 BEN／ChromeDriver CI 仍進行中。最新讀取配額 primary remaining **86%**、secondary **87%**（帳號共用）。

## 2026-10-29 延續 V3 驗收（11:14 Asia/Taipei）

- **目標／狀態：** 依 `AGENT_PROMPT.md` 繼續完成可在本機驗收的 V3 UI。已存在的 F66/F67 叫牌流程及 F68/F69 明手、教學功能未重做；本輪補齊明手上置／本人手牌下置的手機尺寸驗收。P4 仍未完成，不能稱為整份 V3 驗收完成。
- **配額：** 最新 `get_usage_limits`：primary used 33%／remaining **67%**；secondary used 9%／remaining **91%**。帳號共用配額；未到本次任一視窗 remaining ≤10% 門檻。
- **Git：** `master`，本輪已提交並直接推送 `4be368be08c7ccf0e697ae95606bbe8954b1da5c`；前一基底 `90c52c89773afc46f5c0b0bc36f02a2767fda55e`。推送後工作樹乾淨。
- **本輪修改：** M2-F62 明手／本人相對牌桌位置測試由 `[320,1280]` 擴為 `[320,360,390,430,1280]`，涵蓋 V3 指定三種手機寬度；不改遊戲規則或 UI 程式碼。
- **實際執行：** `flutter test --no-pub test/m2_focus_table_test.dart --plain-name "M2-F62 dummy is above table and own hand below" --reporter expanded` — **5/5 PASS**；`flutter test --no-pub test/a3_bidding_box_test.dart --reporter expanded` — **3/3 PASS**；`flutter test --no-pub test/m2_focus_table_test.dart --reporter expanded` — **21/21 PASS**。失敗測試：無。未執行：全量 Flutter suite、Web production build、完整 T01–T10 的端到端固定牌局、Android/iOS 或真人 QA（owner hold）。
- **Web 視覺驗收：BLOCKED。** Flutter Chrome debug server 回 HTTP 200 且啟動 debug service，但瀏覽器擷取只得到空白頁；Windows Computer Use 隨後拒絕該視窗，原因是無法安全判定目前瀏覽器 URL。已停止 UI 操作，沒有繞過限制。故本輪沒有可用的 Flutter 牌桌截圖，也沒有 X01–X04 幾何差異量測；不能宣稱視覺比對通過。Android/iOS QA 仍 HOLD。
- **最新 SHA CI：** 新 SHA `4be368be08c7ccf0e697ae95606bbe8954b1da5c` 的 GitHub run [40811085964](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40811085964)：`analyze-test-build` **in_progress**；`Real ChromeDriver end-to-end (demo, not BEN)` **in_progress**。`feature-learning` [40811086230](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40811086230) **success**。查詢時間 2026-10-29 11:17 Asia/Taipei；pending 不代表通過。
- **下一步：** 在受支援且可驗證 URL 的瀏覽器預覽中截取公開測試局，完成 X01–X04幾何比對及其餘 T01–T10 的固定局互動證據；不能以 widget 測試取代截圖／真 BEN 驗收。再查此 SHA 的相關 CI；若續作成本或 quota 接近 10%，先更新本 handoff。
- **風險／回退：** 本輪僅改一個測試寬度清單，無 runtime、Core、資料格式或依賴變更；回退此輪可還原該清單至 `[320.0, 1280.0]`。若已提交則用 `git revert <本輪commit>`，不可 reset／force push。未保存 private deal、憑證或截圖。

## 2026-10-29 V3 UI 實作續接（最新狀態）

- **目標：** 依使用者提供的 BBO／新睿手機參考與 `AGENT_PROMPT.md` 完成明手四花色選牌及可操作叫牌／出牌 spotlight 教學；沿用既有 Flutter 牌桌、Bridge Core 與 `PlayerView`，維持暗牌隔離與 owner-held 裝置 QA HOLD。依 repo AGENTS 只改七份 canonical docs，不採附件新增 `docs/ui/*` 的建議。
- **配額：** 提交前最近讀取 `get_usage_limits`：primary used 27%（remaining **73%**），secondary used 8%（remaining **92%**）；未觸發本任務 10% handoff 門檻。帳號共用配額，不表示此專案獨佔消耗。
- **Git：** branch `master`；source commit `f603742`（功能 `0164474`，字串 diff 收斂 `f603742`），handoff／推送 checkpoint `845fac9d85c7a33c65dfaf002aa60eb9819da6e3` 已直接 push 至 `origin/master`。localized strings 最終淨差異只新增本功能所需字串，避免整檔格式化 churn。此次handoff更新待提交；除此之外工作樹乾淨。
- **完成：** 明手桌上方四花色牌堆、選花色後展開牌列；合法性仍取自 `PlayerView.legalCards`；Overmark 0.2.0 spotlight 依牌桌實際操作提示叫牌、本人出牌或明手先選花色再選牌；叫品／牌步驟必須等新 PlayerView 明確包含該動作才前進；skip／關閉不改牌局。更新 F68/F69 feature／learning 記錄及 Overmark 授權來源。
- **已執行：** `flutter test --no-pub test/m2_focus_table_test.dart --reporter expanded` **18/18 PASS**；`flutter test --no-pub test/m2_focus_table_test.dart --reporter expanded --plain-name "tutorial"` **2/2 PASS**；`flutter analyze --no-pub` **No issues found**；`python scripts/check_feature_lessons.py --paths docs/implemented/FEATURES.md docs/implemented/ENGINEERING_NOTES.md` **PASS**；`git diff --check` **PASS**。
- **失敗／修復：** 第一次完整牌桌測試因 dummy 堆疊過高把 320px 墩牌縮至 41.43px，調低牌堆高度後同檔通過；舊拖曳案例未先選花色而找不到未掛載牌，已調整。教學測試曾在 action gate 尚未 armed 前點擊，增加測試等待後通過；錯用 `Play` 類型的編譯錯已改為 Core `PlayedCard`。Skip 測試一度沿用錯誤起始 version 期望值，改正後完整測試通過。Lesson gate 無參數執行曾回 usage error，補 `--paths` 後 PASS。沒有未解決的測試失敗。
- **未執行：** 完整 Flutter suite、Web build、Chrome E2E／新畫面截圖、Android/iOS 與真人 QA 未執行。未改 CI workflow。推送後讀取 SHA `845fac9d85c7a33c65dfaf002aa60eb9819da6e3` 的 GitHub Checks：`analyze-test-build` 與 `Real ChromeDriver end-to-end (demo, not BEN)` **in_progress**（[run 40807812878](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40807812878)）；`Real BEN + Flutter Chrome UI` **in_progress**（[run 40807812820](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40807812820)）；`feature-learning` **success**（[run 40807812911](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40807812911)）。這些是 GitHub 自動觸發工作，不代表本次本地執行；不要把 in_progress 說成 PASS。
- **接續：** handoff 更新提交後直接 push `master`（禁止 force push）；若要核對新 handoff-only SHA，查該 SHA 的 GitHub Checks。CI 若有失敗，只修本輪可重現的相關項目，不擴成全量測試維護。失敗／影像證據仍未查，Android/iOS 與真人 QA 保持 HOLD。
- **風險／回退：** Overmark 0.2.0 是較新、採用度有限的 MIT Flutter overlay 套件；來源與退回 Flutter `OverlayEntry` 方案記於 `RESEARCH_REPORTS.md`。本輪未改 Core／Gateway schema／存檔，無資料遷移；以本功能 commit 的 `git revert <sha>` 回退，勿 reset 或 force push。裝置 QA／release 仍 HOLD。

## V3 新睿風格 UI 任務狀態（2026-10-29；更新 10:21 Asia/Taipei）

- 使用者要求依附件`AGENT_PROMPT.md`與`BRIDGE_UI_REFERENCE_AND_VALIDATION_V3.md`開始實作；並附四張 IMG_7347～IMG_7350 參考圖。更正用量解讀：初次工具輸出的轉換值是剩餘 primary89%、secondary95%，我誤把它說成11%／5%而錯誤暫停。使用者截圖顯示87%／95%；隨後原始讀值used13%／5%，換算remaining即87%／95%，與截圖一致；**本任務沒有觸發≤10%門檻，已恢復實作**。這是帳號共用配額。
- 任務起點 branch `master`、HEAD `884a1ca0e8769cec459c9ac0db0d83683258584c`；起始工作樹僅handoff有未提交checkpoint。附件提到的agent_run／reference_alignment檔、docs/ui研究包均不在repo。repo現存七份canonical docs；依repo AGENTS.md將狀態記在CURRENT_HANDOFF，不新增第八份文件。
- P0 source reconciliation：`BridgeCardStrip`/`playing_cards.FlatCardFan`、`BridgeFocusTable`、`BridgeBiddingBox`/`BridgeAuctionGrid`、`BridgeCurrentTrick`/`BridgePublicCardEntrance`分別承擔扇形手牌、單屏整合、叫牌與history、四方位墩牌及收墩；FEATURES/ENGINEERING_NOTES已有F60–F67執行記錄，對應source與test files存在。叫牌、扇形與收墩已有功能；V3缺口是明手仍呈單一扇形、沒有四花色欄／先選花色再選牌流程，以及沒有tutorial/spotlight。既有F60–F67測試是歷史證據，V3專屬幾何仍未驗收。
- Overmark官方pub.dev目前為`0.2.0`、MIT、純Flutter無依賴且支援action gate；專案Dart SDK `>=3.8`、本機Flutter `3.47.8`符合其Dart `>=3.4`／Flutter `>=3.22`需求。實際採用及lock hash待POC及pub get確認。來源：[pub.dev package](https://pub.dev/packages/overmark)、[license](https://pub.dev/packages/overmark/license)。
- 規範衝突：repo AGENTS.md限定七份canonical docs且要求direct push `master`；附件提示要求新增多個`docs/ui/*`交付物及不push master。依repo AGENTS.md，不新增文件並保留既定Git政策，將進度／驗收併入七份文件。附件另要求不改CI；先前測試與CI簡化請求仍是獨立待辦。Android/iOS owner QA hold有效。
- **本輪精確執行：** quota讀取；讀取兩附件、bridge-orchestrator skill、docs README、canonical feature紀錄、狀態檔存在性及相關source/test搜尋；Flutter 3.47.8版本查詢；Overmark官方package／license研究。**未執行：** 程式修改、測試、CI、新Flutter screenshot、commit。**V3 CI：** 尚未查。**回退：** 僅本handoff為原有未提交checkpoint，功能切片採`git revert`，不得reset/force。

## 最新配額與 owner 指示（2026-10-28；本次檢查時間 UNKNOWN）

- 最新指示：本次任一可用視窗剩餘≤10%先寫交接，取代前一7%及原30%；已在AGENTS記本次任務覆寫。優先高風險Core／狀態／整合，低風險列出給owner之後派其他agent，不自行spawn／切模型。排程維持owner暫停，沒有重啟。
- **上次紀錄：** 2026-10-27 23:26 primary remaining 0%、secondary 7%。
- **本次觸發：** 本機用量工具於2026-10-28本輪讀值：primary used 4%／remaining **96%**，secondary used 94%／remaining **6%**（觸發10%門檻）。帳號共用用量，不代表專案獨佔消耗。最新狀態`TRIGGERED_SECONDARY_LE_10`。檢查具體時刻：UNKNOWN。立即更新本文件後，只做必要gate、commit/push與CI狀態保存，不開始另一功能。
- **新待辦請求：** owner要求盤點並刪除無意義測試與CI。尚未盤點／修改／刪除任何測試或workflow。需後續獨立執行：以產品風險和實際pipeline觸發找出重複、無行為斷言、裝置hold等候選，先區分核心規則/安全不變量必要保護，僅移除有證據可刪者，合併重複CI工作；不可將「通通刪除」解讀為刪光測試與CI。此新工作在本次≤10%門檻下未開始。

## Git／目標

- Repo C:/Users/user05/StudioProjects/Bridge-Academy；branch master；本輪基底 `9b6d1e746807c1e5fed3af9c4b325290beb738a8`；功能commit `531ba3f83e2202b2b89a7d5378a5cd4aa38a9ae1` 已push至origin/master。本handoff checkpoint commit `23376b2ec40ce16d95a1d0380f71a3eb050aec22` 亦已push；最新master checkpoint為`417980f6244778c25afc17aaacc99b02e4bf498a`。工作樹乾淨。GitHub Actions對功能SHA的實際狀態：Feature Learning Gate、Bridge Core CI、Bridge Gateway A4.2 CI **success**；Flutter M2 Single Player、M3.4-M3.5 Experimental Precision Gateway and Evaluation、BEN Flutter Chrome Real E2E (M2-F07/F09)、M4 Custom Convention Drafts、M5 Public Auction Coach **in_progress**。查詢時間UNKNOWN；各run URL見本handoff末尾。不能以success三項代表整體或已完成真BEN驗收。
- Owner要求真正把Nickel Bridge React/TypeScript成熟叫牌互動適配Flutter；已實作F66/F67，並非只讀source。不要把當前結果誇成完整BBO產品UX或已審核制度解釋。

## 已完成的高風險工作

- **M2-F66**：Core BridgeGame.legalCalls只用公開phase/turn/actor/auction，與reducer共用_validateCall，不改PlayerView/Gateway JSON schema、不給UI暗牌。新BridgeBiddingBox共用於Local／Gateway／專注桌；35叫品矩陣+Pass/X/XX，先選後獨立確認、非法停用、最低合法階窗口與高階展開、等待／暫停／送出狀態、version/viewer/turn清過期選取，同version只送一次。Widget自己再核對view.canAct，caller旗標不能開放其他座位。
- **M2-F67**：BridgeAuctionGrid共用於一般桌／專注桌／公開歷史；N/E/S/W固定欄頭、dealer首列補空格、本人★／pending?／活動欄、最後叫品高亮、內捲追最新。每call可inspect公開Seat／Call，沒有驗證含義就明示未知，不套用Nickel的SAYC詞庫至本局任意制度。375px對話框第四欄裁切已修minWidth並補既有代表test的可見邊界斷言。
- 源碼互動來源 pinned Nickel SHA `92a81b5e81cb7aac2eabc147e82f18e0040b512e` 的BidBox.tsx/AuctionGrid.tsx；以Flutter重寫，未複製TSX/CSS/素材，無新第三方依賴。source/provenance已寫研究文件及Widget檔頭，owner授權聲明不推定其他模型／DDS／圖像權利。
- 移除caller舊level/strain狀態。widget與browser整局測試走真實選取／確認，browser BEN/Gateway固定3NT點bid_3NT；共享helper只pump，由原wait處理HTTP，避免pumpAndSettle卡真網路。held Android來源僅同步操作，不執行或dispatchQA。

## 真實測試與限制

- Core `dart test` **58/58 PASS**；`dart analyze --fatal-infos`無問題。
- Flutter scoped4檔 **29/29 PASS**；完整suite第一輪226PASS/1FAIL為舊a3_table_components在auction要求BridgeCurrentTrick，改驗真實grid後 **227/227 PASS**。
- Web目視找到窄history dialog裁到第四欄，修復後 `a3_bidding_box_test.dart`＋`a3_table_toolbar_test.dart` **8/8 PASS**，再補view.canAct防護後同2檔 **8/8 PASS**。最新 `flutter analyze --no-pub` **0 issue**。完整227是在這兩個最後補強前，不假裝又跑過整套；正常CI仍會全跑。
- 最新 `flutter build web --no-pub --release` **PASS**，build/bidding-release-final.log；只有既有CupertinoIcons字型inventory警告。沒有另重跑Core全suite來驗純排版。
- Chrome工程檢查：375×812與桌面，點2♥後合約仍未定／N欄仍?，確認後2H成立；返回工作區保留同局，歷史顯示2H及三個實際PASS。只含授權PlayerView。最終選牌手機證據：`C:/Users/user05/.codex/visualizations/2026/10/26/01a175af-1471-7de1-9db7-6b9fa6279e83/auction-mobile-selected-f66.jpg`。桌面證據auction-desktop-selected-f66.jpg。
- history最終成品截圖曾受瀏覽器cache／分頁控制與viewport中斷影響，不能把縮小失真的auction-history-mobile-f67.jpg當可靠視覺證據；窄dialog的code/test修復已通過，仍可交他人再目視。這不是owner-held A3.5／裝置QA。
- 新SHA Flutter/Chrome／Bridge Core／真BEN CI **NOT RUN（尚未push）**；不得沿用F65舊綠燈。Android/iOS模擬器與真機、真人UX均OWNER HOLD，Production NO-GO，無部署。

## 立即安全收尾

1. 文件F66/F67已追加FEATURES及ENGINEERING_NOTES、研究實作來源／決策／ROADMAP；跑輕量lesson gate及git diff --check，確認只收本輪來源與測試。
2. packages/bridge_core/pubspec.lock是本次測試生成、原先不存在，已刪，不要誤commit。截圖及build logs不入Git。
3. 本交接更新提交後，查新SHA CI並記實際status；有失敗只修必要回歸。若CI仍未觸發或受quota限制，記URL／pending並讓後續agent查，不聲稱PASS。
4. 回退以本次feature commit的git revert；無schema／資料遷移。不要reset --hard或清別人工作。若local preview要停，只針對本次exec sessions31187(8736)、52489(8737)、63848(8738)，不殺其他process。

## 留給其他 agent 的低風險任務（未派發；由 owner 後續指派）

- **L1 雙語／輔具文案核對。** 範圍app_copy.dart的新selectCall/confirmCall/submittingCall/biddingPaused/moreBidLevels/callMeaningUnknown/awaitingCall，及兩Widget的語意名。核對zh-TW/en、200%字體與375px截圖，可調字詞／換行，不能改Core legalCalls、canAct、_sentVersion、確認送出或未知含義政策。交付現有工程筆記補證據，不新增docs／不跑整副牌矩陣。
- **L2 文件證據校對。** 只改7份canonical docs中的舊F63～F65「CI尚未跑」與當前結論矛盾之處；以明確SHA/run URL核對，不改歷史FAIL為PASS、不把研究CI當release核准。不動功能／測試，無須重跑昂貴suite。此項也可補本次新SHA最終CI status。
- **L3 授權資料機械盤點。** 在既有RESEARCH_REPORTS列installed playing_cards內附檔案、版本／archive hash、LICENSE/notice路徑及可查來源；只收集事實，不裁決商用／再散布合法性，不下載未授權素材、不把API key或私牌寫入文件，不改dependency或資產bundle。法律／權重／native binaries發行範圍仍需較高風險審查。
- **L4 最終history對話框視覺留證。** 用fresh loopback origin的已編譯Web及公開測試局，在375px核對N/E/S/W全欄、四個call都在clip內、點call出現未知說明；保存正常尺寸截圖至本機artifact，不入Git。禁止改規則／送出狀態，裝置QA仍HOLD。

## 本次功能 SHA 的 CI URLs

- Flutter M2 Single Player: https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40599751337 (in_progress)
- M3.4-M3.5 Experimental Precision Gateway and Evaluation: https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40599751294 (in_progress)
- BEN Flutter Chrome Real E2E (M2-F07/F09): https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40599751276 (in_progress)
- M4 Custom Convention Drafts — Domain and Flutter: https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40599751296 (in_progress)
- Feature Learning Gate: https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40599751250 (success)
- M5 Public Auction Coach — Domain and Flutter: https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40599751293 (in_progress)
- Bridge Core CI: https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40599751233 (success)
- Bridge Gateway A4.2 CI: https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/40599751247 (success)

## 下一個高風險產品任務（尚未開始）

- 主工作區開局／繼續後預設進專注桌、返回同一session，統一Local與Gateway的路由／恢復／終局／錯誤生命週期。需保持續局同意與fail-closed；不要交輕量agent用單一按鈕改名冒充完成。
- 已驗證叫品解釋需要本局GameSystems身分與可信版本化含義；當前inspector只公開資訊與UNKNOWN。不能從上游SAYC或LLM捏造BEN推理。

## 功能commit前git status（供追溯）

```
 M AGENTS.md
 M apps/bridge_academy_flutter/integration_test/android_rollback_confirm_test.dart
 M apps/bridge_academy_flutter/integration_test/android_table_test.dart
 M apps/bridge_academy_flutter/integration_test/browser_ben_declarer_test.dart
 M apps/bridge_academy_flutter/integration_test/browser_ben_test.dart
 M apps/bridge_academy_flutter/integration_test/browser_gateway_real_test.dart
 M apps/bridge_academy_flutter/integration_test/browser_secure_checkpoint_test.dart
 M apps/bridge_academy_flutter/integration_test/browser_table_test.dart
 M apps/bridge_academy_flutter/lib/src/app_copy.dart
 M apps/bridge_academy_flutter/lib/src/bridge_app.dart
 M apps/bridge_academy_flutter/lib/src/gateway_table.dart
 M apps/bridge_academy_flutter/lib/src/widgets/bridge_bidding_box.dart
 M apps/bridge_academy_flutter/lib/src/widgets/bridge_focus_table.dart
 M apps/bridge_academy_flutter/lib/src/widgets/bridge_table_components.dart
 M apps/bridge_academy_flutter/lib/src/widgets/bridge_table_toolbar.dart
 M apps/bridge_academy_flutter/test/a3_accessibility_test.dart
 M apps/bridge_academy_flutter/test/a3_bidding_box_test.dart
 M apps/bridge_academy_flutter/test/a3_table_components_test.dart
 M apps/bridge_academy_flutter/test/a3_table_toolbar_test.dart
 M apps/bridge_academy_flutter/test/a5_history_test.dart
 M apps/bridge_academy_flutter/test/a5_pbn_export_test.dart
 M apps/bridge_academy_flutter/test/b1_four_board_practice_test.dart
 M apps/bridge_academy_flutter/test/b5_teaching_review_test.dart
 M apps/bridge_academy_flutter/test/b6_daily_practice_test.dart
 M apps/bridge_academy_flutter/test/board_management_test.dart
 M apps/bridge_academy_flutter/test/bridge_app_test.dart
 M apps/bridge_academy_flutter/test/checkpoint_recovery_notice_test.dart
 M apps/bridge_academy_flutter/test/completed_replay_test.dart
 M apps/bridge_academy_flutter/test/m2_focus_table_test.dart
 M apps/bridge_academy_flutter/test/responsive_layout_test.dart
 M docs/implemented/ENGINEERING_NOTES.md
 M docs/implemented/FEATURES.md
 M docs/planning/CURRENT_HANDOFF.md
 M docs/planning/DECISIONS.md
 M docs/planning/ROADMAP.md
 M docs/research/RESEARCH_REPORTS.md
 M packages/bridge_core/lib/src/game.dart
?? apps/bridge_academy_flutter/lib/src/widgets/bridge_auction_grid.dart
?? apps/bridge_academy_flutter/test_driver/bidding_test_actions.dart
?? packages/bridge_core/test/auction_choices_test.dart
```


## 2026-12-01 BridgeCoach BC-IMPORT-0001

- Owner 要求先做主打題匯入。基底 master 92112f30960c911393598cc2a59ea541f0588869；quota UNKNOWN（本宿主無 get_usage_limits）。本次直接 master、非 force，僅研究資料與既有文件。
- 實際匯入 12 條公開教材結構化記錄至 services/bridge_coach/corpus/；manifest 記 9 個固定來源 revision（含 1 拒絕）、12/12 結構檢查、Grand Coup 重複 H4 已隔離。不是自動 crawler 或已訓練題庫。
- NOT RUN：Core replay、DDS、Single Dummy、CI、裝置 QA、訓練；可正式發布/訓練 0。下一步 BC-WP01 權利閘門及可重現匯入 CLI，BC-WP03 真實求解；不要先用未驗證題出題。
- 回退：git revert 本批 commit；保留 QA HOLD、Production NO-GO。


## 2026-12-01 BridgeCoach BC-IMPORT-0002

- 基底 master a1eec32d268af4e5063071fbb77d475490cd5e66。完成 Python 兩來源匯入器及 13 項測試；真實 Mac Python 3.15.2 13/13 PASS，離線重跑一致。quota UNKNOWN。
- 613 筆本機研究牌例，339 Baker、274 RealBridge；238 主打專題 +214 綜合練習 +161 實戰解說。413 明確合約及莊家、200 欄位待補。先前 12 筆 Wiki 不計入 613。80 防守題排除；未將未驗證研究牌例當正式題庫。
- 本機資料 ~/Downloads/BridgeCoach-Corpus/all_declarer_material.jsonl，combined_report.json；原始與整理後教材不可推公共 repo，rights training/publish=false。公開 repo 保存程式、測試與不含教材內容之統計。執行方式見 corpus/README.md。
- 下一步：取得訓練權利、專家審核分類、補缺欄位、Core replay / DDS / single dummy / 正確解法與反例；CI 及裝置 QA NOT RUN，正式發布/訓練數 0。不要先拿研究記錄當可玩題。回退 git revert 本次 commit；禁止 force push。


## 2026-12-01 BridgeCoach BC-IMPORT-0004

- 基底 master 2ce3a3c169424ea21dc6d8e26ff1d891226b7548；新增競賽匯入器、8 項重播/負面測試、固定來源索引與稽核報告。既有 13 項 + 新 8 項 = 21/21 PASS，本機離線重建 SHA256 一致；quota UNKNOWN。
- 本機 ~/Downloads/BridgeCoach-Corpus/corpus_1000.jsonl（1008 筆）、elite_competition.jsonl（395 新增）、elite_report.json。1000 累計研究量達標；不等於 1000 道國手級題。31 新滿貫、12 完整 13 墩；其餘為部分重播紀錄，不能補造未記錄出牌。4 份行內註解 PBN 待修解析。保留 12 Wiki 獨立資料，不重複計數。
- 下一步：以既有 Core/DDS 真實驗證、專家解說/單明手策略與難度審核從競技牌譜建立可用題；教材權利需確認。正式訓練/發布 0、Core replay/DDS/CI/裝置 QA NOT RUN；原始資料留本機，不公開提交。回退 git revert 本次 commit，禁止 force push。


## 2026-12-01 BC-IMPORT-0005 — 5,000 unique local research records

基底 1,008，新增 3,992；總數 5,000。固定來源 ContractBridge/pbn-files revision baa1b3df9b54d071c155670a85cbb45727c5916c，官方 repository ZIP SHA256 7011b26be4c3c8f1744d4a5b9431471a37fbdf29e410578c70bcba1806e12e95。1,394 PBN，排除不明比較/單張/未選年代 63 檔，4 檔解析問題，1,327 檔成功解析、44,470 記錄，25,062 拒絕、884 基底重複、10,021 候選重複；8,503 唯一候選選 3,992。新增 73 具主打相關註解候選（heuristic）、474 完整 13 磴、3,518 部分合法重播、346 滿貫，57 賽事資料夾。不能稱 5,000 道已證明國手級主打題。23/23 Python 3.15.2 unit tests PASS；離線重跑兩次同 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f。本機 ~/Downloads/BridgeCoach-Corpus/corpus_5000.jsonl（12,605,415 bytes）、batch5_report.json。原始及整理資料留本機，公開 repo 只保存程式/測試/統計。研究用途；訓練、發布權利尚未清權；Core、DDS、single dummy、難度校準、CI NOT RUN。Bridge Training CC0 但禁止未授權批量擷取，未爬取。原 QA HOLD/NO-GO 不變。下一步優先驗證有教學解說的材料、取得授權資料及訓練權利，不再以競技牌譜數量冒充教練品質。


## 2026-12-01 BC-CURATE-0001

- Owner 要求整理既有 5,000 筆；基底 master 8eb88c99598e2ec93c5868f9a98faef4a9468ce9；quota UNKNOWN（宿主無 get_usage_limits）。無新下載、未覆寫原始 corpus_5000.jsonl。新增 corpus/curate_corpus.py、test_curation.py、curation_summary.json。
- 本機 ~/Downloads/BridgeCoach-Corpus/organized_v1/：corpus_5000_curated.jsonl、catalog.sqlite3、review_queue.csv、curation_report.json。5000 筆來源與結構重查、1024 原始來源 URL hash、486 full/3901 prefix/613 none、12 legacy status clarified；Q1 457/Q2 232/Q3 483/Q4 3828/Q0 0。527 筆技術候選，未經策略驗證。30/30 Python 3.15.2 tests PASS，deterministic rebuild 與 5000 SQLite offsets PASS；整理後 JSONL SHA256 1d70b0256ce1614333fa7f1e92468686f660cb0f0c24a33ca356dda95ea196d9。
- 全部資料 LOCAL_RESEARCH_ONLY，training/publish false，split UNASSIGNED。Core replay/DDS/single dummy/正式難度/CI/裝置 QA NOT RUN。下一步 Q1 語意/策略/反例驗證、Q2 補資料；不得上傳本機資料、不得提前訓練。保留 QA HOLD/NO-GO；回退 Git revert，私有整理檔可重建，原始保留。


## 2026-12-01 C04-A — 689 筆來源解說第一輪萃取

- 基底 master e4241bdc31932aadebfba093e59d7329b407e251；quota UNKNOWN（無 get_usage_limits）。689/689 解說完成 offset/hash 證據分段，11,299 段；224 筆腳本牌張候選，676 策略候選、331 錯誤警示候選。未改 5000 原始與 curated。新增 corpus/extract_lesson_evidence.py、test_lesson_evidence.py、c04_summary.json。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04_v1/lesson_evidence_689.jsonl、semantic_review_queue.csv、c04_report.json。輸出 SHA256 59dc1a42307719279681c8e6d709cbea0dc008e2e9d9494651158f951ddb3d1e；37/37 tests PASS，deterministic rebuild PASS。所有私有 evidence 留本機。無新下載、無 LLM、無權利變更。
- C04-A 完成；C04-B 深度逐題語意精煉/專家審閱仍未完成（0 certified solutions），先 Q1 457 再 Q2 232，不能把正規式路由當主打解答；C05 補缺時查 source mention/牌張一致性與多合約歧義。C06 正確策略/錯誤因果、DDS/SD/難度與 CI NOT RUN；train/publish=false。回退 Git revert，本機衍生證據可重建。QA HOLD/NO-GO 保留。


## 2026-12-01 C04-B B01 — 20 筆 ChatGPT 逐題語意研究

- 基底 master f969e997cc1ae7224e03e0af7a435c3a7c3e8291；quota UNKNOWN。採 Owner 明示選擇之 ChatGPT 語意分析；本機小模型 3 題試驗排除於正式研究進度。B01 20/20 Q1，七種主題、80 interpretations、243 evidence links、20 generation hypotheses。未更改 baseline 5000 或 C04-A 證據檔。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04b_chatgpt/b01_review_notes.private.json、b01_semantic_reviews.private.jsonl、b01_review_index.csv、b01_report.json。私有輸出 SHA256 31d19260829d4a7a0d8f8acd009cded3d6248f9b6b4736c33c79c31ac186aff9。44/44 tests PASS，deterministic bind PASS；僅檢查 evidence span integrity，不是專家認證。
- B01 binder 目前為固定20筆的批次驗收器，後續擴充增量/去重與版本化。C04-B 累計20/689，剩669；Q1 剩437、Q2 232。下一批 B02 累計100。0 DDS/SD/verified counterexample/training/publish/coach calibrated，CI NOT RUN。權利未清，私有研究資料不公開、不進模型訓練。維持 QA HOLD/NO-GO；git revert 回退程式/報告，私有原始資料保留。


## 2026-12-01 C04-B B02 — 100/689 ChatGPT 逐題語意研究

- 基底 master 081540412b9ada6fc41cf020ef3dcd126af71356；quota UNKNOWN。B02新增80，累計100；四個20題私人notes，未使用本機LLM。400 interpretations、1305 evidence links、100 generation hypotheses；完整覆蓋投入、交通、擠牌、忍讓，將牌15/20、飛牌2/20、建立花色3/20。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04b_chatgpt/ 的 b02_part01..04_notes.private.json、b02_cumulative_reviews.private.jsonl、b02_cumulative_index.csv、b02_report.json。累計JSONL SHA256 9322223a378f0af28c7ea981f05c56b74ed7617d53c1f06a97030800f01f3f40；原始5000 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f 不變。49/49 tests PASS、deterministic rebuild PASS。新增增量binder驗證B01原始hash及重新綁定、拒絕重複ID/family及非專題。證據完整性不等於語意正確性或策略證明。
- 下一B03累計200，需擴充binder之B02 cap及適用來源，先完成剩餘40專題，再選60完整情境教材。總待589（Q1 357/Q2 232）。0 DDS/SD/專家認證/已驗證反例/校準難度，CI NOT RUN，training/publish=false。禁止公開原文/逐題私有研究，權利未清勿訓練；QA HOLD/NO-GO保留。回退git revert，私人notes與原始資料不覆寫。


## 2026-12-01 C04-B B03 — 200/689 ChatGPT 逐題研究

- 基底 master 33552e285d48e27200403d39a3193528e6c7eaab。B03新增100（專題40/綜合60），累計200；140專題全部完成語意研讀，800 interpretations、2253 evidence links、200 generation hypotheses。未使用本機LLM。新增10份私人part notes及增量binder，B01/B02重新綁定及hash檢查通過。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04b_chatgpt/ 的 b03_part01..10_notes.private.json、b03_cumulative_reviews.private.jsonl、b03_cumulative_index.csv、b03_report.json。累計JSONL SHA256 a7b398d184df83affcb6e12c683ba87739509b1bbb27ebe94c4207abe64c81b1；原始5000 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f 不變。54/54 tests PASS、200 unique id/family、deterministic rebuild PASS。兩新來源疑義待查；證據完整性不等於解讀與策略正確性。
- B04目標累計457，剩257 Q1（13其他教學、149綜合、95附解說競技），之後232 Q2；需擴充binder上限及歷史牌例role gate，保留歷史行為非最佳打法的狀態。0 DDS/SD/專家認證/已驗證反例/難度校準，CI NOT RUN，training/publish=false。權利未清不公開逐題資料、不訓練。維持QA HOLD/NO-GO；回退git revert，私人notes與原始資料不覆寫。


## 2026-12-01 C04-B B04 — 261/457 checkpoint (IN PROGRESS)

- 基底 master f1bb2a5e0da57d32472ae080d8e09cbd25bf12f4；quota UNKNOWN。B04本次新增61（40綜合、13教學、8競技），累計261/689，尚未達457。另4競技資料缺主打證據，triage不計入完成。140專題與Baker100 Deals全數研究。未使用本機LLM。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04b_chatgpt/：b04_part01..06_notes.private.json、b04_triage01.private.json、b04_cumulative_reviews.private.jsonl、b04_cumulative_index.csv、b04_report.json。累計JSONL SHA256 2284ce8e6e0b711c021fbab862260659dc4bcbefd4f28899f75c8f60151b2450；原始5000 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f 不變。61/61 tests PASS、deterministic rebuild PASS、B01–B03重綁定通過。增量binder支援競技評論與triage證據驗證，歷史出牌不等於最優策略。
- 下一批接續B04剩196 Q1（109綜合、68精英、19競技參考，含4 triage需補主打證據）；Q2 232尚未開始。不得把缺證據案例當已研究主打解答。後續來源不足者可保留triage並重新評估原457目標，不虛增數字。0 DDS/SD/專家認證/已驗證反例/難度校準，CI NOT RUN，training/publish=false。權利未清不公開逐題資料、不訓練；QA HOLD/NO-GO保留；回退git revert，私人原始資料不覆寫。


## 2026-12-01 C04-B B04 — 300/457 checkpoint (IN PROGRESS)

- 基底 master 6b36b22644c010afd7e2f1250a8e0c1458131d23；quota UNKNOWN。本次新增39筆Baker 100NT（001–040，014不在固定語料），B04階段累計新增100，C04-B總計300/689。1200 interpretations、3186 evidence links、300 generation hypotheses，無本機LLM。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04b_chatgpt/ 新增 b04_part07..10_notes.private.json，更新 b04_cumulative_reviews.private.jsonl、b04_cumulative_index.csv、b04_report.json。累計JSONL SHA256 4dcccad5309a12da62de61b31f5a2f447f53b45ce73119365538bdeb0f345023；前261筆重建 SHA256 2284ce8e6e0b711c021fbab862260659dc4bcbefd4f28899f75c8f60151b2450 不變；原始5000 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f 不變。61/61 tests PASS、deterministic rebuild PASS、300唯一ID/family。累計11來源疑義，非已驗證修正。證據完整性非策略證明。
- 接續B04剩157 Q1：Baker100NT 041–100共60、RealBridge綜合10、精英競技68、競技參考19（含既有4待補證據）。Q2 232未開始。不得以缺證據資料灌充。0 DDS/SD/專家認證/已驗證反例/難度校準，CI NOT RUN，training/publish=false。私人材料不公開、不訓練。維持QA HOLD/NO-GO；回退git revert，私人notes及原始資料保留。


## 2026-12-01 C04-B B04 — 360/457 checkpoint (IN PROGRESS)

- 基底 master 03269cd1bd7c0cc6caf4ae3460d16e0855b62cfa；quota UNKNOWN。新增60筆Baker100NT 041–100，固定系列99/99；B04累計新增160，C04-B總計360/689。1440 interpretations、3907 evidence links、360 generation hypotheses，未使用本機LLM。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04b_chatgpt/ 新增 b04_part11..16_notes.private.json；更新 b04_cumulative_reviews.private.jsonl、b04_cumulative_index.csv、b04_report.json。累計JSONL SHA256 aded0ca56dbfd01ce68ec09eb7f0c0a17f0b09e1ba48326123dbb621da68587f；前300筆重建 SHA256 4dcccad5309a12da62de61b31f5a2f447f53b45ce73119365538bdeb0f345023 不變；原始5000 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f 不變。61/61 tests PASS、deterministic rebuild PASS、360唯一ID/family。16來源疑義待查，證據完整性不等於策略正確性。
- 下一批B04剩97 Q1：RealBridge綜合10、精英競技68、競技參考19（含既有4待補證據）。Q2 232未開始。先完成10綜合，再按主打證據逐題處理競技牌例，無足夠證據則triage不計完成；不強求457以灌充。0 DDS/SD/專家認證/已驗證反例/難度校準，CI NOT RUN，training/publish=false。私人資料不公開不訓練；QA HOLD/NO-GO；git revert回退，私人notes及原始資料保留。


## 2026-12-01 C04-B B04 — Q1 disposition complete; semantic target 421/457 (IN PROGRESS)

- 基底 master 8b9588cc1bc87afa8ffef358a612b0c5e90fb722；quota UNKNOWN。新增61（綜合10、精英42、競技參考9），累計421/689；新增32 triage，累計36。Q1全部457筆均有處置，review 421與triage 36互斥、聯集為固定Q1，B04語意研究目標尚缺36。1684 interpretations、4195 evidence links、421 hypotheses，未使用本機LLM。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04b_chatgpt/ 新增 b04_part17..23_notes.private.json、b04_triage02..07.private.json；累計JSONL SHA256 fa0f9213bfd6b51651f368db846ec4e6973a115d1a53f1c4cb18ca8dbc6762c0；前360重建 SHA256 aded0ca56dbfd01ce68ec09eb7f0c0a17f0b09e1ba48326123dbb621da68587f；原始5000 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f 保持不變。61/61 tests PASS、deterministic rebuild PASS、421唯一ID/family；22來源疑義待核。
- 下一批B04-Evidence Recovery：核對36 triage（26 contractbridge-pbn-archive有非空recorded_tricks，其中1筆full_replay=true；10 realbridge-teacher-resources有非空play_evidence）。先檢查完整性、合法性、座位、對應合約及可歸因決策；不要將有牌序等同有最佳策略證據。若新增有效研究，需保存舊triage的歷史、移出active triage並驗不重複；不足者明確保留。Q2 232未開始，完成證據補查後進B05；不虛增457。0 DDS/SD/專家認證/已驗證反例/難度校準，CI NOT RUN，training/publish=false。私人資料不公開不訓練；QA HOLD/NO-GO；git revert回退，私人原始材料及notes保留。

## 2026-12-01 BC-WP03 — offline DDS + bounded single-dummy checkpoint (PARTIAL)

- Base master f82710f3bd1a330363a177a6ec5acc9b4c8a0a86; quota UNKNOWN. Independent clone ~/Downloads/BridgeCoach-WP03/repo. New services/bridge_coach/solver Dart package and Python worker; no corpus/B04–B06, Core, DDS3 adapter, Gateway or UI edits. Explicit authorized teaching fixture replay through Core; offline scope label is not authorization.
- Mac arm64 Dart 3.14.0, Python 3.13.5 isolated venv ~/Downloads/BridgeCoach-WP03/venv. Pinned DDS3 not installed (3.14/3.15 import failed, Bazelisk absent). endplay 0.5.12 wheel installed; high-level import timed out, direct documented DDS legacy ABI one-thread worked, DDS 2.9.0 hash 7f9d5e6f82b2d3f9fb442cc0b5bc00d5056414247b734fcc479b0b88deba1ddf. No vendored binary; endplay MIT/DDS upstream Apache-2.0, redistribution audit pending.
- dart pub get, format, analyze PASS; COACH_PYTHON=<venv>/bin/python COACH_DDS_REAL=1 dart test --reporter expanded 28/28 PASS (15 real engine, 13 non-engine), py_compile PASS. Core 58/58 PASS; existing DDS adapter 6 contract PASS, 1 pinned DDS3 native skipped. 12 true DDS position cross-checks vs exhaustive Core (all partial lengths, five strains, four seats), 2 full synthetic known outcomes, 1 native PIMC regression. Synthetic 1H: 20 compatible worlds, selected two worlds CK perfect-info fraction 1.0 yet common 7-trick policy refuted (376 nodes), 6-trick policy 47 public decisions.
- Belief deterministic enumeration, max64 worlds, no auction likelihood; PIMC equal-weight upper bound; finite-world proof <=4 remaining tricks, node/time UNKNOWN, private world set SHA256. WP03 PARTIAL: pinned DDS3 position backend, representative sampling/weighted beliefs, full 3NT proof, independent replay/counterexample witness, suit combo, performance/CI pending. No training/corpus certification, no device QA. QA HOLD/Production NO-GO. Revert only this commit; local venv disposable, corpus untouched.


## 2026-12-01 C04-B B04 Evidence Recovery — complete (separate replay supplement)

- 基底 master e57c15823a54ea217062f649a6706b4f7333d7a3（保留並行WP03提交）；quota UNKNOWN。36 triage全部原始PBN/auction驗證成功，10 RealBridge補回省略牌序，4完整/32部分；234墩、16部分牌張、478莊方出牌。新增36筆ChatGPT歷史觀察（32決策候選、4決策證據有限）、158錨點。不是新增36筆來源策略解說，421/457 semantic target仍不足36；Q1 457已全數處置、證據補查完成。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04b_chatgpt/：b04_replay_audit.private.jsonl、b04_recovered_plays.private.jsonl、b04_recovery_notes.private.json、b04_recovery_reviews.private.jsonl、b04_replay_audit_summary.json、b04_recovery_summary.json。overlay SHA256 f1891aa7f2e91a1b7a18e227d0529b8fe390c3ad6451cede47d262b8e76edfe9；recovered play SHA256 cc59a598353a9d64d69c73150a6fd3dd7cb2f1f2270fa039445f4c6d8d29468f。前421 SHA256 fa0f9213bfd6b51651f368db846ec4e6973a115d1a53f1c4cb18ca8dbc6762c0、原始5000 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f 均不變。舊triage保留歷史；依最新overlay區分歷史決策候選與有限證據，未改既有B04 merge語意計數。
- 新增 audit_b04_replay.py、bind_b04_recovery.py、test_b04_recovery.py、c04b_b04_recovery_summary.json；71/71 tests PASS、deterministic rebuild PASS。此為36筆範圍修復，尚未全量修正RealBridge匯入器。下一批B05 Q2 232：先檢查來源PBN及出牌完整性，依實際語意或歷史牌序研究分類，不混合計數。優先留意全量RealBridge漏擷取風險，僅增量overlay，不覆寫固定語料。本批未做DDS/SD/專家/難度/CI，training/publish=false，私人材料不公開不訓練，QA HOLD/NO-GO；git revert回退。


## 2026-12-01 C04-B B05 — 16/232 semantic checkpoint (IN PROGRESS)

- 基底master bd648b686afc4e9e3027efe5617e09e92eb5774e；quota UNKNOWN。全部232 Q2來源核對完畢（RealBridge 13 PBN、85專題/5綜合/142競技）；0實際Play/Result，184 auction-derived（含既有欄位）、45無叫牌、3帶+未完成。原始明確合約莊家32。獨立overlay不覆寫原始欄位，教學情境非歷史，建議首攻查持牌，非歷史實際首攻。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04b_chatgpt/：b05_part01_notes.private.json、b05_context_audit.private.jsonl、b05_reviews.private.jsonl、b05_summary.json；context SHA256 37caadaeaf1ba363d49f79f63259cd31d55efa64975fc6c4fd3446be3334e30a，review SHA256 41bc9f3fb775e3d85ab3cd7e952fecaa6e6afb1df507b74a1da3dc341a30b366。首批Set1/Set2共16逐題，64解讀、108 claim evidence links（不含情境refs），2來源疑義；累計437語意+36 B04歷史補查=473已處置，B05剩216。
- 新增 review_b05.py、test_b05.py、c04b_b05_summary.json；79/79 tests PASS、deterministic rebuild PASS、16唯一ID/family。原始5000、B04 421與36 overlay雜湊不變。下一批從boot-camp-april-2023-v2開始，逐題依已還原叫牌及來源教學首攻寫notes，必要時留null首攻；無單一合約或缺主打證據先triage，勿強行填補。全量232稽核不等於已語意研究。無本機LLM、DDS/SD/專家認證/難度/CI未驗，training/publish=false；私料留本機，QA HOLD/NO-GO；git revert回退。

## 2026-12-01 BC-WP03-B — bounded suit combination solver checkpoint

- Base master ceae1c4baac943b04dc120b27d1218bd522138f7; quota UNKNOWN.
Parallel B04–B06 corpus untouched. New solver/lib/src/suit_combination.dart
and test/suit_combination_test.dart, registered part, README/research/handoff
updated. No UI, Core or existing DDS adapter changes.
- Exact isolated suit model with explicit entries, target/loss budget,
forbidden E/W winner, conditional vacancies; Pareto masks for common public
policy robust mass, all positive tied first moves, selected partial policy.
UNKNOWN on limits; max64 worlds; no full-deal/ruff/side-suit or behavioral
likelihood claim.
- Mac arm64 Dart 3.14.0, existing Python 3.13.5/endplay 0.5.12/DDS 2.9.0 venv.
dart format lib test, dart analyze PASS, COACH_PYTHON=<venv>/bin/python
COACH_DDS_REAL=1 dart test --reporter expanded 38/38 PASS (15 real DDS,
23 non-DDS); 10 new tests include independent oracle and policy replay on
18 seeded cases. AQ/32 missing KJ: 52% at 13/13 slots; 2/2 slots 5/6
perfect info vs 4/6 common; J82/AT6 missing K75 A 26%, T/6 zero under
specified assumptions.
- Next WP03-C weighted full-board BeliefProvider/sampling, scalable
full-board search, independent replay/witness, pinned DDS3, benchmark,
CI/integration. No corpus certification, training, device QA or release.
QA HOLD/Production NO-GO unchanged. Rollback revert this commit only.


## 2026-12-01 C04-B B05 — 37/232 checkpoint (IN PROGRESS)

- 基底master b8e901cc9b10603e9bcc56eb24129dab34315851（保留並行WP03 suit-combination solver）；quota UNKNOWN。新增Boot Camp April 2023 Q2全部21筆，B05累計37、148解讀、343 claim links、37 hypotheses；累計458來源語意+36歷史補查=494/689。Q2剩195，未使用本機LLM。
- 本機 ~/Downloads/BridgeCoach-Corpus/knowledge_c04b_chatgpt/ 新增 b05_part02_notes.private.json，更新 b05_reviews.private.jsonl、b05_summary.json；review SHA256 4dd5f659ccba7225af17a01ce414a021582d00cfacd1b2e51861ba7b6d158c8f；前16 SHA256 41bc9f3fb775e3d85ab3cd7e952fecaa6e6afb1df507b74a1da3dc341a30b366；context SHA256 37caadaeaf1ba363d49f79f63259cd31d55efa64975fc6c4fd3446be3334e30a 不變；原始5000/B04 421與36 overlay不變。79/79 tests PASS、deterministic rebuild PASS、37唯一ID/family。4來源疑義待查。
- 下一批September Boot Camp 24，其後May 2024 24、Slam Zone 5。沿用 review_b05.py，作者建議首攻查持牌，非歷史牌序；原始PBN無Play/Result，未完成叫牌+不猜。若來源只有叫牌或不具單一主打情境，應先設獨立triage，不灌充。WP03新solver尚未用於本批，DDS/SD/專家認證/難度/CI未驗，training/publish=false；私人筆記留本機；QA HOLD/NO-GO，git revert回退。

## 2026-12-01 BC-WP03-C — conditional belief research checkpoint

- Base master 8a9929914c22b1bb6ae185fded4d4517dd27b0e3; quota UNKNOWN
(tool not available). B04–B06 corpus and other agents' generator untouched.
Added solver/lib/src/conditional_belief.dart and test/conditional_belief_test.dart;
part/import registered; README/research/handoff updated. No UI/Core/DDS3
adapter edits.
- Exact suit-grouped allocation count under public history, voids and
caller-specified hard HCP/length ranges, iid uniform rank unranking,
exact small supports or weighted sampling (positive uncalibrated hints),
multiplicity, ESS, distinct coverage, private input/result hashes.
UNKNOWN on impossible conditions/resource limits/replay mismatch.
Only authorized offline fixtures after dummy exposure. Sample digest
includes candidate deals privately; not a public API/token.
- Mac arm64 Dart 3.14.0, existing Python 3.13.5/endplay 0.5.12/DDS 2.9.0
venv. Executed dart format lib test, dart analyze PASS,
COACH_PYTHON=<venv>/bin/python COACH_DDS_REAL=1 dart test --reporter expanded
50/50 PASS (17 real DDS, 33 non-DDS). 12 new tests: 3NT support 5,200,300
and constrained 524,290, shape count 1,701,700, 64 unique draws each,
20-world exact equivalence, source-hidden invariance, four rotations,
void, weighted posterior/ESS, 4096-draw convergence regression, zero
support, limits, weighted DDS exact and sampled full 3NT.
- Next WP03-D/E scalable common-policy full-board search, independent replay
and witnesses, calibrated auction/lead/carding model, representative
evaluation and benchmark, pinned DDS3, CI/integration. Existing WorldSet
and weighted PIMC max64 distinct worlds; sampled perfect-info estimates
not population bounds or common-policy proof. No corpus certification,
training, device QA or release. QA HOLD/Production NO-GO. Revert commit only.

## 2026-12-01 BC-WP03-D — advanced weighted single-dummy checkpoint

- Base master f6d9357b4f2cc94ee05465037406145d31cd5634; quota UNKNOWN
(tool unavailable). Independent Mac clone ~/Downloads/BridgeCoach-WP03/repo.
New solver/lib/src/advanced_single_dummy.dart and test/advanced_single_dummy_test.dart,
part registration; conditional_belief.dart now exact BigInt likelihood factors
with existing double probability/ESS, private sample digest encoding changes.
README/research/handoff updated. No Core, corpus/B04–B06, generator, UI or
existing DDS3 adapter edits.
- Weighted Pareto shared-policy lower/upper bounds, per-root comparison,
local transpositions, explicit horizon, target cutoffs, positive optimal
cards only when certified, scoped digests and UNKNOWN resource gates.
Root genuine DDS upper tightening only; not full published alpha-mu,
not a global proof on samples. Lower certificates stop at target.
- Mac arm64 Dart 3.14.0, Python 3.13.5/endplay 0.5.12/DDS 2.9.0.
dart format lib test, dart analyze PASS,
COACH_PYTHON=<venv>/bin/python COACH_DDS_REAL=1 dart test --reporter expanded
61/61 PASS (19 real DDS, 42 non-DDS); 11 new tests. Four-world subset oracle
and 20-world independent certificate replay; fusion CK 3/4 weighted vs
DDS 1, 386 nodes/55 hits; 20-world C5/C9/CK 14/20, 1710 nodes/239 hits.
Five remaining tricks synthetic 3C target 9 already won 8: exact in
four plies; full 3NT sample eight worlds with synthetic hint and horizon
one: D2/D4 0..5/6, no executable winning policy. Full 13-trick proof
NOT ACHIEVED. No CI, device QA, benchmark or corpus certification.
- Next WP03-E: genuine DDS leaf bounds, stronger sound pruning, iterative
deepening, memory/time benchmarking, nontrivial full 3NT finite-world
certificate; WP03-F reusable independent policy replay and counterexample
witness. Calibration, pinned DDS3, integration and release still pending.
QA HOLD / Production NO-GO. Revert this commit only; private venv and corpus
untouched.

## 2026-12-01 最新 owner steering — BridgeCoach v2 integration (ACTIVE; supersedes earlier B05/WP03 next actions)
基準 14fcade4de058aa3e6d1b915536f79a8e547fe70（14fcade WP03-D、f6d9357 WP03-C、b8e901c suit、e57c158 native DDS、8a99299 B05 37）。查核 tree、solver README/public classes、Flutter/Core/Gateway位置及CI。歷史本機 solver61/61（19 native、42 non-native；Dart3.14/Python3.13.5/endplay0.5.12/DDS2.9.0），corpus79/79；458語意+36歷史，均非本次重跑。基準 [Feature Learning Gate](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/46584251236) FAIL：兩份implemented docs未更新；gate unit 7 PASS。本次補列已存在研究功能及限制，不追溯改變舊CI，不宣稱新CI通過。完整13墩非平凡3NT共同策略證明、校準、generator/session/coach app E2E/發行均未驗收。
- quota UNKNOWN（工具缺失）；本次僅修改既有開發指引與基線補登，未寫產品code、未動5000/458/36或研究hash。Git rollback revert本次docs commit，不回退求解器與並行研究。
- 唯一下一步 BC-I00：核對最新SHA，執行Core/solver native與non-native/corpus/feature gate，新增scoped coach CI，檢查並行實作；再 I01 reusable proof/witness+3 StrategySpecs。依[06](../../services/bridge_coach/specs/06_IMPLEMENTATION_AND_ACCEPTANCE.md)連續I02–I07；先可玩的選題→13墩→復盤，不等B05或無限solver研究。
- B05 37/232，剩195暫停；494/689已處置（458語意+36歷史），0 corpus certification。WP03-E/F併入I01/I02按阻塞做；重用Dart solver與Flutter桌面，不造Python solver。私料不公開/外部API/runtime。QA HOLD/Production NO-GO；不增根docs，每次功能commit同步兩份implemented docs、真實驗收與handoff，direct master non-force。

## 2026-12-01 BridgeCoach v2.1 — OSS research and optional home training (docs-only)
- 基準 master 9a80deb09e2b99a0b0a54eb940b4b7bb8674e91e；上一輪整合提交的 [Feature Learning Gate](https://github.com/KuroNekoLi/Bridge-Academy/actions/runs/46587201676) 查核為 SUCCESS，僅文件gate，非solver或產品CI。quota UNKNOWN（工具缺失）。
- Owner要求公開GitHub、論文及搜尋網站指引，提供24hr常開家用主機可能性。已補04 §5（DDS/endplay/BEN/OpenSpiel/bridge_learning/ACE/PyTorch/Aleexm及論文、搜尋SOP）、05 §6（模型/教師/資料/常駐）、06 §8（BC-T00–T05），同步AGENTS/規格/ROADMAP/DECISIONS。公開入口/README/摘要核對，沒有clone/install/license全審或復現論文；bridge_learning未確認license，reference-only；BEN/ACE GPL-3.0需相容性審查。
- 唯一產品next action仍BC-I00，再I01→I07。訓練next可選T00（在實際目標主機經owner確認後inventory/budget），I01後T01；不等訓練，不啟動未驗收常駐。既有5000/458/36權利不變，未寫訓練code、未安裝/運行模型、未碰主機或部署；QA HOLD/NO-GO。
- 依AGENTS每個功能切片同步canonical docs；本批docs-only，未重新跑本機tests。Git rollback只revert本批，保留原始成果與並行提交。
