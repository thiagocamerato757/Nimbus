"""Wasted bans at the pure engine seam, on both Title profiles.

Developer decision (2026-11-28, PR #39 review): banning a Character already
unavailable to the opponent in this Game (already banned, already picked,
Fearless-locked or Disabled) is a wasted ban and follows ``banning_locked``:
"reject" is an overridable Game Rule, "warn" a notice without a Violation,
"allow" silent (ADR-0016). The "allow" duplicate setting stays about picks.
"""

import pytest

from nimbus.engine import derive_state, record_entry, validate_action
from nimbus.models import Fearless, Game, OverrideReason, Turn

CAUSES = ["already_banned", "opponent_picked", "fearless_locked", "disabled"]


def _settings(profile, banning_locked, **update):
    settings = profile.snapshot()
    turns = settings.draft_order.turns
    first_pick = next(i for i, t in enumerate(turns) if t.kind == "pick")
    if not any(t.kind == "ban" for t in turns[first_pick:]):
        # The synthetic order bans only before picks; give it a later ban pair
        # so a ban can follow a pick (the engine is order-agnostic, ADR-0001).
        late = (Turn(position="second", kind="ban"), Turn(position="first", kind="ban"))
        order = settings.draft_order.model_copy(
            update={"turns": turns[: first_pick + 2] + late + turns[first_pick + 2 :]}
        )
        settings = settings.model_copy(update={"draft_order": order})
    return settings.model_copy(
        update={
            "rule_settings": profile.rule_settings.model_copy(
                update={"banning_locked": banning_locked, "same_character_twice": "allow"}
            ),
            **update,
        }
    )


@pytest.mark.parametrize("banning_locked", ["allow", "warn", "reject"])
@pytest.mark.parametrize("cause", CAUSES)
def test_ban_of_a_character_unavailable_to_the_opponent_follows_banning_locked(
    profile, assignments, character_ids, owned_turn, drafted, next_entry, cause, banning_locked
):
    character = character_ids[0]
    update = {"disabled_characters": (character,)} if cause == "disabled" else {}
    settings = _settings(profile, banning_locked, **update)
    games: list[Game] = []
    if cause == "fearless_locked":
        games = [drafted(settings, [], 1, {owned_turn(settings, "pick", "B"): character})]
    earlier = {
        "already_banned": {owned_turn(settings, "ban", "B"): character},
        "opponent_picked": {owned_turn(settings, "pick", "B"): character},
    }.get(cause, {})
    ban_turn = owned_turn(settings, "ban", "A", after=max(earlier, default=-1))
    number = len(games) + 1
    game = drafted(settings, games, number, earlier, upto=ban_turn) if ban_turn else Game(
        id=f"game-{number}", number=number, assignments=assignments
    )
    ban = next_entry(settings, game, character)
    assert (ban.turn_index, ban.team_id, ban.kind) == (ban_turn, "A", "ban")
    games = [*games, game]
    expected = "wasted_ban" if banning_locked == "reject" else None
    assert validate_action(settings, profile.catalog, games, game, ban) == expected
    override = OverrideReason(category="official_ruling") if expected else None
    recorded = record_entry(settings, profile.catalog, games, game, ban, override)
    state = derive_state(settings, profile.catalog, [*games[:-1], recorded], recorded)
    assert [(v.turn_index, v.rule, v.status) for v in state.violations] == (
        [(ban_turn, "wasted_ban", "acknowledged")] if expected else []
    )
    assert [(n.turn_index, n.rule) for n in state.notices] == (
        [(ban_turn, "wasted_ban")] if banning_locked == "warn" else []
    )


# Under mirroring, a Character the banning Team picked is still available to the
# opponent, so banning it denies the opponent and is not wasted.
def test_banning_own_pick_under_mirroring_is_not_wasted(
    profile, character_ids, owned_turn, drafted, next_entry
):
    settings = _settings(profile, "reject")
    character = character_ids[0]
    pick = owned_turn(settings, "pick", "A")
    ban_turn = owned_turn(settings, "ban", "A", after=pick)
    game = drafted(settings, [], 1, {pick: character}, upto=ban_turn)
    ban = next_entry(settings, game, character)
    assert (ban.team_id, ban.kind) == ("A", "ban")
    assert validate_action(settings, profile.catalog, [game], game, ban) is None


