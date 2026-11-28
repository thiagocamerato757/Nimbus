"""BS-013: rule proposal behavior at the agreed engine seam, both Titles."""

import pytest
from hypothesis import given
from hypothesis import settings as hypothesis_settings
from hypothesis import strategies as st

from nimbus.engine import propose_settings
from nimbus.models import Fearless, Series, Team


# Parent BS-013: proposing Fearless derives changed rule outcomes without editing history.
def test_bs013_fearless_proposal_changes_locks_without_mutation(
    profile, previous_pick, assignments, character_ids
):
    from nimbus.engine import derive_state
    from nimbus.models import Game

    series = Series(
        id="s",
        profile_id=profile.id,
        teams=(Team(id="A", name="A"), Team(id="B", name="B")),
        our_team="A",
        rule_snapshot=profile.snapshot(),
        games=(previous_pick, Game(id="next", number=2, assignments=assignments)),
    )
    updated = propose_settings(
        series, series.rule_snapshot.model_copy(update={"fearless": Fearless(lock_reach="none")})
    )
    assert (
        character_ids[0]
        in derive_state(
            series.rule_snapshot, profile.catalog, series.games, series.games[-1]
        ).locks["A"]
    )
    assert (
        derive_state(
            updated.rule_snapshot, profile.catalog, updated.games, updated.games[-1]
        ).locks["A"]
        == ()
    )
    assert series.rule_snapshot.fearless.id == "hard"


# Parent BS-013: recorded ban turns cannot become picks, even on Voided Games.
def test_bs013_incompatible_order_is_refused(profile, assignments, character_ids):
    from nimbus.models import DraftAction, Game

    settings = profile.snapshot()
    game = Game(
        id="g",
        number=1,
        assignments=assignments,
        voided=True,
        actions=(
            DraftAction(turn_index=0, team_id="A", kind="ban", character_id=character_ids[0]),
        ),
    )
    series = Series(
        id="s",
        profile_id=profile.id,
        teams=(),
        our_team=None,
        rule_snapshot=settings,
        games=(game,),
    )
    turns = list(settings.draft_order.turns)
    turns[0] = turns[0].model_copy(update={"kind": "pick"})
    proposed = settings.model_copy(
        update={"draft_order": settings.draft_order.model_copy(update={"turns": tuple(turns)})}
    )
    with pytest.raises(ValueError, match="incompatible_draft_order"):
        propose_settings(series, proposed)


# Parent #17 format decision: Bo5 2–0 becomes ended in Bo3; past-decision records retained.
@pytest.mark.parametrize("count,past", [(2, ()), (3, (3,))])
def test_bs013_format_change_recomputes_ended_and_past_decision(
    profile, assignments, character_ids, count, past
):
    from nimbus.engine import derive_progress
    from nimbus.models import DraftAction, Game, SeriesFormat

    settings = profile.snapshot().model_copy(update={"series_format": SeriesFormat(games=5)})
    actions = tuple(
        DraftAction(
            turn_index=i,
            team_id="A" if turn.position == "first" else "B",
            kind=turn.kind,
            character_id=character_ids[i],
        )
        for i, turn in enumerate(settings.draft_order.turns)
    )
    games = tuple(
        Game(id=str(i), number=i, assignments=assignments, actions=actions, winner="A")
        for i in range(1, count + 1)
    )
    series = Series(
        id="s", profile_id=profile.id, teams=(), our_team=None, rule_snapshot=settings, games=games
    )
    if count == 2:
        assert not derive_progress(settings, games).ended
    updated = propose_settings(
        series, settings.model_copy(update={"series_format": SeriesFormat(games=3)})
    )
    progress = derive_progress(updated.rule_snapshot, updated.games)
    assert progress.ended
    assert progress.deciding_game == 2
    assert progress.games_past_decision == past
    assert updated.games == games


# Parent #17 format decision: count all non-voided Games, including unfinished drafts.
def test_bs013_format_too_small_counts_pending_but_excludes_voided(profile, assignments):
    from nimbus.models import Game, SeriesFormat

    settings = profile.snapshot()
    games = tuple(Game(id=str(i), number=i, assignments=assignments) for i in range(1, 5))
    series = Series(
        id="s", profile_id=profile.id, teams=(), our_team=None, rule_snapshot=settings, games=games
    )
    proposed = settings.model_copy(update={"series_format": SeriesFormat(games=3)})
    with pytest.raises(ValueError, match="series_format_too_small"):
        propose_settings(series, proposed)
    series = series.model_copy(
        update={"games": (*games[:3], games[3].model_copy(update={"voided": True}))}
    )
    assert propose_settings(series, proposed).rule_snapshot.series_format.games == 3


