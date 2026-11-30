"""BS-015: Workspace and Series Disabled Lists through HTTP."""

from pathlib import Path

import pytest
from test_player_pools_api import (
    save_pool,
    set_lineup,
    start_pool_game,
)
from test_rosters import series

from nimbus.profiles import DEFAULT_PROFILE_DIR

pytest_plugins = ["test_player_pools_api"]


# Parent: BS-015 (Workspace edits leave existing Series unchanged), #16 AC.
# Given a Workspace list, creating a Series copies it; editing either list later
# leaves the other unchanged, and the Series list persists across reads.
def test_bs015_workspace_list_is_copied_and_series_is_editable(pool_workspace):
    client, _created, profile, _person, ids = pool_workspace
    endpoint = f"/api/workspace/disabled/{profile['id']}"
    assert client.post(endpoint, json={"character_ids": [ids[0]]}).status_code == 200
    first = series(client, profile_id=profile["id"])
    assert first["rule_snapshot"]["disabled_characters"] == [ids[0]]
    assert client.post(endpoint, json={"character_ids": [ids[1]]}).status_code == 200
    assert client.get(f"/api/series/{first['id']}").json()["rule_snapshot"]["disabled_characters"] == [ids[0]]
    second = series(client, profile_id=profile["id"])
    assert second["rule_snapshot"]["disabled_characters"] == [ids[1]]
    edited = client.post(f"/api/series/{first['id']}/settings", json={"disabled_characters": []})
    assert edited.status_code == 200, edited.text
    assert edited.json()["rule_snapshot"]["disabled_characters"] == []
    assert client.get(endpoint).json() == [ids[1]]


# Parent: BS-015 (Disabled pool exclusion and Game Rule Override).
# Given a Disabled Character in a Declared Pool, the API omits it from Remaining
# and Available Now and rejects its entry until an Override reason is supplied.
def test_bs015_disabled_pool_and_entry_override(pool_workspace):
    client, created, profile, person, ids = pool_workspace
    save_pool(client, created, person, ids[:2])
    assert client.post(f"/api/series/{created['id']}/settings",
                       json={"disabled_characters": [ids[0]]}).status_code == 200
    game = start_pool_game(client, created, profile)
    game = set_lineup(client, created, game, person)
    assert game["player_pools"][person["id"]] == {
        "remaining": [ids[1]], "available_now": [ids[1]]
    }
    base = f"/api/series/{created['id']}/games/{game['id']}/actions"
    for turn in created["rule_snapshot"]["draft_order"]["turns"]:
        if turn["kind"] == "pick":
            break
        assert client.post(base, json={"character_id": None}).status_code == 201
    rejected = client.post(base, json={"character_id": ids[0]})
    assert rejected.status_code == 409
    assert rejected.json()["detail"]["code"] == "disabled_character"
    accepted = client.post(base, json={"character_id": ids[0],
                                      "override": {"category": "official_ruling"}})
    assert accepted.status_code == 201, accepted.text
    assert accepted.json()["games"][-1]["state"]["violations"][0]["status"] == "acknowledged"


# Parent: BS-015 (Retired Character not offered; historical records retain it), ADR-0014.
# Given a recorded Character, retiring it in the live catalog removes entry
# availability while preserving the recorded action and current catalog name.
def test_bs015_catalog_retirement_is_live_and_preserves_history(tmp_path):
    import shutil

    import yaml
    from test_api import CurrentClient

    from nimbus.api import create_app
    from nimbus.profiles import DEFAULT_PROFILE_DIR

    directory = tmp_path / "profiles"
    shutil.copytree(DEFAULT_PROFILE_DIR, directory)
    catalog_path = directory / "league-of-legends.catalog.yaml"
    with CurrentClient(create_app(data_dir=tmp_path / "data", profile_dir=directory)) as client:
        created = series(client)
        profile = client.get("/api/profiles").json()[0]
        game = start_pool_game(client, created, profile)
        base = f"/api/series/{created['id']}/games/{game['id']}/actions"
        assert client.post(base, json={"character_id": "Ahri"}).status_code == 201
        catalog = yaml.safe_load(catalog_path.read_text())
        next(c for c in catalog["characters"] if c["id"] == "Ahri")["retired"] = True
        catalog_path.write_text(yaml.safe_dump(catalog))
        fetched = client.get(f"/api/series/{created['id']}").json()["games"][-1]
        assert fetched["actions"][0]["character_id"] == "Ahri"
        assert "Ahri" not in fetched["state"]["available"]["A"]
        assert next(c for c in client.get("/api/profiles").json()[0]["catalog"] if c["id"] == "Ahri")["retired"]
        result = client.post(base, json={"character_id": "Ahri", "override": {"category": "official_ruling"}})
        assert result.status_code == 422
        assert result.json()["detail"]["code"] == "unknown_character"


