# 電子雞網頁遊戲 (tamagotchi-web)

以瀏覽器遊玩的離線電子雞。後端 Python (Flask)，本機 SQLite 存檔，前端原生 HTML/CSS/JS。

## 需求
- Python 3.12+
- Git
- VS Code（建議安裝 .vscode/extensions.json 內的擴充套件）

## 快速開始
```bash
git clone https://github.com/<GitHub帳號>/tamagotchi-web.git
cd tamagotchi-web
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
python run.py
```
開啟 http://127.0.0.1:5000

## 測試
```bash
pytest
```

## 功能範圍 (MVP)
- 一隻寵物，飽食度、心情、體力與清潔度皆為 0–100
- 以餵食、玩耍、睡覺、清潔四個按鈕照顧寵物；主要數值到 100 時操作仍可呼叫，但不產生效果
- 重新開始時可輸入 1–20 字的寵物姓名，姓名會保存並顯示於狀態面板
- 飽食度、心情、體力或清潔度任一降至 0 時進入死亡狀態，停止接受照顧操作；前端以像素圖顯示狀態，不使用顏文字
- 預設衰減間隔 `DECAY_INTERVAL_SECONDS=30`，每個間隔依序減少飽食度 5、心情 2、體力 1、清潔度 3
- 本機 `python run.py` 使用 90 秒衰減間隔，全新寵物未互動約 30 分鐘進入死亡狀態；`create_app()` 預設仍為 30 秒
- 睡覺持續 40 秒，期間四項數值的衰減速率減半；醒來後恢復體力，睡眠期間暫停其他照顧操作
- 離線補算最多 24 個衰減間隔；正式版可將間隔設為 3600 秒，即最多補算 24 小時
- API 操作回應包含 `status`、各數值 `delta`、`effective` 與文字 `message`
- 存檔於本機 SQLite（data/pet.db，不進版控）
- `DECAY_INTERVAL_SECONDS` 可由 Flask app 設定覆寫；本機體驗使用 90 秒，測試可使用 30 秒
- 完全離線，不呼叫任何外部 API

## 文件
- 架構：docs/ARCHITECTURE.md
- 設計說明：docs/DESIGN.md
- 協作規範：CONTRIBUTING.md
- 設計說明會隨程式開發與變更同步更新，請以文件反映目前實際行為。

## GitHub 協作
- 首次備份與 GitHub 倉庫設定請參考 [CONTRIBUTING.md](CONTRIBUTING.md)。
- 修改請透過 Pull Request 合併；GitHub Actions 會執行測試與 Ruff 檢查。
- 本倉庫設定為公開，請勿提交密碼、金鑰或個人資料。