# Developer decision (2026-11-28, PR #39 round two): independent rules give
# independent Violations. Under "reject" for the same Character twice, a repeated
# ban carries the duplicate Violation (ADR-0009 amendment) and, when another
# cause applies (Fearless Lock or Disabled List), also a wasted ban. Each is
# acknowledged separately. A repeat with no other cause is only a duplicate.
@pytest.mark.parametrize("other_cause", [None, "fearless_locked", "disabled"])
def test_repeated_ban_without_mirroring_gets_independent_violations(
    profile, character_ids, owned_turn, drafted, next_entry, other_cause
):
    from nimbus.engine import acknowledge_violation

    character = character_ids[0]
    settings = profile.snapshot().model_copy(
        update={"disabled_characters": (character,) if other_cause == "disabled" else ()}
    )
    assert settings.rule_settings.same_character_twice == "reject"
    assert settings.rule_settings.banning_locked == "reject"
    games: list[Game] = []
    if other_cause == "fearless_locked":
        games = [drafted(settings, [], 1, {owned_turn(settings, "pick", "B"): character})]
    number = len(games) + 1
    first = owned_turn(settings, "ban", "B")
    repeat = owned_turn(settings, "ban", "A", after=first)
    before_first = drafted(settings, games, number, {0: None}, upto=first) if first else Game(
        id=f"game-{number}", number=number, assignments=games[0].assignments if games else ()
    )
    game = before_first.model_copy(
        update={"actions": before_first.actions + (next_entry(settings, before_first, character),)}
    )
    while len(game.actions) < repeat:
        game = game.model_copy(
            update={"actions": game.actions + (next_entry(settings, game, None),)}
        )
    game = game.model_copy(update={"actions": game.actions + (next_entry(settings, game, character),)})
    expected = ["duplicate_character"] + (["wasted_ban"] if other_cause else [])
    state = derive_state(settings, profile.catalog, [*games, game], game)
    at_repeat = [(v.rule, v.status) for v in state.violations if v.turn_index == repeat]
    assert sorted(at_repeat) == sorted((rule, "open") for rule in expected)
    override = OverrideReason(category="official_ruling")
    for index, rule in enumerate(expected):
        game = acknowledge_violation(
            settings, profile.catalog, [*games, game], game, repeat, rule, override
        )
        state = derive_state(settings, profile.catalog, [*games, game], game)
        statuses = {v.rule: v.status for v in state.violations if v.turn_index == repeat}
        assert statuses == {
            r: "acknowledged" if i <= index else "open" for i, r in enumerate(expected)
        }


# A Fearless-locked wasted ban keeps the fingerprint stored before this change
# (rule, action and the earlier-Game causes only), so its existing
# Acknowledgements stay acknowledged.
def test_fearless_wasted_ban_keeps_its_stored_fingerprint(
    profile, character_ids, owned_turn, drafted, next_entry
):
    import hashlib
    import json

    settings = _settings(profile, "reject", fearless=Fearless())
    character = character_ids[0]
    earlier = drafted(settings, [], 1, {owned_turn(settings, "pick", "B"): character})
    current = Game(id="game-2", number=2, assignments=earlier.assignments)
    ban = next_entry(settings, current, character)
    recorded = record_entry(
        settings, profile.catalog, [earlier, current], current, ban,
        OverrideReason(category="official_ruling"),
    )
    cause = next(a for a in earlier.actions if a.character_id == character)
    stored = {"rule": "wasted_ban", "action": ban.model_dump(),
              "causes": [(earlier.id, cause.model_dump())]}
    expected = hashlib.sha256(json.dumps(stored, sort_keys=True).encode()).hexdigest()
    assert [a.fingerprint for a in recorded.acknowledgements] == [expected]
    state = derive_state(settings, profile.catalog, [earlier, recorded], recorded)
    assert [(v.rule, v.status) for v in state.violations] == [("wasted_ban", "acknowledged")]


# Developer decision (2026-11-28, PR #39 round two): stored Acknowledgements of
# Disabled bans (rule disabled_character, from PR #38) become wasted-ban
# Acknowledgements with the new fingerprint, keeping their reason and recording
# where they came from; they stay acknowledged.
def test_disabled_ban_acknowledgements_migrate_to_wasted_ban(
    profile, assignments, character_ids, next_entry
):
    import hashlib
    import json

    from nimbus.engine import migrate_disabled_ban_acknowledgements
    from nimbus.models import Acknowledgement, Series

    character = character_ids[0]
    settings = profile.snapshot().model_copy(update={"disabled_characters": (character,)})
    empty = Game(id="g", number=1, assignments=assignments)
    ban = next_entry(settings, empty, character)
    legacy = {"rule": "disabled_character", "action": ban.model_dump(),
              "causes": [("disabled_character", character)]}
    reason = OverrideReason(category="other", note="League allowed it")
    stored = Acknowledgement(
        turn_index=ban.turn_index, rule="disabled_character", reason=reason,
        fingerprint=hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest(),
    )
    game = empty.model_copy(update={"actions": (ban,), "acknowledgements": (stored,)})
    series = Series(id="s", profile_id=profile.id, teams=(), our_team=None,
                    rule_snapshot=settings, games=(game,))
    before = derive_state(settings, profile.catalog, [game], game)
    assert [(v.rule, v.status) for v in before.violations] == [("wasted_ban", "open")]
    migrated = migrate_disabled_ban_acknowledgements(series)
    (acknowledgement,) = migrated.games[0].acknowledgements
    assert (acknowledgement.rule, acknowledgement.reason, acknowledgement.migrated_from) == (
        "wasted_ban", reason, "disabled_character"
    )
    after = derive_state(settings, profile.catalog, migrated.games, migrated.games[0])
    assert [(v.rule, v.status, v.reason, v.migrated_from) for v in after.violations] == [
        ("wasted_ban", "acknowledged", reason, "disabled_character")
    ]
    assert migrate_disabled_ban_acknowledgements(migrated) == migrated
