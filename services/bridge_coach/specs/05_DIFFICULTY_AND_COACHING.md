# 05｜難度、錯誤診斷、解說與持續訓練
狀態：v2 待整合；依06 I04–I07。難度五級為產品映射（參考 Bridge Master，不冒稱官方對應）。國手/世界級標籤在專家校準前只稱候選 L4/L5。
## 1. 難度與標籤
DifficultyFeatures：策略必要深度、有效分支數、近似替代路線與陷阱、關鍵交通/時序、資訊推論量、技術組合、回合數、提示強度、不同 solver budget 的成功率；非單靠牌張點力或技術名字。初期可解釋 heuristic（feature normalization + versioned coefficients），存 raw features、score、level、confidence、missing features；先用授權或自行構造且經專家評估的 benchmark 校準分界。若 Bridge Master 沒授權資料，僅人工產品觀察/原創專家 benchmark，不能複製它的標籤入庫。
後續資料：首次未提示、完整/放棄、每次提示、耗時（活躍時間與中斷分開）、決策品質、牌手自述能力/盲審等級及樣本數。重打與已見答案不當首次樣本。採 logistic/IRT 或更簡單模型先建立基線；樣本不足標 LOW/UNKNOWN，不能單一玩家推斷全體難度。按來源/題族分 holdout；報 MAE、ordinal accuracy、混淆矩陣、calibration；資料不足不作國手能力宣稱。
選題：可按 level/技術/有無將/目標篩選，混合題隱藏技術；依玩家弱點、近幾題表現、間隔複習/多樣性，無題明確提示而不降級冒充。

## 2. Diagnosis
在每個莊家決策前保存當時 observation/policy value；基於相同 world 集、目標與搜尋設定比較合法候選及實際出牌。第一個關鍵失誤 = 首次失去已驗證保證策略，或在同資訊下出現有證據的實質 value regret；不同目標分別判斷，不以終局倒推責任。可修復錯誤與後續必然影響分開；等價牌/同等策略接受。樣本不確定時回 UNKNOWN/INCONCLUSIVE。
Mistake taxonomy: WINNER_COUNT, TIMING, ENTRY_DESTROYED, UNBLOCKING, HOLDUP, DANGEROUS_HAND, SAFETY, TRUMP_CONTROL, RECTIFY_COUNT, THREAT_MANAGEMENT, MISREAD_DISTRIBUTION, COMBINING_CHANCES, PROBABILITY, OTHER/UNKNOWN。技術診斷必須有牌局證據（前後可達性、關鍵條件、反例）及 technique id；無足夠證據不從數值差臆測原因。
可重播反例：具體 world/完整合法防守分支（reveal 後）、該決策前替代策略及差異。對概率題給條件假設、樣本量、誤差；合約失敗但原決策最佳要明說。教學反例不等於防守者一定如此出牌。

## 3. Explanation
先以 deterministic structured facts + zh-TW/en 模板生成，LLM 可選作表達層；只傳經授權資料、已核准 public facts/solution evidence，不輸出內部思維、杜撰牌張、或宣稱知道 BEN 思考過程。檢查每張牌、turn、trick winner、候選、數字與證據一致；驗證不過回模板或 UNKNOWN。提示分 tier：觀念、檢查交通/時序等、候選、完整解；前三級禁止不必要揭露 hidden worlds。正式復盤：合約/目標→第一失誤→其原因→合法反例→正確策略及防守分支→可替代策略→下一道練習。每個 coach claim 綁 evidence_id。
## 4. 自主改進與真實模型訓練
Phase A（V1 必要）：閱讀授權教材→萃取 TechniqueRecord→模板/約束→生成→驗證→rejection 轉 regression fixture→更新生成規則→隔離 holdout 前後對比；此為可持久化自我改進，不稱模型權重訓練。使用者反饋經引擎/專家審核再入知識庫。
Phase B（資料足夠才做）：生成策略/難度 model 可採 supervised ranking/classification；若 BEN/其他模型授權及訓練可重現才做 imitation/self-play/強化學習；莊家只收觀察資訊，防守分座位，teacher DDS 全知標籤不可直接冒充 single dummy policy。reward 為可驗證有效率、多樣性/難度匹配與決策品質，不獎勵無解題。版本 registry、dataset/license manifest、seed、hyperparameters、weights hash、baseline/candidate/holdout、rollback。新模型通過客觀門檻才 promotion；無改善保留舊模型。禁止自行購買 GPU/API、無界工作或在未授權VPS背景訓練。訓練需明確啟動、budget/stop/resume；家用主機的選配持續訓練依本文件§6與06的獨立BC-T軌。

## 5. v2 診斷決策
出牌前固定observation/objective/assumptions/scope；有保證證書與反證才判失去保證，或同scope best lower > chosen upper證明regret。界重疊不判錯。歷史結果、DDS單世界、source推薦、抽樣PIMC非單明手真值。已達目標且無超磴目標時不標後續策略損失。區別失去保證/估計機率下降/實際宕約；未知分支合法完成。只有已驗證predicate與反例才能標技術因果，否則一般regret或UNKNOWN。四級提示、未揭曉不泄漏暗牌或混合題技術。難度、A/B/C/D benchmark見06，五級先estimated，首次與重打分開。

