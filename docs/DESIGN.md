# 遊戲設計說明

本文說明電子雞的核心狀態、時間遞減、玩家操作流程、狀態判定與外觀呈現。程式行為變更時，請同步更新本文件。

## 開發環境設定與流程

使用 Python 3.12、Flask、SQLite 與原生 JavaScript；前端不需 Node.js、npm 或建置工具。以下指令以 Windows PowerShell 為例：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python run.py
```

開發伺服器預設在 `http://127.0.0.1:5000`，`run.py` 將本機衰減間隔設為 15 秒；由 `create_app()` 建立的預設值為 30 秒。執行測試：

```powershell
python -m pytest
```

本機設定由 `run.py` 傳給 app factory：

```python
# run.py
app = create_app({"DECAY_INTERVAL_SECONDS": 15})

if __name__ == "__main__":
    app.run(debug=True)
```

日常開發流程：

1. 從最新的 `main` 建立 `feature/<簡述>` 或 `fix/<簡述>` 分支。
2. 依模組職責修改程式；新增邏輯時，在 `tests/` 補上 pytest 測試。
3. 本機執行 `python -m pytest`，確認測試通過。
4. 推送分支並建立 Pull Request；等待 GitHub Actions 測試及 Ruff 檢查通過後再合併。
5. 若程式行為改變，同步更新本文件及相關架構文件。

Ruff 目前由 CI 執行，本機安裝與檢查暫緩。協作細節另見 `CONTRIBUTING.md`。

## 核心狀態管理

寵物由 `Pet` 資料類別保存狀態。四項核心數值皆限制在 0–100，數值變更使用 `clamp()`：

| 欄位 | 中文名稱 | 用途 |
|---|---|---|
| `hunger` | 飽食度 | 餵食可恢復；隨時間下降 |
| `mood` | 心情 | 玩耍可提升；隨時間下降 |
| `energy` | 體力 | 睡覺可恢復；隨時間下降 |
| `cleanliness` | 清潔度 | 清潔可恢復；隨時間下降 |

`is_dead` 記錄寵物是否死亡；`updated_at`、`decay_checked_at` 與 `decay_remainder_seconds` 用於記錄衰減時間與未滿一個間隔的餘數。睡眠開始和結束時間也會保存，讓睡眠與離線時間補算在重新載入後繼續正確運作。
`name` 保存玩家為寵物設定的姓名；重新開始時可輸入 1–20 字的新姓名，並顯示於狀態面板。

遊戲邏輯集中在 `app/pet.py`，以不可變的 `Pet` 資料類別與純函式處理狀態；資料讀寫由 `app/storage.py` 負責，HTTP API 由 `app/routes.py` 提供。

```python
@dataclass(frozen=True)
class Pet:
    hunger: int = 100
    mood: int = 100
    energy: int = 100
    cleanliness: int = 100


def clamp(value: int) -> int:
    return max(0, min(100, value))
```

## 時間遞減

後端以 `time.time()` 的秒數差計算經過時間。預設每 30 秒補算一個衰減間隔；每個間隔飽食度減 5、心情減 2、體力減 1、清潔度減 3。每次最多補算 24 個間隔，尚未滿一個間隔的時間會保留至下次。

前端每秒向 `GET /api/pet` 輪詢狀態；輪詢會促使後端檢查並補算時間，但數值遞減並不是由前端計時器直接執行。睡眠持續 40 秒，期間衰減速度減半，數值最低保留 1；醒來時體力增加 30、飽食度減少 2，之後恢復一般衰減與死亡判定。

```python
# app/storage.py
current_time = time.time() if now is None else now
elapsed_seconds = max(0, observed_time - last_checked_at)

# app/pet.py
steps = min(max_steps, max(0, int(elapsed_seconds // interval)))
updated = replace(
    pet,
    hunger=max(minimum_stat_value, clamp(pet.hunger - 5 * steps)),
    mood=max(minimum_stat_value, clamp(pet.mood - 2 * steps)),
    energy=max(minimum_stat_value, clamp(pet.energy - steps)),
    cleanliness=max(minimum_stat_value, clamp(pet.cleanliness - 3 * steps)),
)
```