# Parent: #16 AC ("The Disabled List is set at Series creation and can be edited
# afterwards") and BS-015 (editing the Workspace list leaves Series unchanged).
# A Series' own list is sent at creation; the Workspace list only pre-fills it.
def test_bs015_series_list_is_set_at_creation_without_changing_workspace(pool_workspace):
    client, _created, profile, _person, ids = pool_workspace
    endpoint = f"/api/workspace/disabled/{profile['id']}"
    assert client.post(endpoint, json={"character_ids": [ids[0]]}).status_code == 200
    own = series(client, profile_id=profile["id"], disabled_characters=[ids[1], ids[2]])
    assert own["rule_snapshot"]["disabled_characters"] == [ids[1], ids[2]]
    assert client.get(endpoint).json() == [ids[0]]
    emptied = series(client, profile_id=profile["id"], disabled_characters=[])
    assert emptied["rule_snapshot"]["disabled_characters"] == []
    prefilled = series(client, profile_id=profile["id"])
    assert prefilled["rule_snapshot"]["disabled_characters"] == [ids[0]]
    unknown = client.post("/api/series", json={
        "profile_id": profile["id"], "team_a": "A", "team_b": "B",
        "disabled_characters": ["not-a-character"],
    })
    assert unknown.status_code == 422
    assert unknown.json()["detail"]["code"] == "unknown_character"


# Parent: PR #38 review (2026-11-28): Series settings, with its impact preview,
# is the only path that edits a Series' Disabled List; the direct endpoints are gone.
def test_series_disabled_list_has_no_direct_endpoints(pool_workspace):
    client, created, _profile, _person, ids = pool_workspace
    path = f"/api/series/{created['id']}/disabled"
    assert client.get(path).status_code in {404, 405}
    assert client.post(path, json={"character_ids": [ids[0]]}).status_code in {404, 405}
    assert client.get(f"/api/series/{created['id']}").json()["rule_snapshot"][
        "disabled_characters"
    ] == []


# Parent: PR #38 review decision (2026-11-28): banning a Disabled Character
# follows banning_locked through HTTP; picking it still needs an Override.
def test_disabled_ban_follows_banning_locked_through_http(pool_workspace):
    client, created, profile, _person, ids = pool_workspace
    base = f"/api/series/{created['id']}"
    rules = {**created["rule_snapshot"]["rule_settings"], "banning_locked": "allow"}
    assert client.post(base + "/settings", json={
        "disabled_characters": [ids[0]], "rule_settings": rules,
    }).status_code == 200
    game = start_pool_game(client, created, profile)
    banned = client.post(f"{base}/games/{game['id']}/actions", json={"character_id": ids[0]})
    assert banned.status_code == 201, banned.text
    state = banned.json()["games"][-1]["state"]
    assert state["violations"] == [] and state["notices"] == []
    assert state["disabled_characters"] == [ids[0]]


