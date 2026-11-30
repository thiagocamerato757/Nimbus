"""Wasted bans at the pure engine seam, on both Title profiles.

Developer decision (2026-11-28, PR #39 review): banning a Character already
unavailable to the opponent in this Game (already banned, already picked,
Fearless-locked or Disabled) is a wasted ban and follows ``banning_locked``:
"reject" is an overridable Game Rule, "warn" a notice without a Violation,
"allow" silent (ADR-0016). The "allow" duplicate setting stays about picks.
"""

import pytest

from nimbus.engine import derive_state, record_entry, validate_action
from nimbus.models import DraftAction, Fearless, Game, OverrideReason, Turn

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


def _entered(settings, assignments, plan, game_id="g", number=1):
    """A Game whose turns 0..max(plan) are entered by their owning Teams, unchecked.

    ``plan`` maps turn indexes to Characters; other bans are skipped and other
    picks use filler Characters that ``plan`` does not name.
    """
    owner = {a.position: a.team_id for a in assignments}
    used = set(plan.values())
    fillers = iter(
        f"filler-{i}" for i in range(len(settings.draft_order.turns)) if f"filler-{i}" not in used
    )
    actions = tuple(
        DraftAction(
            turn_index=index,
            team_id=owner[turn.position],
            kind=turn.kind,
            character_id=plan.get(index, next(fillers) if turn.kind == "pick" else None),
        )
        for index, turn in enumerate(settings.draft_order.turns[: max(plan) + 1])
    )
    return Game(id=game_id, number=number, assignments=assignments, actions=actions)


def _catalog(profile):
    from nimbus.models import Character

    extra = tuple(
        Character(id=f"filler-{i}", name=f"Filler {i}")
        for i in range(len(profile.snapshot().draft_order.turns))
    )
    return (*profile.catalog, *extra)


# Developer decision (2026-11-29, ADR-0009 amendment): a Violation's fingerprint
# holds exactly the causes that produce it. Under "reject" the repetition belongs
# to duplicate_character, so correcting the first occurrence keeps a wasted ban
# caused by the Disabled List or a Fearless Lock acknowledged. Under "allow" the
# repetition is a wasted-ban cause, so removing it changes that cause set and the
# wasted ban (still Disabled) is open again.
@pytest.mark.parametrize("twice", ["reject", "allow"])
@pytest.mark.parametrize("other_cause", ["disabled", "fearless_locked"])
def test_wasted_ban_fingerprint_holds_exactly_its_causes(
    profile, assignments, character_ids, owned_turn, twice, other_cause
):
    from nimbus.engine import acknowledge_violation, correct_action

    character, other = character_ids[:2]
    settings = _settings(
        profile, "reject",
        disabled_characters=(character,) if other_cause == "disabled" else (),
    ).model_copy(update={"rule_settings": profile.rule_settings.model_copy(
        update={"banning_locked": "reject", "same_character_twice": twice})})
    catalog = _catalog(profile)
    games: list[Game] = []
    if other_cause == "fearless_locked":
        games = [_entered(settings, assignments, {owned_turn(settings, "pick", "B"): character},
                          game_id="earlier")]
    first = owned_turn(settings, "ban", "B")
    repeat = owned_turn(settings, "ban", "A", after=first)
    game = _entered(settings, assignments, {first: character, repeat: character},
                    number=len(games) + 1)
    every = [*games, game]
    game = acknowledge_violation(settings, catalog, every, game, repeat, "wasted_ban",
                                 OverrideReason(category="official_ruling"))
    corrected = correct_action(settings, catalog, game, first, other)
    state = derive_state(settings, catalog, [*games, corrected], corrected)
    at_repeat = {v.rule: v.status for v in state.violations if v.turn_index == repeat}
    assert at_repeat == {"wasted_ban": "acknowledged" if twice == "reject" else "open"}


# Under mirroring, the banning Team's own pick does not make the Character
# unavailable to the opponent, so it is not a wasted-ban cause and correcting it
# keeps the Disabled-caused wasted ban acknowledged.
def test_wasted_ban_fingerprint_leaves_out_the_banning_teams_own_pick(
    profile, assignments, character_ids, owned_turn
):
    from nimbus.engine import acknowledge_violation, correct_action

    character, other = character_ids[:2]
    settings = _settings(profile, "reject", disabled_characters=(character,))
    catalog = _catalog(profile)
    pick = owned_turn(settings, "pick", "A")
    ban = owned_turn(settings, "ban", "A", after=pick)
    game = _entered(settings, assignments, {pick: character, ban: character})
    game = acknowledge_violation(settings, catalog, [game], game, ban, "wasted_ban",
                                 OverrideReason(category="official_ruling"))
    corrected = correct_action(settings, catalog, game, pick, other)
    state = derive_state(settings, catalog, [corrected], corrected)
    assert {v.rule: v.status for v in state.violations if v.turn_index == ban} == {
        "wasted_ban": "acknowledged"
    }


