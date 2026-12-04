import sqlite3
from pathlib import Path

import pytest

from app import create_app
from app.pet import Pet
from app.storage import init_db, load_pet, save_pet


def test_pet_api_supports_read_and_effective_action(tmp_path: Path) -> None:
    database_path = tmp_path / "pet.db"
    app = create_app({"TESTING": True, "DATABASE": str(database_path)})
    client = app.test_client()

    page = client.get("/")
    page_text = page.get_data(as_text=True)
    assert page.status_code == 200
    assert "我的電子雞" in page_text
    for action, label in (
        ("feed", "餵食"),
        ("play", "玩耍"),
        ("sleep", "睡覺"),
        ("clean", "清潔"),
    ):
        assert f'data-action="{action}"' in page_text
        assert label in page_text
    assert 'id="pet-face"' not in page_text
    assert "(^_^)" not in page_text
    assert 'id="pixel-chick"' in page_text
    assert 'id="restart-button"' in page_text
    assert 'id="pet-name"' in page_text
    assert 'id="command-form"' not in page_text

    initial = client.get("/api/pet")
    assert initial.status_code == 200
    assert initial.json["hunger"] == 100
    assert initial.json["status"] == "happy"

    save_pet(
        Pet(
            hunger=75,
            mood=60,
            energy=80,
            cleanliness=90,
            updated_at=initial.json["updated_at"],
        ),
        database_path,
    )
    fed = client.post("/api/pet/action", json={"action": "feed"})

    assert fed.status_code == 200
    assert fed.json["hunger"] == 100
    assert fed.json["status"] == "normal"
    assert fed.json["delta"] == {
        "hunger": 25,
        "mood": 5,
        "energy": 0,
        "cleanliness": -2,
    }
    assert fed.json["effective"] is True
    assert fed.json["message"] == "餵食了，飽食度 +25"


def test_restart_resets_pet_and_returns_happy_state(tmp_path: Path) -> None:
    database_path = tmp_path / "pet.db"
    app = create_app({"TESTING": True, "DATABASE": str(database_path)})
    save_pet(
        Pet(
            hunger=0,
            mood=0,
            energy=0,
            cleanliness=0,
            is_dead=True,
        ),
        database_path,
    )

    response = app.test_client().post("/api/pet/restart")
    saved_pet = load_pet(database_path, now=response.json["updated_at"])

    assert response.status_code == 200
    assert response.json["status"] == "happy"
    assert response.json["is_dead"] is False
    assert response.json["message"] == "重新開始了！小雞又精神飽滿了。"
    assert response.json["name"] == "小雞"
    assert (
        saved_pet.hunger,
        saved_pet.mood,
        saved_pet.energy,
        saved_pet.cleanliness,
    ) == (100, 100, 100, 100)


def test_restart_accepts_and_persists_custom_pet_name(tmp_path: Path) -> None:
    database_path = tmp_path / "named-pet.db"
    app = create_app({"TESTING": True, "DATABASE": str(database_path)})

    response = app.test_client().post(
        "/api/pet/restart",
        json={"name": "小糰子"},
    )
    saved_pet = load_pet(database_path, now=response.json["updated_at"])

    assert response.status_code == 200
    assert response.json["name"] == "小糰子"
    assert response.json["message"] == "重新開始了！小糰子又精神飽滿了。"
    assert saved_pet.name == "小糰子"


@pytest.mark.parametrize(
    ("name", "expected_error"),
    [
        ("   ", "姓名請輸入 1 到 20 個字。"),
        ("小" * 21, "姓名請輸入 1 到 20 個字。"),
        (123, "姓名必須是文字。"),
    ],
)
def test_restart_rejects_invalid_name(
    tmp_path: Path, name: object, expected_error: str
) -> None:
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "pet.db")})

    response = app.test_client().post("/api/pet/restart", json={"name": name})

    assert response.status_code == 400
    assert response.json["error"] == expected_error


def test_full_stat_action_returns_200_without_saving(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_path = tmp_path / "pet.db"
    app = create_app({"TESTING": True, "DATABASE": str(database_path)})
    client = app.test_client()
    client.get("/api/pet")
    save_calls: list[tuple[object, ...]] = []
    monkeypatch.setattr("app.routes.save_pet", lambda *args: save_calls.append(args))

    response = client.post("/api/pet/action", json={"action": "feed"})

    assert response.status_code == 200
    assert response.json["effective"] is False
    assert response.json["delta"] == {
        "hunger": 0,
        "mood": 0,
        "energy": 0,
        "cleanliness": 0,
    }
    assert response.json["message"] == "已經吃飽了。"
    assert save_calls == []


def test_action_api_rejects_invalid_payload_and_unknown_action(
    tmp_path: Path,
) -> None:
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "pet.db")})
    client = app.test_client()

    invalid_payload = client.post("/api/pet/action", json={})
    unknown_action = client.post("/api/pet/action", json={"action": "dance"})

    assert invalid_payload.status_code == 400
    assert unknown_action.status_code == 400


def test_zero_energy_marks_pet_dead_and_rejects_actions(tmp_path: Path) -> None:
    database_path = tmp_path / "pet.db"
    app = create_app({"TESTING": True, "DATABASE": str(database_path)})
    save_pet(Pet(energy=0), database_path)
    client = app.test_client()

    state = client.get("/api/pet")
    response = client.post("/api/pet/action", json={"action": "sleep"})

    assert state.json["is_dead"] is True
    assert response.status_code == 409
    assert "已經死亡" in response.json["error"]


