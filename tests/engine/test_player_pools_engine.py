"""US-012: Declared Pool availability through the pure engine seam."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from nimbus.engine import derive_player_pool, derive_state, validate_action
from nimbus.models import DraftAction, Fearless, Game


# Parent: BS-002; BS-005 repeats this state with the synthetic Title profile.
# Given a six-Character Declared Pool and an opponent's earlier pick under Hard Fearless,
# when the engine derives that Player's pool in Game 2, five Characters are Remaining.
# Every action is entered by the Team that owns its turn in the Draft Order.
def test_bs002_bs005_opponent_pick_leaves_five_remaining(
    profile, assignments, character_ids, owned_turn, drafted
):
    settings = profile.snapshot()
    pool = character_ids[:6]
    earlier = drafted(settings, [], 1, {owned_turn(settings, "pick", "B"): pool[0]})
    assert earlier.actions[-1].team_id == "B"
    current = Game(id="current", number=2, assignments=assignments)
    state = derive_state(settings, profile.catalog, [earlier, current], current)
    result = derive_player_pool(state, "A", pool)
    assert result.remaining == tuple(sorted(pool[1:]))
    assert len(result.remaining) == 5


# Parent: BS-004; BS-005 repeats this state with the synthetic Title profile.
# Given four Remaining Characters, a current ban and a teammate's current pick,
# when the engine derives the pool, four remain and two are Available Now.
# Every action is entered by the Team that owns its turn in the Draft Order.
def test_bs004_bs005_current_ban_and_teammate_pick_leave_two_available(
    profile, character_ids, owned_turn, drafted
):
    settings = profile.snapshot()
    pool = character_ids[:4]
    ban = owned_turn(settings, "ban", "B")
    pick = owned_turn(settings, "pick", "A")
    current = drafted(settings, [], 1, {ban: pool[0], pick: pool[1]})
    assert {a.turn_index: a.team_id for a in current.actions}[ban] == "B"
    assert {a.turn_index: a.team_id for a in current.actions}[pick] == "A"
    state = derive_state(settings, profile.catalog, [current], current)
    result = derive_player_pool(state, "A", pool)
    assert result.remaining == tuple(sorted(pool))
    assert len(result.remaining) == 4
    assert result.available_now == tuple(sorted(pool[2:]))
    assert len(result.available_now) == 2


# Parent: #15 acceptance criterion extends #10's Locked-never-Available property
# to each Player, with both Title profiles and every defined Fearless Variant.
@pytest.mark.parametrize(
    "reach,sources",
    [
        ("none", "picks"),
        ("none", "picks_and_bans"),
        ("picking_team", "picks"),
        ("both_teams", "picks"),
        ("both_teams", "picks_and_bans"),
    ],
)
@pytest.mark.parametrize("same_character_twice", ["reject", "allow"])
@given(data=st.data())
def test_locked_character_is_never_available_now_for_any_player(
    profile, assignments, character_ids, reach, sources, same_character_twice, data
):
    settings = profile.snapshot().model_copy(
        update={
            "fearless": Fearless(lock_reach=reach, lock_sources=sources),
            "rule_settings": profile.rule_settings.model_copy(
                update={"same_character_twice": same_character_twice}
            ),
        }
    )
    games = []
    for number in (1, 2):
        selected = data.draw(
            st.lists(st.sampled_from(character_ids), max_size=len(settings.draft_order.turns)),
            label=f"Game {number} Characters",
        )
        actions = tuple(
            DraftAction(
                turn_index=index,
                team_id="A" if turn.position == "first" else "B",
                kind=turn.kind,
                character_id=character,
            )
            for index, (turn, character) in enumerate(zip(settings.draft_order.turns, selected))
        )
        games.append(Game(id=str(number), number=number, assignments=assignments, actions=actions))
    state = derive_state(settings, profile.catalog, games, games[-1])
    for team in ("A", "B"):
        for _ in range(profile.team_size):
            declared = data.draw(
                st.lists(st.sampled_from(character_ids), unique=True, max_size=12),
                label=f"Team {team} Player pool",
            )
            result = derive_player_pool(state, team, declared)
            assert set(state.locks[team]).isdisjoint(result.available_now)


# Parent: #15 domain decision (2026-11-28): allowing the same Character twice
# permits opposing Teams to mirror; the picking Team loses it Available Now.
@pytest.mark.parametrize("picking_team,opponent", [("A", "B"), ("B", "A")])
def test_mirroring_pick_is_available_only_to_opponent(
    profile, assignments, character_ids, first_pick_index, picking_team, opponent
):
    settings = profile.snapshot().model_copy(
        update={
            "rule_settings": profile.rule_settings.model_copy(
                update={"same_character_twice": "allow"}
            )
        }
    )
    character = character_ids[0]
    current = Game(
        id="current",
        number=1,
        assignments=assignments,
        actions=(
            DraftAction(
                turn_index=first_pick_index,
                team_id=picking_team,
                kind="pick",
                character_id=character,
            ),
        ),
    )
    state = derive_state(settings, profile.catalog, [current], current)
    picking_pool = derive_player_pool(state, picking_team, [character])
    opposing_pool = derive_player_pool(state, opponent, [character])
    assert picking_pool.remaining == opposing_pool.remaining == (character,)
    assert picking_pool.available_now == ()
    assert opposing_pool.available_now == (character,)
    assert character not in state.available[picking_team]
    assert character in state.available[opponent]
    mirror = DraftAction(
        turn_index=first_pick_index + 1, team_id=opponent, kind="pick", character_id=character
    )
    assert validate_action(settings, profile.catalog, [current], current, mirror) is None


# Parent: #15 domain decision: a Team cannot pick a Character twice;
# allowing same-Team duplicates would require a different future setting.
@pytest.mark.parametrize("team", ["A", "B"])
def test_mirroring_rejects_a_second_pick_for_the_same_team(
    profile, assignments, character_ids, first_pick_index, team
):
    settings = profile.snapshot().model_copy(
        update={
            "rule_settings": profile.rule_settings.model_copy(
                update={"same_character_twice": "allow"}
            )
        }
    )
    character = character_ids[0]
    current = Game(
        id="current",
        number=1,
        assignments=assignments,
        actions=(
            DraftAction(
                turn_index=first_pick_index, team_id=team, kind="pick", character_id=character
            ),
        ),
    )
    repeat = DraftAction(
        turn_index=first_pick_index + 2, team_id=team, kind="pick", character_id=character
    )
    assert (
        validate_action(settings, profile.catalog, [current], current, repeat)
        == "duplicate_character"
    )


# Parent: #15 domain decision: bans remove Available Now for both Teams even
# with mirroring enabled, and a banned Character cannot be picked normally.
@pytest.mark.parametrize("banning_team", ["A", "B"])
def test_mirroring_ban_removes_character_for_both_teams(
    profile, assignments, character_ids, first_pick_index, banning_team
):
    settings = profile.snapshot().model_copy(
        update={
            "rule_settings": profile.rule_settings.model_copy(
                update={"same_character_twice": "allow"}
            )
        }
    )
    character = character_ids[0]
    current = Game(
        id="current",
        number=1,
        assignments=assignments,
        actions=(
            DraftAction(turn_index=0, team_id=banning_team, kind="ban", character_id=character),
        ),
    )
    state = derive_state(settings, profile.catalog, [current], current)
    for team in ("A", "B"):
        result = derive_player_pool(state, team, [character])
        assert result.remaining == (character,)
        assert result.available_now == ()
        pick = DraftAction(
            turn_index=first_pick_index, team_id=team, kind="pick", character_id=character
        )
        assert (
            validate_action(settings, profile.catalog, [current], current, pick)
            == "duplicate_character"
        )


# Parents: BS-002 / BS-005 and #15's mirroring decision: mirrored picks are
# ordinary earlier picks, so Hard Fearless still locks them for both Teams.
def test_mirrored_earlier_picks_are_locked_for_both_teams_next_game(
    profile, assignments, character_ids, first_pick_index
):
    settings = profile.snapshot().model_copy(
        update={
            "rule_settings": profile.rule_settings.model_copy(
                update={"same_character_twice": "allow"}
            )
        }
    )
    character = character_ids[0]
    earlier = Game(
        id="earlier",
        number=1,
        assignments=assignments,
        actions=(
            DraftAction(
                turn_index=first_pick_index, team_id="A", kind="pick", character_id=character
            ),
            DraftAction(
                turn_index=first_pick_index + 1, team_id="B", kind="pick", character_id=character
            ),
        ),
    )
    current = Game(id="current", number=2, assignments=assignments)
    state = derive_state(settings, profile.catalog, [earlier, current], current)
    for team in ("A", "B"):
        assert state.locks[team] == (character,)
        result = derive_player_pool(state, team, [character])
        assert result.remaining == result.available_now == ()
        pick = DraftAction(
            turn_index=first_pick_index, team_id=team, kind="pick", character_id=character
        )
        assert (
            validate_action(settings, profile.catalog, [earlier, current], current, pick)
            == "fearless_lock"
        )


# Parent: BS-015 (Retired Character not offered) and the PR #38 review decision
# (2026-11-28): a Retired Character is never offered for a new entry, so it is
# excluded from Remaining as well as Available Now. A deliberate correction may
# still record it, and a new entry of it is still refused.
def test_retired_character_leaves_remaining_but_a_correction_can_pick_it(
    profile, character_ids, owned_turn, drafted, next_entry
):
    from nimbus.engine import check_entry, correct_action

    settings = profile.snapshot()
    retired = character_ids[0]
    catalog = tuple(
        c.model_copy(update={"retired": True}) if c.id == retired else c for c in profile.catalog
    )
    pick = owned_turn(settings, "pick", "A")
    game = drafted(settings, [], 1, {pick: character_ids[1]}, catalog=catalog)
    state = derive_state(settings, catalog, [game], game)
    result = derive_player_pool(state, "A", character_ids[:3])
    assert result.remaining == tuple(sorted(character_ids[1:3]))
    assert state.retired_characters == (retired,)
    assert state.unavailable_for_series("A") == frozenset({retired})
    assert retired not in result.available_now
    corrected = correct_action(settings, catalog, game, pick, retired)
    assert corrected.actions[-1].character_id == retired
    entry = next_entry(settings, game, retired)
    assert check_entry(settings, catalog, [game], game, entry) == "unknown_character"


# Parent: ADR-0016 amendment (2026-11-28, PR #38 review decision): with
# ``same_character_twice: allow`` a same-Team repeat and a pick of a Character
# banned in the same Game are Game Rules. Live entry rejects them, an Override
# records them as Acknowledged Violations; they are never Structural Invariants.
@pytest.mark.parametrize("case", ["same_team_repeat", "pick_of_banned"])
def test_allowed_duplicates_are_overridable_game_rules(
    profile, character_ids, owned_turn, drafted, next_entry, case
):
    from nimbus.engine import record_entry
    from nimbus.models import OverrideReason

    settings = profile.snapshot().model_copy(
        update={
            "rule_settings": profile.rule_settings.model_copy(
                update={"same_character_twice": "allow"}
            )
        }
    )
    character = character_ids[0]
    earlier = owned_turn(settings, "pick" if case == "same_team_repeat" else "ban", "B" if case == "pick_of_banned" else "A")
    repeat = owned_turn(settings, "pick", "A", after=earlier)
    game = drafted(settings, [], 1, {earlier: character}, upto=repeat)
    action = next_entry(settings, game, character)
    assert (action.turn_index, action.team_id, action.kind) == (repeat, "A", "pick")
    with pytest.raises(ValueError, match="duplicate_character"):
        record_entry(settings, profile.catalog, [game], game, action)
    recorded = record_entry(
        settings, profile.catalog, [game], game, action, OverrideReason(category="official_ruling")
    )
    state = derive_state(settings, profile.catalog, [recorded], recorded)
    assert [(v.turn_index, v.rule, v.status) for v in state.violations] == [
        (repeat, "duplicate_character", "acknowledged")
    ]