def _legacy(action):
    """The disabled_character fingerprint PR #38 stored for ``action``."""
    import hashlib
    import json

    payload = {"rule": "disabled_character", "action": action.model_dump(),
               "causes": [("disabled_character", action.character_id)]}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


# Developer decisions (2026-11-28 and 2026-11-29): a stored disabled_character
# Acknowledgement on a ban is migrated only when its fingerprint still matches the
# legacy fingerprint of the current action. It becomes a wasted_ban Acknowledgement
# with the new fingerprint, its reason and provenance, and stays acknowledged.
# Non-matching ones (their action was corrected since) and ones whose turn has no
# action are kept unchanged and reported, never deleted.
def test_disabled_ban_acknowledgements_migrate_only_when_they_still_match(
    profile, assignments, character_ids, next_entry
):
    from nimbus.engine import migrate_disabled_ban_acknowledgements
    from nimbus.models import Acknowledgement, Series

    ahri, annie = character_ids[:2]
    settings = profile.snapshot().model_copy(update={"disabled_characters": (ahri, annie)})
    empty = Game(id="g", number=1, assignments=assignments)
    ban = next_entry(settings, empty, ahri)
    reason = OverrideReason(category="other", note="League allowed it")

    def stored(action, turn_index=None):
        return Acknowledgement(
            turn_index=action.turn_index if turn_index is None else turn_index,
            rule="disabled_character", reason=reason, fingerprint=_legacy(action),
        )

    corrected = ban.model_copy(update={"character_id": annie})
    games = {
        "matching": empty.model_copy(update={"id": "matching", "actions": (ban,),
                                            "acknowledgements": (stored(ban),)}),
        "stale": empty.model_copy(update={"id": "stale", "number": 2, "actions": (corrected,),
                                         "acknowledgements": (stored(ban),)}),
        "no_action": empty.model_copy(update={"id": "no_action", "number": 3, "actions": (ban,),
                                             "acknowledgements": (stored(ban, 5),)}),
    }
    series = Series(id="s", profile_id=profile.id, teams=(), our_team=None,
                    rule_snapshot=settings, games=tuple(games.values()))
    migrated, report = migrate_disabled_ban_acknowledgements(series)
    assert [(r.game_id, r.turn_index, r.outcome) for r in report] == [
        ("matching", ban.turn_index, "migrated"),
        ("stale", ban.turn_index, "kept_not_matching"),
        ("no_action", 5, "kept_no_action"),
    ]
    by_id = {g.id: g for g in migrated.games}
    (moved,) = by_id["matching"].acknowledgements
    assert (moved.rule, moved.reason, moved.migrated_from) == (
        "wasted_ban", reason, "disabled_character"
    )
    assert by_id["stale"].acknowledgements == games["stale"].acknowledgements
    assert by_id["no_action"].acknowledgements == games["no_action"].acknowledgements
    after = derive_state(settings, profile.catalog, migrated.games, by_id["matching"])
    assert [(v.rule, v.status, v.reason, v.migrated_from) for v in after.violations] == [
        ("wasted_ban", "acknowledged", reason, "disabled_character")
    ]
    stale = derive_state(settings, profile.catalog, migrated.games, by_id["stale"])
    assert [(v.rule, v.status) for v in stale.violations] == [("wasted_ban", "open")]
    again, second_report = migrate_disabled_ban_acknowledgements(migrated)
    assert again == migrated
    assert [r.outcome for r in second_report] == ["kept_not_matching", "kept_no_action"]