# Parent: developer decision (2026-11-28, PR #39 review): with mirroring allowed,
# banning a Character the opponent cannot use in this Game (here, already banned)
# is a wasted ban under the profile's "reject": rejected, then overridable.
def test_repeated_ban_under_mirroring_is_a_wasted_ban_through_http(pool_workspace):
    client, created, profile, _person, ids = pool_workspace
    base = f"/api/series/{created['id']}"
    rules = {**created["rule_snapshot"]["rule_settings"], "same_character_twice": "allow"}
    assert rules["banning_locked"] == "reject"
    assert client.post(base + "/settings", json={"rule_settings": rules}).status_code == 200
    game = start_pool_game(client, created, profile)
    actions = f"{base}/games/{game['id']}/actions"
    assert client.post(actions, json={"character_id": ids[0]}).status_code == 201
    repeated = client.post(actions, json={"character_id": ids[0]})
    assert repeated.status_code == 409
    assert repeated.json()["detail"]["code"] == "wasted_ban"
    accepted = client.post(actions, json={"character_id": ids[0],
                                          "override": {"category": "official_ruling"}})
    assert accepted.status_code == 201, accepted.text
    assert [(v["turn_index"], v["rule"], v["status"])
            for v in accepted.json()["games"][-1]["state"]["violations"]] == [
        (1, "wasted_ban", "acknowledged")
    ]


# Parent: BS-015 and the PR #38 review decision: a Retired Character leaves
# Remaining; a deliberate correction can still record it.
def test_retired_character_leaves_remaining_and_correction_can_pick_it(tmp_path):
    import shutil

    import yaml
    from test_api import CurrentClient
    from test_rosters import player

    from nimbus.api import create_app
    from nimbus.profiles import DEFAULT_PROFILE_DIR

    directory = tmp_path / "profiles"
    shutil.copytree(DEFAULT_PROFILE_DIR, directory)
    catalog_path = directory / "league-of-legends.catalog.yaml"
    with CurrentClient(create_app(data_dir=tmp_path / "data", profile_dir=directory)) as client:
        created = series(client)
        profile = client.get("/api/profiles").json()[0]
        person = player(client, created["teams"][0]["roster_id"], name="Mid", role="mid")
        save_pool(client, created, person, ["Ahri", "Annie"])
        game = set_lineup(client, created, start_pool_game(client, created, profile), person)
        base = f"/api/series/{created['id']}/games/{game['id']}/actions"
        assert client.post(base, json={"character_id": "Zed"}).status_code == 201
        catalog = yaml.safe_load(catalog_path.read_text())
        next(c for c in catalog["characters"] if c["id"] == "Ahri")["retired"] = True
        catalog_path.write_text(yaml.safe_dump(catalog))
        fetched = client.get(f"/api/series/{created['id']}").json()["games"][-1]
        assert fetched["player_pools"][person["id"]] == {
            "remaining": ["Annie"], "available_now": ["Annie"]
        }
        assert fetched["state"]["retired_characters"] == ["Ahri"]
        corrected = client.post(base + "/0/correct", json={"character_id": "Ahri"})
        assert corrected.status_code == 200, corrected.text
        assert corrected.json()["games"][-1]["actions"][0]["character_id"] == "Ahri"


