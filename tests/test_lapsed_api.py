"""Acknowledgements that no longer apply, after a rules update, through HTTP.

ADR-0009 (amended 2026-11-29): after a rules update the UI summarizes every
stored Acknowledgement that no longer applies, with its cause when known. A
dismissed item stays dismissed until its Violation's fingerprint changes.
"""

import hashlib
import json
import logging
import sqlite3

from test_api import CurrentClient
from test_rosters import series

from nimbus.api import create_app

LAPSED = "/api/lapsed-acknowledgements"


def post(client, path, body):
    response = client.post(path, json=body)
    assert response.status_code in (200, 201), response.text
    return response.json()


def bump(data):
    """Pretend the stored Acknowledgements were last checked by rules version 1."""
    with sqlite3.connect(data / "nimbus.sqlite3") as db:
        db.execute("UPDATE rules_version SET version = 1")


def lapsed_logs(caplog):
    return [r.getMessage() for r in caplog.records if "no longer applies" in r.getMessage()]


# Parents: the developer decisions of 2026-11-29. The list survives a restart
# until dismissed and is never repeated; a dismissed item reappears after a later
# rules update only when its Violation's fingerprint changed.
def test_lapsed_list_survives_restarts_and_remembers_dismissal(tmp_path, caplog):
    data = tmp_path / "data"
    with CurrentClient(create_app(data_dir=data)) as client:
        assert client.get(LAPSED).json() == []
        created = series(client)
        base = f"/api/series/{created['id']}"
        rules = {**created["rule_snapshot"]["rule_settings"], "same_character_twice": "allow"}
        post(client, base + "/settings", {"rule_settings": rules})
        game = post(client, base + "/games",
                    {"team_a_side": "blue", "first_pick_team": "A"})["games"][0]
        actions = f"{base}/games/{game['id']}/actions"
        reason = {"category": "other", "note": "Referee"}
        picks = iter(["Ahri", "Ahri", "Annie", "Ahri"])  # A, B mirrors, B, A repeats.
        for turn in created["rule_snapshot"]["draft_order"]["turns"][:10]:
            body = {"character_id": next(picks) if turn["kind"] == "pick" else None}
            if body["character_id"] == "Ahri":
                body["override"] = reason  # Only the same-Team repeat breaks a rule.
            assert client.post(actions, json=body).status_code == 201
        saved = client.get(base).json()["games"][0]
    # The fingerprint rules version 1 stored: it also hashed the mirrored pick.
    payload = {"rule": "duplicate_character", "action": saved["actions"][9],
               "causes": [(game["id"], a) for a in saved["actions"][:9]
                          if a["character_id"] == "Ahri"]}
    stored = [{"turn_index": 9, "rule": "duplicate_character", "reason": reason,
               "fingerprint": hashlib.sha256(
                   json.dumps(payload, sort_keys=True).encode()).hexdigest()}]
    with sqlite3.connect(data / "nimbus.sqlite3") as db:
        db.execute("UPDATE games SET acknowledgements = ? WHERE id = ?",
                   (json.dumps(stored), game["id"]))
    bump(data)
    with caplog.at_level(logging.WARNING, logger="nimbus.api"):
        with CurrentClient(create_app(data_dir=data)) as client:
            (item,) = client.get(LAPSED).json()
            violations = client.get(base).json()["games"][0]["state"]["violations"]
        assert {k: item[k] for k in ("series_id", "game_id", "game_number", "replay",
                                     "turn_index", "rule", "reason", "cause")} == {
            "series_id": created["id"], "game_id": game["id"], "game_number": 1,
            "replay": False, "turn_index": 9, "rule": "duplicate_character",
            "reason": reason, "cause": "rules_update",
        }
        assert [(v["turn_index"], v["status"]) for v in violations] == [(9, "open")]
        # Another rules update before dismissal: still listed once, logged once.
        bump(data)
        with CurrentClient(create_app(data_dir=data)) as client:
            assert client.get(LAPSED).json() == [item]
            assert post(client, LAPSED + "/dismiss", {}) == []
    logged = lapsed_logs(caplog)
    assert len(logged) == 1 and game["id"] in logged[0] and "rules update" in logged[0]
    # Dismissed, then another rules update with no change: it stays dismissed.
    bump(data)
    with CurrentClient(create_app(data_dir=data)) as client:
        assert client.get(LAPSED).json() == []
        # Change the Violation's causes: an earlier ban of the same Character.
        post(client, f"{actions}/0/correct", {"character_id": "Ahri"})
    bump(data)
    with CurrentClient(create_app(data_dir=data)) as client:
        (again,) = client.get(LAPSED).json()
    assert (again["turn_index"], again["rule"]) == (9, "duplicate_character")
    assert again["violation_fingerprint"] != item["violation_fingerprint"]
    with sqlite3.connect(data / "nimbus.sqlite3") as db:
        assert json.loads(db.execute("SELECT acknowledgements FROM games WHERE id = ?",
                                     (game["id"],)).fetchone()[0]) == stored


# Parent: the round-five finding, reproduced (2026-11-29). An Acknowledgement the
# analyst's own correction made inapplicable is listed with the cause "correction",
# not as a rules update.
def test_correction_caused_lapse_names_the_correction(tmp_path, caplog):
    data = tmp_path / "data"
    with CurrentClient(create_app(data_dir=data)) as client:
        created = series(client, disabled_characters=["Ahri", "Annie"])
        base = f"/api/series/{created['id']}"
        game = post(client, base + "/games",
                    {"team_a_side": "blue", "first_pick_team": "A"})["games"][0]
        actions = f"{base}/games/{game['id']}/actions"
        for turn in created["rule_snapshot"]["draft_order"]["turns"]:
            if turn["kind"] == "pick":
                break
            assert client.post(actions, json={"character_id": None}).status_code == 201
        pick = client.post(actions, json={"character_id": "Ahri",
                                          "override": {"category": "official_ruling"}})
        assert pick.status_code == 201, pick.text
        turn = pick.json()["games"][0]["actions"][-1]["turn_index"]
        post(client, f"{actions}/{turn}/correct", {"character_id": "Annie"})
    bump(data)
    with (
        caplog.at_level(logging.WARNING, logger="nimbus.api"),
        CurrentClient(create_app(data_dir=data)) as client,
    ):
        (item,) = client.get(LAPSED).json()
    assert (item["turn_index"], item["rule"], item["cause"]) == (
        turn, "disabled_character", "correction"
    )
    assert "correction" in lapsed_logs(caplog)[0]