# Provenance is a chain (2026-11-29): a Replay carries migrated_from alongside
# carried_from when it copies a migrated Acknowledgement.
def test_replay_carries_migrated_from_with_carried_from(
    profile, assignments, character_ids, next_entry
):
    from nimbus.engine import create_replay, migrate_disabled_ban_acknowledgements
    from nimbus.models import Acknowledgement, Series

    ahri = character_ids[0]
    settings = profile.snapshot().model_copy(update={"disabled_characters": (ahri,)})
    empty = Game(id="source", number=1, assignments=assignments, voided=True)
    ban = next_entry(settings, empty, ahri)
    reason = OverrideReason(category="official_ruling")
    source = empty.model_copy(update={"actions": (ban,), "acknowledgements": (
        Acknowledgement(turn_index=ban.turn_index, rule="disabled_character", reason=reason,
                        fingerprint=_legacy(ban)),
    )})
    series = Series(id="s", profile_id=profile.id, teams=(), our_team=None,
                    rule_snapshot=settings, games=(source,))
    (source,) = migrate_disabled_ban_acknowledgements(series)[0].games
    replay = create_replay(settings, profile.catalog, (source,), source, "replay", "copy_draft")
    (copied,) = replay.acknowledgements
    assert copied.migrated_from == "disabled_character"
    assert [c.game_id for c in copied.carried_from] == ["source"]
    state = derive_state(settings, profile.catalog, (source, replay), replay)
    assert [(v.rule, v.status, v.migrated_from, [c.game_id for c in v.carried_from])
            for v in state.violations] == [
        ("wasted_ban", "acknowledged", "disabled_character", ["source"])
    ]


# Developer decision (2026-11-29): each Game Rule's causes come from one function,
# the Violation exists iff they are non-empty, and the fingerprint hashes that same
# list. Under Fearless Off an earlier-Game pick creates no Lock, so it is no cause:
# correcting it keeps a Disabled-caused wasted ban acknowledged.
def test_earlier_game_picks_are_causes_only_when_they_lock(
    profile, assignments, character_ids, owned_turn
):
    from nimbus.engine import acknowledge_violation, correct_action

    character, other = character_ids[:2]
    settings = profile.snapshot().model_copy(
        update={"disabled_characters": (character,), "fearless": Fearless(lock_reach="none")}
    )
    catalog = _catalog(profile)
    opponent_pick = owned_turn(settings, "pick", "B")
    earlier = _entered(settings, assignments, {opponent_pick: character}, game_id="earlier")
    ban = owned_turn(settings, "ban", "A")
    current = _entered(settings, assignments, {ban: character}, game_id="current", number=2)
    current = acknowledge_violation(settings, catalog, [earlier, current], current, ban,
                                    "wasted_ban", OverrideReason(category="official_ruling"))
    corrected = correct_action(settings, catalog, earlier, opponent_pick, other)
    state = derive_state(settings, catalog, [corrected, current], current)
    assert [(v.turn_index, v.rule, v.status) for v in state.violations] == [
        (ban, "wasted_ban", "acknowledged")
    ]


# Under mirroring the opponent's pick of the same Character is not a cause of a
# same-Team duplicate (ADR-0016, amended 2026-11-28): correcting it keeps the
# duplicate acknowledged.
def test_mirrored_opponent_pick_is_no_cause_of_a_duplicate(
    profile, assignments, character_ids, owned_turn
):
    from nimbus.engine import acknowledge_violation, correct_action

    character, other = character_ids[:2]
    settings = profile.snapshot().model_copy(update={"rule_settings": profile.rule_settings.model_copy(
        update={"same_character_twice": "allow"})})
    catalog = _catalog(profile)
    first = owned_turn(settings, "pick", "A")
    mirror = owned_turn(settings, "pick", "B", after=first)
    repeat = owned_turn(settings, "pick", "A", after=mirror)
    game = _entered(settings, assignments, {first: character, mirror: character, repeat: character})
    game = acknowledge_violation(settings, catalog, [game], game, repeat, "duplicate_character",
                                 OverrideReason(category="official_ruling"))
    corrected = correct_action(settings, catalog, game, mirror, other)
    state = derive_state(settings, catalog, [corrected], corrected)
    assert [(v.turn_index, v.rule, v.status) for v in state.violations] == [
        (repeat, "duplicate_character", "acknowledged")
    ]