# Parent: developer decision (2026-11-28, PR #39 round two) and ADR-0032: the
# schema 12 migration turns stored disabled_character Acknowledgements on bans
# (as PR #38 saved them) into wasted_ban Acknowledgements after a verified
# backup, keeping the reason and recording the provenance; it logs each one.
def test_schema11_migration_keeps_disabled_ban_acknowledged(tmp_path, caplog):
    import hashlib
    import json
    import logging
    import sqlite3

    from test_api import CurrentClient

    from nimbus.api import create_app

    data = tmp_path / "data"
    with CurrentClient(create_app(data_dir=data)) as client:
        created = series(client, disabled_characters=["Ahri"])
        base = f"/api/series/{created['id']}"
        game = client.post(base + "/games",
                           json={"team_a_side": "blue", "first_pick_team": "A"}).json()["games"][0]
        reason = {"category": "other", "note": "League allowed it"}
        saved = client.post(f"{base}/games/{game['id']}/actions",
                            json={"character_id": "Ahri", "override": reason})
        assert saved.status_code == 201, saved.text
        ban = saved.json()["games"][0]["actions"][0]
    legacy = {"rule": "disabled_character", "action": ban,
              "causes": [("disabled_character", "Ahri")]}
    matching = hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest()
    # Kept: a fingerprint for another action on that turn (since corrected), and a
    # turn with no Draft Action. Both are logged, never deleted (2026-11-29).
    stale = {**legacy, "action": {**ban, "character_id": "Annie"}}
    kept = [
        {"turn_index": 0, "rule": "disabled_character", "reason": reason,
         "fingerprint": hashlib.sha256(json.dumps(stale, sort_keys=True).encode()).hexdigest()},
        {"turn_index": 7, "rule": "disabled_character", "reason": reason,
         "fingerprint": matching},
    ]
    stored = [
        {"turn_index": 0, "rule": "disabled_character", "reason": reason,
         "fingerprint": matching},
        *kept,
    ]
    with sqlite3.connect(data / "nimbus.sqlite3") as db:
        db.execute("UPDATE games SET acknowledgements = ? WHERE id = ?",
                   (json.dumps(stored), game["id"]))
        db.execute("PRAGMA user_version = 11")
    with (
        caplog.at_level(logging.WARNING, logger="nimbus.store"),
        CurrentClient(create_app(data_dir=data)) as client,
    ):
        violations = client.get(base).json()["games"][0]["state"]["violations"]
        backups = client.get("/api/backups").json()
    assert violations == [{
        "turn_index": 0, "rule": "wasted_ban", "status": "acknowledged", "reason": reason,
        "migrated_from": "disabled_character",
    }]
    assert len(backups) == 1 and backups[0]["verified"]
    logged = [r.getMessage() for r in caplog.records if "disabled_character" in r.getMessage()]
    assert len(logged) == 3 and all(game["id"] in message for message in logged)
    assert [m.split(" Acknowledgement")[0] for m in logged] == [
        "Migrated disabled_character", "Kept disabled_character", "Kept disabled_character"
    ]
    assert "does not match" in logged[1] and "no Draft Action" in logged[2]
    with sqlite3.connect(data / "nimbus.sqlite3") as db:
        assert db.execute("PRAGMA user_version").fetchone() == (14,)
        saved = json.loads(db.execute("SELECT acknowledgements FROM games WHERE id = ?",
                                      (game["id"],)).fetchone()[0])
    assert saved[1:] == kept
    assert saved[0]["rule"] == "wasted_ban" and saved[0]["migrated_from"] == "disabled_character"
    caplog.clear()
    with (
        caplog.at_level(logging.WARNING, logger="nimbus.store"),
        CurrentClient(create_app(data_dir=data)) as client,
    ):
        assert client.get(base).json()["games"][0]["state"]["violations"] == violations
    assert not [r for r in caplog.records if "disabled_character" in r.getMessage()]


# Parent: BS-009/BS-010 and the developer decisions of 2026-11-28/29 through HTTP.
# Under "reject" for duplicates, a repeated Disabled ban carries duplicate_character
# and wasted_ban; each is acknowledged separately. Correcting the first occurrence
# removes the duplicate and keeps the Disabled-caused wasted ban acknowledged.
def test_repeated_disabled_ban_violations_are_independent_through_http(pool_workspace):
    client, created, profile, _person, ids = pool_workspace
    disabled, other = ids[0], ids[1]
    base = f"/api/series/{created['id']}"
    assert created["rule_snapshot"]["rule_settings"]["same_character_twice"] == "reject"
    assert client.post(base + "/settings",
                       json={"disabled_characters": [disabled]}).status_code == 200
    game = start_pool_game(client, created, profile)
    actions = f"{base}/games/{game['id']}/actions"
    override = {"category": "official_ruling"}
    first = client.post(actions, json={"character_id": disabled, "override": override})
    assert first.status_code == 201, first.text
    assert client.post(actions, json={"character_id": other}).status_code == 201
    repeated = client.post(actions + "/1/correct", json={"character_id": disabled})
    assert repeated.status_code == 200, repeated.text

    def at_turn_one(response):
        return {v["rule"]: v["status"]
                for v in response.json()["games"][-1]["state"]["violations"]
                if v["turn_index"] == 1}

    assert at_turn_one(repeated) == {"duplicate_character": "open", "wasted_ban": "open"}
    wasted = client.post(actions + "/1/acknowledge",
                         json={"rule": "wasted_ban", "reason": override})
    assert wasted.status_code == 200, wasted.text
    assert at_turn_one(wasted) == {"duplicate_character": "open", "wasted_ban": "acknowledged"}
    duplicate = client.post(actions + "/1/acknowledge",
                            json={"rule": "duplicate_character", "reason": override})
    assert at_turn_one(duplicate) == {
        "duplicate_character": "acknowledged", "wasted_ban": "acknowledged"
    }
    corrected = client.post(actions + "/0/correct", json={"character_id": other})
    assert corrected.status_code == 200, corrected.text
    assert at_turn_one(corrected) == {"wasted_ban": "acknowledged"}


