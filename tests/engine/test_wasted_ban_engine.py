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

REASONS = ["already_banned", "opponent_picked", "fearless_locked", "disabled"]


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
@pytest.mark.parametrize("reason", REASONS)
def test_ban_of_a_character_unavailable_to_the_opponent_follows_banning_locked(
    profile, assignments, character_ids, owned_turn, drafted, next_entry, reason, banning_locked
):
    character = character_ids[0]
    update = {"disabled_characters": (character,)} if reason == "disabled" else {}
    settings = _settings(profile, banning_locked, **update)
    games: list[Game] = []
    if reason == "fearless_locked":
        games = [drafted(settings, [], 1, {owned_turn(settings, "pick", "B"): character})]
    earlier = {
        "already_banned": {owned_turn(settings, "ban", "B"): character},
        "opponent_picked": {owned_turn(settings, "pick", "B"): character},
    }.get(reason, {})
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
    reason_given = OverrideReason(category="official_ruling") if expected else None
    recorded = record_entry(settings, profile.catalog, games, game, ban, reason_given)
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


# Under "reject" for the same Character twice, a repeated ban keeps the duplicate
# Violation only (ADR-0009, amended 2026-11-27); it is not also a wasted ban.
def test_repeated_ban_without_mirroring_is_only_a_duplicate(
    profile, character_ids, owned_turn, drafted, next_entry
):
    settings = profile.snapshot()
    assert settings.rule_settings.same_character_twice == "reject"
    character = character_ids[0]
    first = owned_turn(settings, "ban", "B")
    repeat = owned_turn(settings, "ban", "A", after=first)
    game = drafted(settings, [], 1, {first: character}, upto=repeat)
    ban = next_entry(settings, game, character)
    recorded = record_entry(
        settings, profile.catalog, [game], game, ban, OverrideReason(category="official_ruling")
    )
    state = derive_state(settings, profile.catalog, [recorded], recorded)
    assert [(v.turn_index, v.rule) for v in state.violations] == [(repeat, "duplicate_character")]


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
