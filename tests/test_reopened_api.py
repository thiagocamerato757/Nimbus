"""Reopened Acknowledgements after a rule change, through HTTP (ADR-0009, amended 2026-11-29)."""

import hashlib
import json
import logging
import sqlite3

from test_api import CurrentClient
from test_rosters import series

from nimbus.api import create_app

REOPENED = "/api/reopened-acknowledgements"


def post(client, path, body):
    response = client.post(path, json=body)
    assert response.status_code in (200, 201), response.text
    return response.json()


# Parent: developer decision (2026-11-29). When a rule change makes a stored
# Acknowledgement stop matching, its Violation reopens. Each one is logged once
# and listed once in the UI until dismissed. Nothing stored is rewritten.
def test_rule_change_reopens_logs_and_lists_once(tmp_path, caplog):
    data = tmp_path / "data"
    with CurrentClient(create_app(data_dir=data)) as client:
        assert client.get(REOPENED).json() == []
        created = series(client)
        base = f"/api/series/{created['id']}"
        rules = {**created["rule_snapshot"]["rule_settings"], "same_character_twice": "allow"}
        post(client, base + "/settings", {"rule_settings": rules})
        game = post(client, base + "/games", {"team_a_side": "blue", "first_pick_team": "A"})
        game = game["games"][0]
        actions = f"{base}/games/{game['id']}/actions"
        turns = created["rule_snapshot"]["draft_order"]["turns"]
        reason = {"category": "other", "note": "Referee"}
        picks = iter(["Ahri", "Ahri", "Annie", "Ahri"])  # A, B mirrors, B, A repeats.
        for turn in turns[:10]:
            body = {"character_id": next(picks) if turn["kind"] == "pick" else None}
            if turn["kind"] == "pick" and body["character_id"] == "Ahri":
                body["override"] = reason  # Only the same-Team repeat breaks a rule.
            response = client.post(actions, json=body)
            assert response.status_code == 201, response.text
        saved = client.get(base).json()["games"][0]
        assert [(v["turn_index"], v["rule"], v["status"]) for v in saved["state"]["violations"]] == [
            (9, "duplicate_character", "acknowledged")
        ]
    # Store the fingerprint the earlier rule computed, which also hashed the
    # mirrored opponent pick, and mark the Workspace as checked by that rule version.
    repeat = saved["actions"][9]
    earlier_rule = {"rule": "duplicate_character", "action": repeat,
                    "causes": [(game["id"], a) for a in saved["actions"][:9]
                               if a["character_id"] == "Ahri"]}
    stored = [{"turn_index": 9, "rule": "duplicate_character", "reason": reason,
               "fingerprint": hashlib.sha256(
                   json.dumps(earlier_rule, sort_keys=True).encode()).hexdigest()}]
    with sqlite3.connect(data / "nimbus.sqlite3") as db:
        db.execute("UPDATE games SET acknowledgements = ? WHERE id = ?",
                   (json.dumps(stored), game["id"]))
        db.execute("UPDATE rules_version SET version = 1")
    with (
        caplog.at_level(logging.WARNING, logger="nimbus.api"),
        CurrentClient(create_app(data_dir=data)) as client,
    ):
        listed = client.get(REOPENED).json()
        violations = client.get(base).json()["games"][0]["state"]["violations"]
        assert listed == [{
            "series_id": created["id"], "series_label": "Our Team vs Visitors",
            "game_id": game["id"], "game_number": 1, "turn_index": 9,
            "rule": "duplicate_character", "reason": reason,
        }]
        assert [(v["turn_index"], v["rule"], v["status"]) for v in violations] == [
            (9, "duplicate_character", "open")
        ]
        assert post(client, REOPENED + "/dismiss", {}) == []
        assert client.get(REOPENED).json() == []
    logged = [r.getMessage() for r in caplog.records if "Reopened" in r.getMessage()]
    assert len(logged) == 1 and game["id"] in logged[0] and "duplicate_character" in logged[0]
    with sqlite3.connect(data / "nimbus.sqlite3") as db:
        assert json.loads(db.execute("SELECT acknowledgements FROM games WHERE id = ?",
                                     (game["id"],)).fetchone()[0]) == stored
    caplog.clear()
    with (
        caplog.at_level(logging.WARNING, logger="nimbus.api"),
        CurrentClient(create_app(data_dir=data)) as client,
    ):
        assert client.get(REOPENED).json() == []
    assert not [r for r in caplog.records if "Reopened" in r.getMessage()]