# Parent: BS-011 (a Replay copies Acknowledgements with their provenance) and the
# developer decision (2026-11-29, provenance is a chain): a Replay of a Voided Game
# whose Disabled-ban Acknowledgement was migrated carries migrated_from alongside
# carried_from, through HTTP.
@pytest.mark.parametrize("profile_dir,profile_id", [
    (DEFAULT_PROFILE_DIR, "league-of-legends"),
    (Path(__file__).parent / "fixtures" / "profiles", "synthetic-deadlock"),
])
def test_bs011_replay_carries_migrated_provenance_through_http(tmp_path, profile_dir, profile_id):
    import hashlib
    import json
    import sqlite3

    from test_api import CurrentClient

    from nimbus.api import create_app

    data = tmp_path / "data"
    reason = {"category": "official_ruling", "note": None}
    with CurrentClient(create_app(data_dir=data, profile_dir=profile_dir)) as client:
        profile = next(p for p in client.get("/api/profiles").json() if p["id"] == profile_id)
        disabled = next(c["id"] for c in profile["catalog"] if not c["retired"])
        created = series(client, profile_id=profile_id, disabled_characters=[disabled])
        base = f"/api/series/{created['id']}"
        game = client.post(base + "/games", json={
            "team_a_side": profile["sides"][0], "first_pick_team": "A",
        }).json()["games"][0]
        saved = client.post(f"{base}/games/{game['id']}/actions",
                            json={"character_id": disabled, "override": reason})
        assert saved.status_code == 201, saved.text
        ban = saved.json()["games"][0]["actions"][0]
        assert client.post(f"{base}/games/{game['id']}/void", json={}).status_code == 200
    legacy = {"rule": "disabled_character", "action": ban,
              "causes": [("disabled_character", disabled)]}
    stored = [{"turn_index": 0, "rule": "disabled_character", "reason": reason,
               "fingerprint": hashlib.sha256(
                   json.dumps(legacy, sort_keys=True).encode()).hexdigest()}]
    with sqlite3.connect(data / "nimbus.sqlite3") as db:
        db.execute("UPDATE games SET acknowledgements = ? WHERE id = ?",
                   (json.dumps(stored), game["id"]))
        db.execute("DROP TABLE IF EXISTS rules_version")
        db.execute("PRAGMA user_version = 11")
    with CurrentClient(create_app(data_dir=data, profile_dir=profile_dir)) as client:
        replayed = client.post(f"{base}/games/{game['id']}/replay",
                               json={"draft_choice": "copy_draft"})
        assert replayed.status_code == 201, replayed.text
        replay = replayed.json()["games"][-1]
        assert client.get("/api/lapsed-acknowledgements").json() == []
    assert replay["replay_of"] == game["id"]
    assert replay["state"]["violations"] == [{
        "turn_index": 0, "rule": "wasted_ban", "status": "acknowledged", "reason": reason,
        "migrated_from": "disabled_character",
        "carried_from": [{"game_id": game["id"], "game_number": 1,
                          "fingerprint": replay["acknowledgements"][0]["carried_from"][0][
                              "fingerprint"]}],
    }]
