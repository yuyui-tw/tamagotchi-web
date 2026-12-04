from dataclasses import asdict
from pathlib import Path

from flask import Blueprint, Response, current_app, jsonify, render_template, request

from app.pet import (
    ACTION_MAIN_STATS,
    SLEEP_DURATION_SECONDS,
    STAT_NAMES,
    Pet,
    PetIsDeadError,
    PetIsSleepingError,
    apply_action,
    get_status,
)
from app.storage import load_pet, restart_pet, save_pet

bp = Blueprint("main", __name__)

ACTION_MESSAGES: dict[str, tuple[str, str, str]] = {
    "feed": ("餵食了", "飽食度", "已經吃飽了。"),
    "play": ("玩耍了", "心情", "心情已經很好了。"),
    "sleep": ("休息了", "體力", "體力已經充足了。"),
    "clean": ("清潔完成", "清潔度", "已經很乾淨了。"),
}


def _database_path() -> Path:
    return Path(current_app.config["DATABASE"])


def _load_pet() -> Pet:
    return load_pet(
        _database_path(),
        interval=current_app.config["DECAY_INTERVAL_SECONDS"],
    )


def _pet_payload(pet: Pet) -> dict[str, object]:
    payload = asdict(pet)
    payload.pop("decay_checked_at")
    payload.pop("decay_remainder_seconds")
    payload.pop("sleep_started_at")
    payload.pop("sleep_until")
    payload["status"] = get_status(pet)
    payload["sleeping"] = pet.sleep_until is not None
    checked_at = (
        pet.updated_at
        if pet.decay_checked_at is None
        else pet.decay_checked_at
    )
    payload["sleep_remaining_seconds"] = (
        max(0.0, pet.sleep_until - checked_at)
        if pet.sleep_until is not None
        else 0.0
    )
    return payload


@bp.get("/")
def index() -> str:
    return render_template("index.html")


@bp.get("/api/pet")
def get_pet() -> Response:
    pet = _load_pet()
    return jsonify(_pet_payload(pet))


@bp.post("/api/pet/restart")
def restart_game() -> Response:
    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        return jsonify(error="請提供有效的姓名。"), 400

    name = payload.get("name", "小雞")
    if not isinstance(name, str):
        return jsonify(error="姓名必須是文字。"), 400
    name = name.strip()
    if not name or len(name) > 20:
        return jsonify(error="姓名請輸入 1 到 20 個字。"), 400

    pet = restart_pet(_database_path(), name=name)
    return jsonify(
        {
            **_pet_payload(pet),
            "message": f"重新開始了！{pet.name}又精神飽滿了。",
        }
    )


@bp.post("/api/pet/action")
def perform_action() -> Response | tuple[Response, int]:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("action"), str):
        return jsonify(error="請提供有效的 action。"), 400

    pet = _load_pet()
    before = pet
    try:
        pet = apply_action(
            pet,
            payload["action"],
            now=(
                pet.updated_at
                if pet.decay_checked_at is None
                else pet.decay_checked_at
            ),
        )
    except PetIsDeadError as error:
        return jsonify(error=str(error)), 409
    except PetIsSleepingError as error:
        return jsonify(error=str(error)), 409
    except ValueError:
        return jsonify(error="不支援此操作。"), 400

    delta = {
        name: getattr(pet, name) - getattr(before, name)
        for name in STAT_NAMES
    }
    effective = any(delta.values())
    action_label, stat_label, no_effect_message = ACTION_MESSAGES[payload["action"]]

    if pet != before:
        save_pet(pet, _database_path())

    if effective:
        amount = delta[ACTION_MAIN_STATS[payload["action"]]]
        message = f"{action_label}，{stat_label} {amount:+d}"
    elif payload["action"] == "sleep" and pet.sleep_until is not None:
        message = f"開始睡覺，{SLEEP_DURATION_SECONDS} 秒後醒來。"
    else:
        message = no_effect_message

    return jsonify(
        {
            **_pet_payload(pet),
            "delta": delta,
            "effective": effective,
            "message": message,
        }
    )
