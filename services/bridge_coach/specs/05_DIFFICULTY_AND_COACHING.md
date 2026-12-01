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
Phase B（資料足夠才做）：生成策略/難度 model 可採 supervised ranking/classification；若 BEN/其他模型授權及訓練可重現才做 imitation/self-play/強化學習；莊家只收觀察資訊，防守分座位，teacher DDS 全知標籤不可直接冒充 single dummy policy。reward 為可驗證有效率、多樣性/難度匹配與決策品質，不獎勵無解題。版本 registry、dataset/license manifest、seed、hyperparameters、weights hash、baseline/candidate/holdout、rollback。新模型通過客觀門檻才 promotion；無改善保留舊模型。禁止自行購買 GPU/API、無限 loop 或在 VPS 背景訓練。訓練需明確啟動、budget/stop/resume。

## 5. v2 診斷決策
出牌前固定observation/objective/assumptions/scope；有保證證書與反證才判失去保證，或同scope best lower > chosen upper證明regret。界重疊不判錯。歷史結果、DDS單世界、source推薦、抽樣PIMC非單明手真值。已達目標且無超磴目標時不標後續策略損失。區別失去保證/估計機率下降/實際宕約；未知分支合法完成。只有已驗證predicate與反例才能標技術因果，否則一般regret或UNKNOWN。四級提示、未揭曉不泄漏暗牌或混合題技術。難度、A/B/C/D benchmark見06，五級先estimated，首次與重打分開。
