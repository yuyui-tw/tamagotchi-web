import pytest

from app.pet import (
    SLEEP_DURATION_SECONDS,
    Pet,
    PetIsSleepingError,
    apply_action,
    decay,
    get_status,
)


def test_apply_action_changes_stats_clamps_and_preserves_updated_at() -> None:
    pet = Pet(hunger=90, mood=95, energy=20, cleanliness=1, updated_at=100)

    updated = apply_action(pet, "feed")

    assert updated.hunger == 100
    assert updated.mood == 100
    assert updated.cleanliness == 0
    assert updated.updated_at == pet.updated_at
    assert pet.hunger == 90


def test_decay_uses_hour_intervals_and_preserves_partial_interval() -> None:
    pet = Pet(
        hunger=100,
        mood=70,
        energy=80,
        cleanliness=80,
        updated_at=100,
    )

    updated = decay(pet, 5400, interval=3600)

    assert updated.hunger == 95
    assert updated.mood == 68
    assert updated.energy == 79
    assert updated.cleanliness == 77
    assert updated.updated_at == 3700


def test_decay_uses_30_second_intervals_and_keeps_remainder() -> None:
    pet = Pet(updated_at=100)

    updated = decay(pet, 65, interval=30)

    assert updated.hunger == 90
    assert updated.mood == 96
    assert updated.energy == 98
    assert updated.cleanliness == 94
    assert updated.updated_at == 160
    assert updated.updated_at - pet.updated_at == 60
    assert 65 - (updated.updated_at - pet.updated_at) == 5


def test_fast_test_interval_reaches_death_within_30_seconds() -> None:
    pet = Pet()

    for _ in range(25):
        pet = decay(pet, 1, interval=0.5)

    assert pet.is_dead
    assert any(
        getattr(pet, stat) == 0
        for stat in ("hunger", "mood", "energy", "cleanliness")
    )
    assert pet.updated_at == 10


@pytest.mark.parametrize("action", ["feed", "play", "sleep", "clean"])
def test_action_with_full_primary_stat_returns_original_pet(action: str) -> None:
    pet = Pet()

    assert apply_action(pet, action) is pet


@pytest.mark.parametrize(
    ("action", "expected"),
    [
        ("feed", (75, 55, 50, 48)),
        ("play", (45, 65, 40, 50)),
        ("clean", (50, 52, 50, 80)),
    ],
)
def test_actions_apply_their_stat_changes(
    action: str, expected: tuple[int, int, int, int]
) -> None:
    updated = apply_action(
        Pet(hunger=50, mood=50, energy=50, cleanliness=50),
        action,
    )

    assert (
        updated.hunger,
        updated.mood,
        updated.energy,
        updated.cleanliness,
    ) == expected


def test_sleep_starts_a_timed_sleep_without_immediate_stat_changes() -> None:
    pet = Pet(
        hunger=50,
        mood=50,
        energy=50,
        cleanliness=50,
        updated_at=100,
    )

    updated = apply_action(pet, "sleep", now=100)

    assert updated.sleep_started_at == 100
    assert updated.sleep_until == 100 + SLEEP_DURATION_SECONDS
    assert updated.updated_at == pet.updated_at
    assert (
        updated.hunger,
        updated.mood,
        updated.energy,
        updated.cleanliness,
    ) == (50, 50, 50, 50)


def test_sleeping_pet_rejects_other_actions() -> None:
    pet = Pet(sleep_started_at=100, sleep_until=140)

    with pytest.raises(PetIsSleepingError):
        apply_action(pet, "feed")


def test_unknown_action_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown action: dance"):
        apply_action(Pet(), "dance")


@pytest.mark.parametrize("stat", ["energy", "mood"])
def test_zero_energy_or_mood_causes_death(stat: str) -> None:
    pet = Pet(**{stat: 1})

    updated = decay(pet, 30)

    assert updated.is_dead


def test_any_stat_reaching_zero_causes_death() -> None:
    for stat in ("hunger", "mood", "energy", "cleanliness"):
        updated = decay(Pet(**{stat: 1}), 30)

        assert updated.is_dead


def test_zero_hunger_is_critical_and_dead() -> None:
    updated = decay(Pet(hunger=1), 30)

    assert updated.hunger == 0
    assert get_status(updated) == "critical"
    assert updated.is_dead


def test_action_that_reduces_cleanliness_to_zero_causes_death() -> None:
    updated = apply_action(Pet(hunger=50, cleanliness=1), "feed")

    assert updated.cleanliness == 0
    assert updated.is_dead


def test_playing_until_energy_reaches_zero_causes_death() -> None:
    updated = apply_action(Pet(energy=5, mood=50), "play")

    assert updated.energy == 0
    assert updated.is_dead


@pytest.mark.parametrize(
    ("pet", "expected_status"),
    [
        (Pet(hunger=0, energy=0), "critical"),
        (Pet(hunger=29), "hungry"),
        (Pet(energy=29), "sleepy"),
        (Pet(cleanliness=29), "dirty"),
        (Pet(mood=29), "sad"),
        (Pet(), "happy"),
        (Pet(hunger=70, mood=70, energy=70, cleanliness=70), "happy"),
        (Pet(hunger=69), "normal"),
    ],
)
def test_get_status_returns_expected_status(pet: Pet, expected_status: str) -> None:
    assert get_status(pet) == expected_status
