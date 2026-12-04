import sqlite3
import time
from dataclasses import replace
from pathlib import Path

from app.pet import (
    DEFAULT_DECAY_INTERVAL,
    MAX_DECAY_STEPS,
    Pet,
    decay,
    finish_sleep,
)

DEFAULT_DATABASE = Path(__file__).resolve().parent.parent / "data" / "pet.db"


def init_db(database_path: Path = DEFAULT_DATABASE) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS pet (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                name TEXT NOT NULL,
                hunger INTEGER NOT NULL,
                mood INTEGER NOT NULL,
                energy INTEGER NOT NULL,
                cleanliness INTEGER NOT NULL,
                stage TEXT NOT NULL,
                updated_at REAL NOT NULL,
                stats_version INTEGER NOT NULL DEFAULT 1,
                is_dead INTEGER NOT NULL DEFAULT 0,
                decay_checked_at REAL,
                decay_remainder_seconds REAL NOT NULL DEFAULT 0,
                sleep_started_at REAL,
                sleep_until REAL
            )
            """
        )
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(pet)").fetchall()
        }
        was_three_level_schema = (
            "vitality_elapsed" in columns and "stats_version" not in columns
        )
        if "stats_version" not in columns:
            connection.execute(
                "ALTER TABLE pet ADD COLUMN stats_version INTEGER NOT NULL DEFAULT 1"
            )
        if "is_dead" not in columns:
            connection.execute(
                "ALTER TABLE pet ADD COLUMN is_dead INTEGER NOT NULL DEFAULT 0"
            )
        if "decay_checked_at" not in columns:
            connection.execute("ALTER TABLE pet ADD COLUMN decay_checked_at REAL")
        if "decay_remainder_seconds" not in columns:
            connection.execute(
                """
                ALTER TABLE pet
                ADD COLUMN decay_remainder_seconds REAL NOT NULL DEFAULT 0
                """
            )
        if "sleep_started_at" not in columns:
            connection.execute("ALTER TABLE pet ADD COLUMN sleep_started_at REAL")
        if "sleep_until" not in columns:
            connection.execute("ALTER TABLE pet ADD COLUMN sleep_until REAL")

        if was_three_level_schema:
            for column in ("energy", "mood"):
                connection.execute(
                    f"""
                    UPDATE pet
                    SET {column} = CASE
                        WHEN {column} = 1 THEN 33
                        WHEN {column} = 2 THEN 67
                        WHEN {column} = 3 THEN 100
                        ELSE {column}
                    END
                    WHERE {column} BETWEEN 0 AND 3
                    """,
                )


def save_pet(pet: Pet, database_path: Path = DEFAULT_DATABASE) -> None:
    init_db(database_path)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            INSERT INTO pet (
                id, name, hunger, mood, energy, cleanliness, stage, updated_at,
                is_dead, decay_checked_at, decay_remainder_seconds,
                sleep_started_at, sleep_until
            ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                hunger = excluded.hunger,
                mood = excluded.mood,
                energy = excluded.energy,
                cleanliness = excluded.cleanliness,
                stage = excluded.stage,
                updated_at = excluded.updated_at,
                is_dead = excluded.is_dead,
                decay_checked_at = excluded.decay_checked_at,
                decay_remainder_seconds = excluded.decay_remainder_seconds,
                sleep_started_at = excluded.sleep_started_at,
                sleep_until = excluded.sleep_until
            """,
            (
                pet.name,
                pet.hunger,
                pet.mood,
                pet.energy,
                pet.cleanliness,
                pet.stage,
                pet.updated_at,
                int(pet.is_dead),
                pet.decay_checked_at,
                pet.decay_remainder_seconds,
                pet.sleep_started_at,
                pet.sleep_until,
            ),
        )


def restart_pet(
    database_path: Path = DEFAULT_DATABASE,
    now: float | None = None,
    name: str = "小雞",
) -> Pet:
    current_time = time.time() if now is None else now
    pet = replace(
        Pet(),
        name=name,
        updated_at=current_time,
        decay_checked_at=current_time,
    )
    save_pet(pet, database_path)
    return pet


def load_pet(
    database_path: Path = DEFAULT_DATABASE,
    now: float | None = None,
    interval: float = DEFAULT_DECAY_INTERVAL,
    max_steps: int = MAX_DECAY_STEPS,
) -> Pet:
    if interval <= 0:
        raise ValueError("interval must be positive")
    if max_steps < 0:
        raise ValueError("max_steps must not be negative")

    current_time = time.time() if now is None else now
    init_db(database_path)

    with sqlite3.connect(database_path) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute("SELECT * FROM pet WHERE id = 1").fetchone()

    if row is None:
        pet = replace(
            Pet(),
            updated_at=current_time,
            decay_checked_at=current_time,
        )
        save_pet(pet, database_path)
        return pet

    pet = Pet(
        name=row["name"],
        hunger=row["hunger"],
        mood=row["mood"],
        energy=row["energy"],
        cleanliness=row["cleanliness"],
        stage=row["stage"],
        updated_at=row["updated_at"],
        is_dead=bool(row["is_dead"]),
        decay_checked_at=row["decay_checked_at"],
        decay_remainder_seconds=row["decay_remainder_seconds"],
        sleep_started_at=row["sleep_started_at"],
        sleep_until=row["sleep_until"],
    )
    stored_pet = pet
    last_checked_at = (
        pet.updated_at
        if pet.decay_checked_at is None
        else pet.decay_checked_at
    )
    observed_time = max(current_time, last_checked_at)
    elapsed_seconds = max(0, observed_time - last_checked_at)

    decay_segments: list[tuple[float, bool]] = []
    if pet.sleep_started_at is not None and pet.sleep_until is not None:
        awake_before_sleep = max(
            0.0, min(observed_time, pet.sleep_started_at) - last_checked_at
        )
        sleeping_elapsed = max(
            0.0,
            min(observed_time, pet.sleep_until)
            - max(last_checked_at, pet.sleep_started_at),
        )
        awake_after_sleep = max(
            0.0, observed_time - max(last_checked_at, pet.sleep_until)
        )
        decay_segments = [
            (awake_before_sleep, False),
            (sleeping_elapsed, True),
            (awake_after_sleep, False),
        ]
    else:
        decay_segments = [(elapsed_seconds, False)]

    total_decay_seconds = pet.decay_remainder_seconds + sum(
        elapsed * (0.5 if sleeping else 1.0)
        for elapsed, sleeping in decay_segments
    )
    remaining_steps = max_steps
    remainder_seconds = pet.decay_remainder_seconds
    for elapsed, sleeping in decay_segments:
        segment_total = remainder_seconds + elapsed * (0.5 if sleeping else 1.0)
        segment_steps = max(0, int(segment_total // interval))
        steps = min(remaining_steps, segment_steps)
        pet = decay(
            pet,
            steps * interval,
            interval,
            steps,
            minimum_stat_value=1 if sleeping else 0,
        )
        remaining_steps -= steps
        remainder_seconds = segment_total - segment_steps * interval
        if steps < segment_steps:
            break

    if total_decay_seconds > interval * max_steps:
        pet = replace(
            pet,
            updated_at=observed_time,
            decay_remainder_seconds=0.0,
        )
    else:
        pet = replace(
            pet,
            decay_remainder_seconds=max(0.0, remainder_seconds),
        )

    pet = replace(pet, decay_checked_at=observed_time)
    if pet.sleep_until is not None and observed_time >= pet.sleep_until:
        pet = finish_sleep(pet)

    if pet != stored_pet:
        save_pet(pet, database_path)
    return pet