def test_sleep_halves_decay_for_40_seconds_and_restores_energy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_path = tmp_path / "sleeping-pet.db"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(database_path),
            "DECAY_INTERVAL_SECONDS": 6,
        }
    )
    current_time = [100.0]
    monkeypatch.setattr("app.storage.time.time", lambda: current_time[0])
    save_pet(
        Pet(
            hunger=80,
            mood=80,
            energy=50,
            cleanliness=80,
            updated_at=100,
            decay_checked_at=100,
        ),
        database_path,
    )
    client = app.test_client()

    started = client.post("/api/pet/action", json={"action": "sleep"})
    blocked_action = client.post("/api/pet/action", json={"action": "feed"})

    assert started.status_code == 200
    assert started.json["sleeping"] is True
    assert started.json["sleep_remaining_seconds"] == 40
    assert started.json["energy"] == 50
    assert started.json["delta"] == {
        "hunger": 0,
        "mood": 0,
        "energy": 0,
        "cleanliness": 0,
    }
    assert started.json["message"] == "開始睡覺，40 秒後醒來。"
    assert blocked_action.status_code == 409

    current_time[0] = 139
    still_sleeping = client.get("/api/pet")

    assert still_sleeping.json["sleeping"] is True
    assert still_sleeping.json["sleep_remaining_seconds"] == 1
    assert still_sleeping.json["energy"] == 47

    current_time[0] = 140
    awakened = client.get("/api/pet")

    assert awakened.status_code == 200
    assert awakened.json["sleeping"] is False
    assert awakened.json["hunger"] == 63
    assert awakened.json["mood"] == 74
    assert awakened.json["energy"] == 77
    assert awakened.json["cleanliness"] == 71


def test_sleep_keeps_low_stats_alive_until_wake(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_path = tmp_path / "low-stats-sleep.db"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(database_path),
            "DECAY_INTERVAL_SECONDS": 6,
        }
    )
    current_time = [100.0]
    monkeypatch.setattr("app.storage.time.time", lambda: current_time[0])
    save_pet(
        Pet(
            hunger=1,
            mood=1,
            energy=1,
            cleanliness=1,
            updated_at=100,
            decay_checked_at=100,
        ),
        database_path,
    )
    client = app.test_client()

    started = client.post("/api/pet/action", json={"action": "sleep"})
    current_time[0] = 139
    still_sleeping = client.get("/api/pet")

    assert started.json["sleeping"] is True
    assert still_sleeping.json["sleeping"] is True
    assert still_sleeping.json["is_dead"] is False
    assert min(
        still_sleeping.json[name]
        for name in ("hunger", "mood", "energy", "cleanliness")
    ) == 1

    current_time[0] = 140
    awakened = client.get("/api/pet")

    assert awakened.json["sleeping"] is False
    assert awakened.json["is_dead"] is False
    assert awakened.json["energy"] == 31

    current_time[0] = 146
    dead = client.get("/api/pet")

    assert dead.json["is_dead"] is True
    assert any(
        dead.json[name] == 0
        for name in ("hunger", "mood", "energy", "cleanliness")
    )


def test_pet_load_caps_offline_decay_at_24_steps(tmp_path: Path) -> None:
    database_path = tmp_path / "pet.db"
    init_db(database_path)
    save_pet(
        Pet(
            hunger=100,
            mood=100,
            energy=100,
            cleanliness=100,
            updated_at=10,
        ),
        database_path,
    )

    pet = load_pet(
        database_path,
        now=10 + 25 * 3600,
        interval=3600,
        max_steps=24,
    )

    assert pet.hunger == 0
    assert pet.mood == 52
    assert pet.energy == 76
    assert pet.cleanliness == 28
    assert pet.updated_at == 10 + 25 * 3600


def test_app_uses_configured_30_second_decay_interval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_path = tmp_path / "pet.db"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(database_path),
            "DECAY_INTERVAL_SECONDS": 30,
        }
    )
    save_pet(Pet(updated_at=100), database_path)
    monkeypatch.setattr("app.storage.time.time", lambda: 130)

    response = app.test_client().get("/api/pet")

    assert app.config["DECAY_INTERVAL_SECONDS"] == 30
    assert response.json["hunger"] == 95
    assert response.json["mood"] == 98
    assert response.json["energy"] == 99
    assert response.json["cleanliness"] == 97
    assert response.json["updated_at"] == 130


def test_app_accepts_half_second_test_interval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_path = tmp_path / "fast-pet.db"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(database_path),
            "DECAY_INTERVAL_SECONDS": 0.5,
        }
    )
    save_pet(Pet(updated_at=100), database_path)
    monkeypatch.setattr("app.storage.time.time", lambda: 101)

    response = app.test_client().get("/api/pet")

    assert app.config["DECAY_INTERVAL_SECONDS"] == 0.5
    assert response.json["hunger"] == 90
    assert response.json["mood"] == 96
    assert response.json["energy"] == 98
    assert response.json["cleanliness"] == 94
    assert response.json["updated_at"] == 101


def test_previous_three_level_database_migrates_stats_to_100(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "previous.db"
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE pet (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                hunger INTEGER NOT NULL,
                mood INTEGER NOT NULL,
                energy INTEGER NOT NULL,
                cleanliness INTEGER NOT NULL,
                stage TEXT NOT NULL,
                updated_at REAL NOT NULL,
                vitality_elapsed REAL NOT NULL DEFAULT 0
            )
            """
        )
        connection.execute(
            """
            INSERT INTO pet
                (id, name, hunger, mood, energy, cleanliness, stage, updated_at)
            VALUES (1, '小雞', 100, 2, 3, 100, 'baby', 100)
            """
        )

    pet = load_pet(database_path, now=100)

    assert pet.energy == 100
    assert pet.mood == 67

    save_pet(Pet(energy=1, mood=2, updated_at=100), database_path)
    persisted = load_pet(database_path, now=100)
    assert persisted.energy == 1
    assert persisted.mood == 2