# Parent BS-013: Fearless proposals create/clear Violations and change Remaining.
def test_bs013_fearless_proposal_violations_and_player_remaining(
    profile, previous_pick, assignments, character_ids, first_pick_index
):
    from nimbus.engine import derive_player_pool, derive_state
    from nimbus.models import DraftAction, Game

    off = profile.snapshot().model_copy(update={"fearless": Fearless(lock_reach="none")})
    second = Game(
        id="next",
        number=2,
        assignments=assignments,
        actions=(
            DraftAction(
                turn_index=first_pick_index, team_id="A", kind="pick", character_id=character_ids[0]
            ),
        ),
    )
    series = Series(
        id="s",
        profile_id=profile.id,
        teams=(),
        our_team=None,
        rule_snapshot=off,
        games=(previous_pick, second),
    )
    before = derive_state(off, profile.catalog, series.games, second)
    proposed = propose_settings(series, off.model_copy(update={"fearless": Fearless()}))
    after = derive_state(proposed.rule_snapshot, profile.catalog, proposed.games, second)
    assert before.violations == ()
    assert [v.rule for v in after.violations] == ["fearless_lock"]
    assert derive_player_pool(before, "A", character_ids[:2]).remaining == tuple(
        sorted(character_ids[:2])
    )
    assert derive_player_pool(after, "A", character_ids[:2]).remaining == (character_ids[1],)
    reverted = propose_settings(proposed, off)
    assert (
        derive_state(reverted.rule_snapshot, profile.catalog, reverted.games, second).violations
        == ()
    )


# Parent: PR #38 review (2026-11-28): a recorded action whose turn has no owner
# under the proposed Draft Order is refused with the specific error; the engine
# never lets StopIteration escape (it surfaced as an HTTP 500).
def test_proposed_order_with_unowned_turn_is_refused_not_raised(profile, character_ids):
    from nimbus.models import Assignment, DraftAction, Game

    settings = profile.snapshot()
    only_first = (Assignment(team_id="A", side=profile.sides[0], position="first"),)
    game = Game(
        id="g",
        number=1,
        assignments=only_first,
        actions=(DraftAction(turn_index=0, team_id="A", kind="ban", character_id=None),),
    )
    series = Series(
        id="s", profile_id=profile.id, teams=(), our_team=None, rule_snapshot=settings,
        games=(game,),
    )
    flipped = settings.draft_order.model_copy(
        update={
            "id": "flipped",
            "turns": tuple(
                t.model_copy(update={"position": "second" if t.position == "first" else "first"})
                for t in settings.draft_order.turns
            ),
        }
    )
    with pytest.raises(ValueError, match="incompatible_draft_order"):
        propose_settings(series, settings.model_copy(update={"draft_order": flipped}))


# Parent: PR #38 review: whatever Games are recorded, a proposal either returns
# the amended Series or refuses with one of its specific errors.
@given(data=st.data())
@hypothesis_settings(max_examples=60, deadline=None)
def test_propose_settings_only_refuses_with_specific_errors(profile, character_ids, data):
    from nimbus.models import Assignment, DraftAction, Game, SeriesFormat

    snapshot = profile.snapshot()
    turns = snapshot.draft_order.turns
    positions = data.draw(st.lists(st.sampled_from(["first", "second"]), max_size=3))
    assignments = tuple(
        Assignment(team_id=data.draw(st.sampled_from(["A", "B"])), side=profile.sides[0],
                   position=p)
        for p in positions
    )
    actions = tuple(
        DraftAction(
            turn_index=data.draw(st.integers(-1, len(turns) + 1)),
            team_id=data.draw(st.sampled_from(["A", "B"])),
            kind=data.draw(st.sampled_from(["ban", "pick"])),
            character_id=data.draw(st.sampled_from([None, *character_ids[:4]])),
        )
        for _ in range(data.draw(st.integers(0, 4)))
    )
    game = Game(id="g", number=1, assignments=assignments, actions=actions,
                voided=data.draw(st.booleans()))
    series = Series(id="s", profile_id=profile.id, teams=(), our_team=None,
                    rule_snapshot=snapshot, games=(game,))
    order = data.draw(st.sampled_from([
        *profile.draft_orders,
        snapshot.draft_order.model_copy(update={"id": "short", "turns": turns[:1]}),
        snapshot.draft_order.model_copy(update={"id": "reversed", "turns": turns[::-1]}),
    ]))
    proposed = snapshot.model_copy(
        update={"draft_order": order, "series_format": data.draw(st.sampled_from(
            [SeriesFormat(games=1), SeriesFormat(games=3)]))}
    )
    try:
        propose_settings(series, proposed)
    except ValueError as error:
        assert str(error) in {"incompatible_draft_order", "series_format_too_small"}


