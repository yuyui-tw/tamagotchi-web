from app import create_app

# 本機體驗用；全新寵物未互動約 5 分鐘進入死亡狀態。
app = create_app({"DECAY_INTERVAL_SECONDS": 15})


if __name__ == "__main__":
    app.run(debug=True)