# Developer decisions (2026-11-29, ADR-0009 amendment): after a rules update the
# summary lists every stored Acknowledgement that no longer applies (its Violation
# is Open with the same turn and rule), whatever the cause, and names the cause
# when it is known: "correction" when undoing recorded corrections makes it match
# again, "rules_update" when it was stored under an earlier RULES_VERSION.
def test_lapsed_acknowledgements_name_their_cause(
    profile, assignments, character_ids, owned_turn
):
    import hashlib
    import json

    from nimbus.engine import (
        RULES_VERSION,
        acknowledge_violation,
        correct_action,
        lapsed_acknowledgements,
    )
    from nimbus.models import Acknowledgement, ActionEdit, Series, Team

    character, other = character_ids[:2]
    mirroring = profile.snapshot().model_copy(update={"rule_settings": profile.rule_settings.model_copy(
        update={"same_character_twice": "allow"})})
    catalog = _catalog(profile)
    teams = (Team(id="A", name="North"), Team(id="B", name="South"))
    first = owned_turn(mirroring, "pick", "A")
    mirror = owned_turn(mirroring, "pick", "B", after=first)
    repeat = owned_turn(mirroring, "pick", "A", after=mirror)
    plan = {first: character, mirror: character, repeat: character}
    current = _entered(mirroring, assignments, plan)
    current = acknowledge_violation(mirroring, catalog, [current], current, repeat,
                                    "duplicate_character", OverrideReason(category="official_ruling"))
    assert [a.rules_version for a in current.acknowledgements] == [RULES_VERSION]

    def series(settings, game):
        return Series(id="s", profile_id=profile.id, teams=teams, our_team=None,
                      rule_snapshot=settings, games=(game,))

    assert lapsed_acknowledgements(series(mirroring, current), catalog) == ()

    # Stored under rules version 1, whose duplicate fingerprint also hashed the mirrored pick.
    action = current.actions[repeat]
    payload = {"rule": "duplicate_character", "action": action.model_dump(),
               "causes": [(current.id, a.model_dump()) for a in current.actions[:repeat]
                          if a.character_id == character]}
    reason = OverrideReason(category="other", note="Referee")
    older = Acknowledgement(
        turn_index=repeat, rule="duplicate_character", reason=reason,
        fingerprint=hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest(),
    )
    moot = Acknowledgement(turn_index=first, rule="fearless_lock", reason=reason, fingerprint="x")
    replay = current.model_copy(update={"replay_of": "voided", "acknowledgements": (older, moot)})
    (lapsed,) = lapsed_acknowledgements(series(mirroring, replay), catalog)
    assert (lapsed.series_id, lapsed.game_id, lapsed.game_number, lapsed.replay,
            lapsed.turn_index, lapsed.rule, lapsed.reason, lapsed.cause) == (
        "s", current.id, 1, True, repeat, "duplicate_character", reason, "rules_update"
    )
    assert lapsed.violation_fingerprint != older.fingerprint

    # The analyst's correction, not a rules update: an acknowledged Disabled pick
    # corrected to another Disabled Character (the reproduced round-five case).
    disabled = profile.snapshot().model_copy(update={"disabled_characters": (character, other)})
    picked = _entered(disabled, assignments, {first: character})
    picked = acknowledge_violation(disabled, catalog, [picked], picked, first,
                                   "disabled_character", reason)
    corrected = correct_action(disabled, catalog, picked, first, other)
    corrected = corrected.model_copy(update={"edit_history": (ActionEdit(
        recorded_at="2026-11-29T00:00:00+00:00", before=picked.actions[first],
        after=corrected.actions[first]),)})
    (lapsed,) = lapsed_acknowledgements(series(disabled, corrected), catalog)
    assert (lapsed.rule, lapsed.cause, lapsed.replay) == ("disabled_character", "correction", False)

    # Neither: stored under the current rules with no correction to undo.
    unexplained = corrected.model_copy(update={"edit_history": ()})
    (lapsed,) = lapsed_acknowledgements(series(disabled, unexplained), catalog)
    assert lapsed.cause is None


# Developer decision (2026-11-29): a disabled_character ban Acknowledgement whose
# ban was later corrected to a skip no longer matches; it is kept and reported.
def test_disabled_ban_acknowledgement_on_a_skipped_ban_is_kept_and_reported(
    profile, assignments, character_ids, next_entry
):
    from nimbus.engine import migrate_disabled_ban_acknowledgements
    from nimbus.models import Acknowledgement, Series

    ahri = character_ids[0]
    settings = profile.snapshot().model_copy(update={"disabled_characters": (ahri,)})
    empty = Game(id="g", number=1, assignments=assignments)
    ban = next_entry(settings, empty, ahri)
    stored = Acknowledgement(turn_index=ban.turn_index, rule="disabled_character",
                             reason=OverrideReason(category="official_ruling"),
                             fingerprint=_legacy(ban))
    skipped = empty.model_copy(update={
        "actions": (ban.model_copy(update={"character_id": None}),), "acknowledgements": (stored,)
    })
    series = Series(id="s", profile_id=profile.id, teams=(), our_team=None,
                    rule_snapshot=settings, games=(skipped,))
    migrated, report = migrate_disabled_ban_acknowledgements(series)
    assert migrated == series
    assert [(r.game_id, r.turn_index, r.outcome) for r in report] == [
        ("g", ban.turn_index, "kept_not_matching")
    ]
