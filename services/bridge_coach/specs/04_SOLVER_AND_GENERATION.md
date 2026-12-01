# 04｜主打求解、自適應防守、生成與驗證
狀態：已有WP03 A–D scoped solver；WP04生成與runtime防守待實作；研究依據 https://arxiv.org/abs/1911.07960 、https://arxiv.org/abs/2101.12639 、https://github.com/dds-bridge/dds 、https://endplay.readthedocs.io/ 、https://github.com/lorserker/ben 、https://github.com/hanyuu11/bridge_learning 。先重用，核對授權/pin/可執行性/Apple Silicon 或 Linux、Windows CI；沒有實測不得稱已整合。BEN 現有 pin/模型不可被新上游隨意覆蓋。

## 1. 求解層
DDSAdapter.solve(full_world, history, contract) -> 各合法牌可得墩數/最優後續結果，明示全知假設；記錄 DDS 回傳代表未來墩數或總墩數的轉換，必測雙方 turn/trump/partial trick。DDS 僅 offline/已授權教學或完局，不對一般 live 對局公開。
BeliefProvider.worlds(public_observation, constraints, seed, budget) -> legal worlds/weights/coverage。由 endplay 條件發牌或精確枚舉；移除已打牌、符合四手張數、缺門、首攻、已聲明可信叫牌約束；不把推測當硬限制。對手行為/叫牌 likelihood 須有證據，未校準先標 uniform-conditional 等明確假設。
PIMC baseline：對候選動作在各 world 求 DDS，作估計/上界研究；不得稱 guarantee 或證明後續共同策略。
Exact small-world verifier：有限集合 W；莊家資訊 I 含南北已知手牌、公開歷史、合約、當前 turn。若莊家行動，存在一個所有相容世界均合法的動作，使其後所有防守觀察分支均成立；防守行動按可見出牌分支，每分支保留能合法產生該牌的世界，逐一檢驗。終端按目標評估。對完備且已明定的 W、無截斷/剪枝不完備才可標 PROVEN_WITHIN_SCOPE。防守可視為全知對抗者，明示比實戰強的假設；固定牌型與實際防守模型另評。Cache key 至少包含 normalized observation, worlds/weights digest, objective, search config。對多目標/機率不得用「每 world 最佳」的非法策略融合；估計策略用實際共同 policy rollout。
V1 先做小型殘局 verifier + 完整 3NT 的已核准有限教學世界策略驗證；之後擴張 αμ/achievable sets（搜尋截斷標近似）、BEN 實戰對照。時間/節點/世界上限與 timeout；若未證明則 UNKNOWN 或 ESTIMATED，絕不 fallback 成確定結論。對單明手最佳化採獨立 holdout worlds、common random numbers、CI/樣本數；信賴區間不是最優性證明。

## 2. Adaptive defense
Bridge Master 參考官方 https://news.bridgebase.com/bridge-master/ 。實作獨立模式，不複製題庫/私有協定。每次玩家行動需 Core 驗證所有相容世界；防守可選某個合法可觀察行動，其後 W'=所有與該行動及完整歷史相容的原世界子集。不得插入新世界、改已打牌、違反缺門、虛構叫牌或改南北手牌。每一步 W' 非空、終局輸出一個可重播 witness。固定模式一開始固定世界，不得調整。Adaptive mode 的防守可以專為找反例，不宣稱是實戰對手最可能行為；明確標示。
候選防守依 objective/value 及 deterministic tie-break 排序；選擇能反證錯誤路線的已驗證合法分支；不存在則繼續合法防守而非造假。先離線生成/驗證策略樹，runtime 只 replay 選合法分支。玩家另解落在未驗證區域時，標 UNKNOWN，允許完成/送人工審核，不因不在作者腳本就判錯。所有回合 actor/turn/dummy 由 Core 判定。
錯誤路線反例要能重播到實際未成約；若僅證明不保證成約，寫「失去保證」而非「必宕」。

## 3. Puzzle generation
Template constraints 來自 TechniqueRecord（交通、失墩、威脅牌、必要首攻、迷惑路線、反例條件）；先用 endplay 條件發牌/預置牌，再評估 OR-Tools 是否必要；不要重寫 dealer/DDS。兩條路：a) 從合法專家技術抽象成原創模板，b) 隨機/對抗式搜尋找策略分岔；不能將未許可原題同構翻版當原創。
生成→合法性→合約/首攻→DDS 快速排除→單明手共同策略→錯誤反例→替代解法→技術分類→難度→重複與權利檢查→review/publish。設 seed、attempt/time budget、拒絕原因 taxonomy、去重/相似度、題源與 template/version provenance；每題一個可重現命令。優先建立保證成約類（受限世界顯式）；單明手證明不成立則不得發布該類。抽樣估計題單獨標、預設不混入嚴格保證題。
禁止靠出題者私牌決定玩家下一步；正式發布需至少一個可執行的有效策略及至少一個有教育意義的錯誤路線（若無，列為示範而非正式挑戰）；同等正確解皆接受。

## 4. v2 現有實作重用與收斂
先讀 ../solver/README.md。Dart solver已有conditional belief、weighted PIMC、shared search bounds、isolated suit solver；64 unique worlds、maxPlies 1..52、資源限制UNKNOWN、root DDS upper tightening；尚無完整13墩非平凡3NT共同策略證明、production witness replay、校準模型或holdout。保留測試；獨立驗證器/反例/scoped certificate是I01，sound scalability僅服務I02實際題目阻塞。禁止無限擴張solver卻無題可玩。生成沿用Dart/Core及現有發牌工具，不要求新Python服務或OR-Tools。Adaptive用prevalidated scope/policy，fixed/adaptive均需13墩E2E。完整證明不足只可明示scope或估計研究；嚴格發布與action bounds依06。
