# 正式 skill 資料夾

目前是空的：這個框架只定義「需要什麼功能的 skill」，實際 skill 經過選擇流程後才放進來。

## 所有 agent 共同的基礎需求
1. **讀取派工單**：讀 Brief、確認目標、輸入、寫入範圍與完成條件；缺欄位或範圍不清就先問。
2. **寫交付物**：依固定格式寫 deliverables/<brief_id>.md：≤10 行摘要、產物路徑、每條完成條件的證據、facts 與 hypotheses 分開。（開源參考：obra/superpowers · verification-before-completion）
3. **長任務續做**：每完成一段就寫 checkpoint；被中斷或重派時從斷點接上，不從頭來。
4. **token 預算與被擋處理**：記錄用量，80% 警告、100% 停下；速率限制退避重試，額度或登入失效就停下回報，不重試。
5. **提問與升級**：卡住或需要決定時，把問題寫清楚交回 PM 後結束，不空等。
6. **機密衛生**：金鑰、密碼、客戶資料不進檔案、log、搜尋字串。
7. **寫新 skill**：同樣步驟做了兩次或缺少能力時，寫成 skill-lab 草稿並登記，當次就能以路徑使用。（開源參考：anthropics/skills · skill-creator、obra/superpowers · writing-skills）

## 選擇流程
1. **列需求**：每個 agent 的「需要的 skill」清單（必要／次要）就是需求規格。
2. **找候選**：依序找內部既有的 → 開源的（本頁列的參考）→ 自己寫。
3. **安全審查**：開源 skill 常附腳本，先讀過；不得有外連上傳、寫死金鑰或超出用途的指令。
4. **試用**：放進 `skill-lab/` 用一兩份真實 Brief 試跑，記錄到 USAGE.jsonl。
5. **評估**：成功率、輸出品質、token 用量、是否需要改寫才能符合內部格式。
6. **選定**：放進各工具的正式 skill 資料夾，記錄來源與版本；在 agent 定義中配戴（Claude：`skills:`；OpenCode：permissions；Cursor：提示詞清單）。

## 放進來之後
在各 agent 的 `permissions` 中，於 `skill` 的 deny 規則之後加入 allow，例如 `{action: skill, resource: "anl-*", effect: allow}`。
