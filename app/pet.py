from dataclasses import dataclass, replace

DEFAULT_DECAY_INTERVAL: int = 30  # 正式版改為 3600
MAX_DECAY_STEPS: int = 24
SLEEP_DURATION_SECONDS: int = 40

ACTION_MAIN_STATS: dict[str, str] = {
    "feed": "hunger",
    "play": "mood",
    "sleep": "energy",
    "clean": "cleanliness",
}

STAT_NAMES: tuple[str, ...] = ("hunger", "mood", "energy", "cleanliness")


@dataclass(frozen=True)
class Pet:
    name: str = "小雞"
    hunger: int = 100
    mood: int = 100
    energy: int = 100
    cleanliness: int = 100
    stage: str = "baby"
    updated_at: float = 0.0
    is_dead: bool = False
    decay_checked_at: float | None = None
    decay_remainder_seconds: float = 0.0
    sleep_started_at: float | None = None
    sleep_until: float | None = None


class PetIsDeadError(ValueError):
    pass


class PetIsSleepingError(ValueError):
    pass


def clamp(value: int) -> int:
    return max(0, min(100, value))


def _has_zero_stat(pet: Pet) -> bool:
    return any(getattr(pet, name) == 0 for name in STAT_NAMES)


def apply_action(pet: Pet, action: str, now: float | None = None) -> Pet:
    if action not in ACTION_MAIN_STATS:
        raise ValueError(f"Unknown action: {action}")
    if pet.is_dead or _has_zero_stat(pet):
        raise PetIsDeadError("小雞已經死亡，無法再操作。")
    if pet.sleep_until is not None:
        raise PetIsSleepingError("小雞正在睡覺，醒來後才能繼續操作。")

    if getattr(pet, ACTION_MAIN_STATS[action]) == 100:
        return pet

    if action == "sleep":
        sleep_started_at = pet.updated_at if now is None else now
        return replace(
            pet,
            sleep_started_at=sleep_started_at,
            sleep_until=sleep_started_at + SLEEP_DURATION_SECONDS,
        )
    if action == "feed":
        updated = replace(
            pet,
            hunger=clamp(pet.hunger + 25),
            mood=clamp(pet.mood + 5),
            cleanliness=clamp(pet.cleanliness - 2),
        )
        return replace(updated, is_dead=_has_zero_stat(updated))
    if action == "play":
        updated = replace(
            pet,
            hunger=clamp(pet.hunger - 5),
            mood=clamp(pet.mood + 15),
            energy=clamp(pet.energy - 10),
        )
        return replace(updated, is_dead=_has_zero_stat(updated))
    updated = replace(
        pet,
        mood=clamp(pet.mood + 2),
        cleanliness=clamp(pet.cleanliness + 30),
    )
    return replace(updated, is_dead=_has_zero_stat(updated))


def finish_sleep(pet: Pet) -> Pet:
    if pet.sleep_until is None:
        return pet
    if pet.is_dead:
        return replace(pet, sleep_started_at=None, sleep_until=None)

    updated = replace(
        pet,
        hunger=max(1, clamp(pet.hunger - 2)),
        energy=clamp(pet.energy + 30),
        sleep_started_at=None,
        sleep_until=None,
    )
    return replace(updated, is_dead=_has_zero_stat(updated))


def decay(
    pet: Pet,
    elapsed_seconds: float,
    interval: float = DEFAULT_DECAY_INTERVAL,
    max_steps: int = MAX_DECAY_STEPS,
    minimum_stat_value: int = 0,
) -> Pet:
    if interval <= 0:
        raise ValueError("interval must be positive")
    if max_steps < 0:
        raise ValueError("max_steps must not be negative")
    if not 0 <= minimum_stat_value <= 100:
        raise ValueError("minimum_stat_value must be between 0 and 100")

    if pet.is_dead:
        return pet

    steps = min(max_steps, max(0, int(elapsed_seconds // interval)))
    if steps == 0:
        if _has_zero_stat(pet):
            return replace(pet, is_dead=True)
        return pet

    updated = replace(
        pet,
        hunger=max(minimum_stat_value, clamp(pet.hunger - 5 * steps)),
        mood=max(minimum_stat_value, clamp(pet.mood - 2 * steps)),
        energy=max(minimum_stat_value, clamp(pet.energy - steps)),
        cleanliness=max(minimum_stat_value, clamp(pet.cleanliness - 3 * steps)),
        updated_at=pet.updated_at + steps * interval,
    )
    return replace(updated, is_dead=_has_zero_stat(updated))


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
