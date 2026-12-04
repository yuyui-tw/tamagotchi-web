# 架構

```text
瀏覽器像素寵物與操作按鈕 (static/js) ──fetch──> Flask routes ──> pet.py (邏輯)
                                    └──────> storage.py ──> SQLite
```

## 模組職責
| 檔案 | 職責 |
|---|---|
| pet.py | Pet dataclass、apply_action()、decay()、get_status()，維護四項 0–100 數值 |
| storage.py | init_db()、load_pet()、save_pet()，依衰減間隔補算並持久化 |
| routes.py | Flask Blueprint，文字操作 API、delta 計算與狀態回應 |
| static/js/main.js | 綁定操作按鈕、依數值顯示像素狀態與互動紀錄、輪詢寵物狀態 |

## 資料表 pet
id INTEGER PK (固定 1), name TEXT, hunger INT, mood INT,
energy INT, cleanliness INT, stage TEXT, updated_at REAL,
stats_version INT, is_dead INT, decay_checked_at REAL,
decay_remainder_seconds REAL, sleep_started_at REAL, sleep_until REAL

## 離線補算
`DECAY_INTERVAL_SECONDS` 預設為 30（測試用；正式版改為 3600），每個間隔執行一步，
最多補算 24 步。`updated_at` 只前進完整步數，因此未滿一個間隔的餘數會保留；
超過上限時，套用 24 步後將 `updated_at` 設為目前時間，捨棄額外離線時間。
本機執行器 `run.py` 覆寫為 90 秒，全新寵物未互動約 30 分鐘可進入死亡狀態；
`create_app()` 未覆寫時仍使用 30 秒預設值。

睡覺會持續 40 秒，期間以一半速率累積衰減時間；睡眠結束後恢復 30 點體力，
並扣除 2 點飽食度。睡眠期間各數值衰減最低保留 1，醒來後恢復正常死亡判定；
睡眠狀態與衰減餘數會持久化，睡眠期間拒絕其他照顧操作。

每步飽食度減 5、心情減 2、體力減 1、清潔度減 3，並以 `clamp()` 限制在 0–100。
操作的主要數值已滿 100 時回傳原寵物、不保存狀態；有效操作回傳四項數值的
`delta`、`status`、`effective` 與文字 `message`。

## 狀態判斷
依序判斷：任一數值為 0 → `critical`；飽食度低於 30 → `hungry`；
體力低於 30 → `sleepy`；清潔度低於 30 → `dirty`；心情低於 30 → `sad`；
四項皆至少 70 → `happy`；其他情況為 `normal`。
四項數值任一歸零時標記為死亡，存入 `is_dead` 並拒絕後續操作。

前端以四個操作按鈕呼叫 API，並以像素角色及互動紀錄呈現狀態與回應，不使用顏文字。
像素角色會依心情、飽食度、清潔度與體力分別疊加狀態圖樣；操作時短暫顯示對應圖樣，再回到最新狀態圖。
遊戲面板依視窗寬高自適應排列；桌面使用雙欄，窄螢幕將寵物數值與操作／紀錄壓縮排列，優先讓主要資訊同時可見。

## 擴充（MVP 之後）
動畫、進化階段、商店、音效、多寵物。