## 玩家操作流程（Input → Process）

玩家按下照顧按鈕後，前端以 `POST /api/pet/action` 傳送操作名稱。後端載入並補算最新狀態，再由 `apply_action()` 驗證死亡、睡眠及操作條件，更新狀態、計算數值差異，最後回傳狀態、`delta`、`effective` 與文字訊息。前端收到結果後更新數值、狀態、像素外觀及互動紀錄。
重新開始時，前端先請玩家輸入姓名並確認；`POST /api/pet/restart` 驗證姓名不可空白且長度不超過 20 字，然後重置寵物數值、保存新姓名並清空本次互動紀錄。取消輸入或確認不會重置狀態。

| 操作 | 數值變更 |
|---|---|
| 餵食 `feed` | 飽食度 +25、心情 +5、清潔度 -2 |
| 玩耍 `play` | 心情 +15、飽食度 -5、體力 -10 |
| 睡覺 `sleep` | 開始睡眠；40 秒後體力 +30、飽食度 -2 |
| 清潔 `clean` | 清潔度 +30、心情 +2 |
| 重新開始 | 輸入 1–20 字姓名後重置數值、睡眠與死亡狀態，並清空互動紀錄 |

上述數值均經 `clamp()` 限制在 0–100。若操作主要對應的數值已是 100，操作不會產生效果；睡眠期間其他照顧操作會被拒絕。

```javascript
// app/static/js/main.js
const options = action
  ? {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action }),
    }
  : {};
const response = await fetch(action ? "/api/pet/action" : "/api/pet", options);
```

```python
# app/routes.py
pet = _load_pet()
before = pet
pet = apply_action(
    pet,
    payload["action"],
    now=(
        pet.updated_at
        if pet.decay_checked_at is None
        else pet.decay_checked_at
    ),
)
delta = {name: getattr(pet, name) - getattr(before, name) for name in STAT_NAMES}
```

```python
# app/pet.py
if action == "feed":
    updated = replace(
        pet,
        hunger=clamp(pet.hunger + 25),
        mood=clamp(pet.mood + 5),
        cleanliness=clamp(pet.cleanliness - 2),
    )
    return replace(updated, is_dead=_has_zero_stat(updated))
```

## 狀態判定與外觀

`get_status()` 依序判定狀態：

1. 任一數值為 0：`critical`
2. 飽食度低於 30：`hungry`
3. 體力低於 30：`sleepy`
4. 清潔度低於 30：`dirty`
5. 心情低於 30：`sad`
6. 四項數值皆至少 70：`happy`
7. 其他情況：`normal`

前端依狀態和各數值區間，在原生 JavaScript 產生的像素角色上疊加對應狀態圖樣；目前不是切換外部圖片，也不使用顏文字。寵物姓名顯示於狀態面板，死亡時改顯示墓碑像素圖。

任一核心數值降至 0 即標記死亡，保存至 `is_dead`，並停止接受照顧操作。玩家可使用重新開始操作重置寵物狀態。

```python
# app/pet.py
def get_status(pet: Pet) -> str:
    if any(getattr(pet, name) == 0 for name in STAT_NAMES):
        return "critical"
    if pet.hunger < 30:
        return "hungry"
    if pet.energy < 30:
        return "sleepy"
    if pet.cleanliness < 30:
        return "dirty"
    if pet.mood < 30:
        return "sad"
    if all(getattr(pet, name) >= 70 for name in STAT_NAMES):
        return "happy"
    return "normal"
```

```javascript
// app/static/js/main.js
if (pet.hunger < 30) overlays.add("hungry");
if (pet.mood < 30) overlays.add("sad");
if (pet.energy < 30) overlays.add("sleepy");
if (pet.cleanliness < 30) overlays.add("dirty");
overlays.add(spriteName);
```

死亡標記由核心狀態更新邏輯完成：

```python
def _has_zero_stat(pet: Pet) -> bool:
    return any(getattr(pet, name) == 0 for name in STAT_NAMES)


if pet.is_dead or _has_zero_stat(pet):
    raise PetIsDeadError("小雞已經死亡，無法再操作。")
```