## 6. 家用24hr訓練節點（v2.1，owner提供常開主機）
Owner 2026-12-01表示有24hr常開家用主機，可開發持續自訓模型。本節與06的BC-T00–T05規範是可選並行研發契約，不是已開始訓練、主機已連線或已核准長期無人值守運轉。允許實作、測試訓練pipeline；正式常駐前須確認目標主機/OS/CPU/RAM/GPU/VRAM/磁碟/散熱與資源預算、啟動及停止設定。不可推定是目前Mac、NVIDIA或特定算力，不自行購買/開雲端/開public port。

### 訓練目標與模型
不是訓練通用LLM，也不是讓ChatGPT在背景讀教材。先做小型專用模型，PyTorch MLP/簡單序列模型基線：公開觀察→合法52張action mask→候選牌policy logits、目標條件value/置信。優先學習排序/估計以加快search和生成；選擇器仍由Core/solver驗證。可另外訓練belief head預測未見牌的條件分布，須符合已知持牌/缺門/張數約束，不能用神經網路替代可行性檢查；先跟uniform conditional/既有加權模型比較。模型輸出不是教學證明，解說仍走05 facts/evidence。輸入只含當時莊家手、已揭露明手、public auction/lead/events、turn、contract/objective、known constraints、legal mask；防守模型每席自己的觀察，不共享搭檔私牌；禁止full deal、teacher private feature、future play、答案/世界ID進student。四家牌僅在隔離teacher/evaluation儲存。

### 生成→標註→訓練→驗證循環
- Core合法發牌/原創StrategySpec、seed、family、不同合約/首攻/局面；不同來源/題族split，train/dev固定，最終sealed holdout不參與調參/每輪promotion。可擴增原創、權利明確資料；既有5000/458/36均維持training=false，不默認解禁。
- Teacher層：DDS標註每個固定世界的雙明手價值及上界；不可直接拿隱藏世界best card當單明手ground truth。共享公開觀察用同一belief/scope，有限共同策略及實際policy rollout產生 action/value targets、等價解集合、lower/upper/unknown/weight/teacher version；不確定標籤遮罩或降權，不強迫唯一動作。DDS-only樣本單列auxiliary研究。以Core重播校驗；同公開觀察換暗牌，student features相同。
- Supervised ranking/soft targets先做小模型，合法mask + 多解目標；按contract make/指定objective評分。先小樣本可重現，逐步擴至1萬、10萬原創positions（目標而非保證）。按完整牌局/題族split，禁止同一牌局不同trick跨split。
- 再做search-guided distillation；用已驗證teacher改善candidate ordering，量測等預算及等品質下速度/coverage。模型只提出行動，Core驗合法，solver驗證策略。探索self-play/RL前先有可靠監督baseline；固定完整deal，獨立對手池（合法heuristic、既有BEN在授權範圍、歷史champion、強搜尋），對手只看合法資訊；全知adversarial教學另標，不能作正常牌局self-play。reward按成約/明示計分目標，不能把宕約直接當錯或鼓勵作弊、偏易合約。與baseline同seed/board/對手/計分，paired評估。
- 獨立dev/challenge評估：合法率100%、資訊洩漏0、已發布證明/反例replay100%、無known-correct false accusation；候選相對champion在預先固定的主要指標/不劣化容差及paired confidence interval通過才提議promotion，按NT/有將/技術/難度報告樣本及unknown。禁止挑seed、只看train loss、每輪調holdout；定期獨立盲審，最終sealed test由owner/獨立評估執行一次，重用則降級dev。改善不明保留champion，rollback版本不可變。運行中只使用已核准模型；本機candidate自動產出不等於正式發布。未驗證模型不能出正式題或判錯。

### 常駐實作契約（待建）
建議 services/bridge_coach/training/ 為獨立Python package/CLI；Dart solver/Core以有界離線JSONL worker/manifest提供teacher，Python不另造規則權威。初期CPU MLP+Core/DDS teacher，實測CUDA (NVIDIA) 或Apple MPS可用再啟用；https://docs.pytorch.org/docs/stable/notes/mps.html 、https://docs.pytorch.org/tutorials/beginner/saving_loading_models.html 、https://docs.pytorch.org/docs/stable/notes/randomness.html 。pin Python/PyTorch/依賴，依硬體實測；不同平台不保證bitwise重現。
持久化run_id、git SHA、資料manifest/split/hash、teacher/engine/model版本、config/seed、RNG、optimizer/scheduler、global step、checkpoint、validation history及資源統計；atomic temp+fsync/rename、checksum、最後良好checkpoint、保留有限數量、備份/restore、拒絕不受信pickle/checkpoint；權重不入Git。registry狀態 candidate/validated/champion/rejected/retired；promotion 原子切換，rollback上一champion。首次本機只跑有界smoke，不做無限loop。持續工作由使用者主機上的可停止daemon/service timer執行，不依賴聊天或agent常駐；Linux systemd user timer/service、macOS launchd、Windows Task Scheduler擇實際OS，先手動驗收再owner確認自啟。配置 max workers/CPU threads/GPU memory batch/RAM/磁碟 quota、最小free disk、每日運算/電力預算、工作時段/降載、timeout/backoff、single-instance lock、heartbeat、crash limit、pause/stop/kill switch、安全重啟；溫度/資源依實際監控及安全門檻，不繞過系統保護。預設local-only無外部API/telemetry、無公開端口；日志只聚合/opaque IDs。測試中斷恢復、磁碟不足、OOM、壞checkpoint、重啟、重複作業、權利撤回、promotion失敗。每天本地摘要：新增有效positions、教師拒絕率、steps、held-dev指標、champion差異、資源/錯誤、最後checkpoint；不承諾ChatGPT背景監控。