# Parent: BS-013 Then ("the Violations created or cleared and the Players whose
# Remaining Pool changes are shown") and spec l.1016 (impact preview belongs to
# the Series service over the engine, ADR-0008): the engine derives the impact,
# for every Player supplied, in or out of a Lineup.
def test_bs013_settings_impact_is_derived_by_the_engine(
    profile, character_ids, owned_turn, drafted
):
    from nimbus.engine import settings_impact
    from nimbus.models import ImpactViolation, RemainingChange, SeriesPool

    settings = profile.snapshot()
    picked, other, spare = character_ids[:3]
    pick = owned_turn(settings, "pick", "A")
    game = drafted(settings, [], 1, {pick: picked})
    series = Series(id="s", profile_id=profile.id, teams=(), our_team=None,
                    rule_snapshot=settings, games=(game,))
    proposed = propose_settings(
        series, settings.model_copy(update={"disabled_characters": (picked, other)})
    )
    pools = (
        SeriesPool(player_id="lineup-mid", team_id="A", declared=(picked, other, spare)),
        SeriesPool(player_id="bench", team_id="B", declared=(other, spare)),
        SeriesPool(player_id="unaffected", team_id="A", declared=(spare,)),
    )
    impact = settings_impact(series, proposed, profile.catalog, pools)
    assert impact.violations_created == (
        ImpactViolation(game_id=game.id, game_number=1, turn_index=pick,
                        rule="disabled_character", character_id=picked),
    )
    assert impact.violations_cleared == ()
    # The current Game's own pick affects Available Now, not Remaining.
    assert impact.remaining_changes == (
        RemainingChange(player_id="lineup-mid", team_id="A",
                        before=tuple(sorted((picked, other, spare))), after=(spare,)),
        RemainingChange(player_id="bench", team_id="B", before=tuple(sorted((other, spare))),
                        after=(spare,)),
    )
    assert impact.progress_before == impact.progress_after
    reverted = settings_impact(proposed, series, profile.catalog, pools)
    assert reverted.violations_cleared == impact.violations_created
    assert reverted.violations_created == ()
    assert [c.player_id for c in reverted.remaining_changes] == ["lineup-mid", "bench"]


# Parent: BS-013 "When the analyst proposes a different Fearless Variant / Then the
# Violations created or cleared and the Players whose Remaining Pool changes are
# shown". Remaining is the current Game's (derive_player_pool): its own picks
# change Available Now only (acceptance examples, "Remaining versus Available Now").
def test_bs013_fearless_proposal_impact_at_the_engine(
    profile, character_ids, owned_turn, drafted
):
    from nimbus.engine import settings_impact
    from nimbus.models import ImpactViolation, RemainingChange, SeriesPool

    off = profile.snapshot().model_copy(update={"fearless": Fearless(lock_reach="none")})
    repeated, current_only, spare = character_ids[:3]
    pick_a, pick_b = owned_turn(off, "pick", "A"), owned_turn(off, "pick", "B")
    first = drafted(off, [], 1, {pick_a: repeated})
    second = drafted(off, [first], 2, {pick_a: repeated, pick_b: current_only})
    series = Series(id="s", profile_id=profile.id, teams=(), our_team=None,
                    rule_snapshot=off, games=(first, second))
    hard = propose_settings(series, off.model_copy(update={"fearless": Fearless()}))
    pools = (
        SeriesPool(player_id="mid", team_id="A", declared=(repeated, spare)),
        SeriesPool(player_id="rival", team_id="B", declared=(repeated, current_only)),
        SeriesPool(player_id="current-only", team_id="A", declared=(current_only, spare)),
    )
    impact = settings_impact(series, hard, profile.catalog, pools)
    assert impact.violations_created == (
        ImpactViolation(game_id=second.id, game_number=2, turn_index=pick_a,
                        rule="fearless_lock", character_id=repeated),
    )
    assert impact.violations_cleared == ()
    assert impact.remaining_changes == (
        RemainingChange(player_id="mid", team_id="A",
                        before=tuple(sorted((repeated, spare))), after=(spare,)),
        RemainingChange(player_id="rival", team_id="B",
                        before=tuple(sorted((repeated, current_only))), after=(current_only,)),
    )
    reverted = settings_impact(hard, series, profile.catalog, pools)
    assert reverted.violations_cleared == impact.violations_created
    assert reverted.violations_created == ()
    assert [(c.player_id, c.after) for c in reverted.remaining_changes] == [
        ("mid", tuple(sorted((repeated, spare)))),
        ("rival", tuple(sorted((repeated, current_only)))),
    ]
