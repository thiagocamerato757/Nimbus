"""BS-015 at the agreed pure engine seam, on both Title profiles."""

import pytest

from nimbus.engine import derive_player_pool, derive_state, record_entry
from nimbus.models import DraftAction, Game, OverrideReason


# Parent: BS-015 (Disabled Character is not Remaining).
# Given a two-Character Declared Pool including a Disabled Character,
# when the engine derives its pools, only the other Character is Remaining/Available Now.
def test_bs015_disabled_character_is_neither_remaining_nor_available(
    profile, assignments, character_ids
):
    pool = character_ids[:2]
    settings = profile.snapshot().model_copy(update={"disabled_characters": (pool[0],)})
    game = Game(id="current", number=1, assignments=assignments)
    state = derive_state(settings, profile.catalog, [game], game)
    result = derive_player_pool(state, "A", pool)
    assert result.remaining == (pool[1],)
    assert result.available_now == (pool[1],)
    assert state.disabled_characters == (pool[0],)


# Parent: BS-015 (entering a Disabled Character needs an Override).
# Given a Disabled Character, recording its ban or pick rejects a Game Rule break;
# supplying an Override records the same action as an Acknowledged Violation.
# A ban is a wasted ban under the profile's "reject" (developer decision 2026-11-28).
@pytest.mark.parametrize("kind,rule", [("pick", "disabled_character"), ("ban", "wasted_ban")])
def test_bs015_disabled_entry_needs_override(profile, assignments, character_ids, kind, rule):
    settings = profile.snapshot().model_copy(update={"disabled_characters": (character_ids[0],)})
    turn_index = next(i for i, t in enumerate(settings.draft_order.turns) if t.kind == kind)
    prior = tuple(
        DraftAction(turn_index=i, team_id="A" if turn.position == "first" else "B",
                    kind=turn.kind, character_id=None)
        for i, turn in enumerate(settings.draft_order.turns[:turn_index])
    )
    game = Game(id="current", number=1, assignments=assignments, actions=prior)
    turn = settings.draft_order.turns[turn_index]
    action = DraftAction(turn_index=turn_index,
                         team_id="A" if turn.position == "first" else "B",
                         kind=kind, character_id=character_ids[0])
    with pytest.raises(ValueError, match=rule):
        record_entry(settings, profile.catalog, [game], game, action)
    recorded = record_entry(settings, profile.catalog, [game], game, action,
                            OverrideReason(category="official_ruling"))
    state = derive_state(settings, profile.catalog, [recorded], recorded)
    assert [(v.rule, v.status) for v in state.violations] == [(rule, "acknowledged")]


# Parent: BS-015 "When a pick of it is entered / Then it is rejected as a Game
# Rule break", whatever banning_locked says (restored PR #39 round-two coverage).
@pytest.mark.parametrize("banning_locked", ["allow", "warn", "reject"])
def test_disabled_pick_breaks_its_rule_under_every_banning_setting(
    profile, character_ids, owned_turn, drafted, next_entry, banning_locked
):
    from nimbus.engine import validate_action

    disabled = character_ids[0]
    settings = profile.snapshot().model_copy(
        update={
            "disabled_characters": (disabled,),
            "rule_settings": profile.rule_settings.model_copy(
                update={"banning_locked": banning_locked}
            ),
        }
    )
    pick_turn = owned_turn(settings, "pick", "A")
    before_pick = drafted(settings, [], 1, {0: None}, upto=pick_turn)
    pick = next_entry(settings, before_pick, disabled)
    assert pick.kind == "pick"
    assert (
        validate_action(settings, profile.catalog, [before_pick], before_pick, pick)
        == "disabled_character"
    )
    recorded = record_entry(settings, profile.catalog, [before_pick], before_pick, pick,
                            OverrideReason(category="official_ruling"))
    state = derive_state(settings, profile.catalog, [recorded], recorded)
    assert [(v.rule, v.status) for v in state.violations] == [
        ("disabled_character", "acknowledged")
    ]
    assert state.notices == ()
