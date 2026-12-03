"""Pure draft rules: snapshots, catalogs and recorded actions in; derived state out.

No database, profile loader or Title identifiers belong at this seam.
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from typing import Literal, NamedTuple

from nimbus.models import (
    Acknowledgement,
    AcknowledgementMigration,
    ActionEdit,
    Assignment,
    CarriedAcknowledgement,
    Character,
    DraftAction,
    DraftState,
    Game,
    ImpactViolation,
    LapsedAcknowledgement,
    MigrationOutcome,
    NextTurn,
    Notice,
    OverrideReason,
    PlayerPool,
    RemainingChange,
    RuleSnapshot,
    Series,
    SeriesPool,
    SeriesProgress,
    SettingsImpact,
    TeamId,
    Turn,
    Violation,
)

RULES_VERSION = 2
"""Bump whenever a Game Rule's causes, and so its fingerprints, change.

Version 2 (2026-11-29): exact causes per rule (ADR-0009, amended 2026-11-29).
Every new Acknowledgement records the version its fingerprint was computed with.
"""


def game_assignments(
    settings: RuleSnapshot, team_a_side: str, first_pick_team: TeamId
) -> tuple[Assignment, ...]:
    """Record the two results independently unless the snapshot couples them."""
    if settings.sides is None or team_a_side not in settings.sides:
        raise ValueError("unknown_side")
    if settings.sides_coupled:
        expected = "A" if team_a_side == settings.first_pick_side else "B"
        if first_pick_team != expected:
            raise ValueError("coupled_position")
    teams: tuple[TeamId, TeamId] = ("A", "B")
    return tuple(
        Assignment(
            team_id=team,
            side=team_a_side
            if team == "A"
            else next(s for s in settings.sides if s != team_a_side),
            position="first" if team == first_pick_team else "second",
        )
        for team in teams
    )


def first_selection_prefill(
    settings: RuleSnapshot, games: Sequence[Game], number: int
) -> TeamId | None:
    """Offer editable metadata from the previous logical Game, never a ruling."""
    previous = next((g for g in reversed(games) if g.number == number - 1 and not g.voided), None)
    if previous is None or previous.winner is None:
        return None
    policy = settings.default_first_selection_holder
    if policy == "winner":
        return previous.winner
    if policy == "loser":
        return "B" if previous.winner == "A" else "A"
    if policy == "alternate" and previous.first_selection_holder is not None:
        return "B" if previous.first_selection_holder == "A" else "A"
    return None


def current_game(games: Sequence[Game]) -> Game | None:
    """The last Game of the Series, voided or not (ADR-0008, amended 2026-11-27).

    Live entry, clearing and starting the next Game all use this one definition;
    earlier Games are fixed only by replacement.
    """
    return games[-1] if games else None


def draft_complete(settings: RuleSnapshot, game: Game) -> bool:
    return len(game.actions) == len(settings.draft_order.turns)


def is_drafted_or_closed(settings: RuleSnapshot, game: Game) -> bool:
    """The one rule for a Game that has a result: Drafted or Closed.

    Setting a winner, counting it in Series progress and starting the next Game
    all use it (#13, Q11; ADR-0034, amended 2026-11-27).
    """
    return not game.voided and draft_complete(settings, game)


class _Outcome(NamedTuple):
    score: dict[TeamId, int]
    pending: tuple[int, ...]
    ended: bool
    deciding: int | None
    past: tuple[int, ...]


def _outcome(settings: RuleSnapshot, games: Sequence[Game]) -> _Outcome:
    counted = [g for g in games if not g.voided]
    # Only a Drafted or Closed Game has a result; a winner left on a Game that
    # returned to Drafting is ignored until its draft is complete again.
    with_result = [g for g in games if is_drafted_or_closed(settings, g)]
    score: dict[TeamId, int] = {"A": 0, "B": 0}
    pending = tuple(g.number for g in with_result if g.winner is None)
    deciding = None
    for game in with_result:
        if game.winner is not None:
            score[game.winner] += 1
            if deciding is None and score[game.winner] >= settings.series_format.games // 2 + 1:
                deciding = game.number
    if settings.series_format.kind == "best_of":
        ended = deciding is not None and not pending
        past = tuple(g.number for g in counted if deciding is not None and g.number > deciding)
        return _Outcome(score, pending, ended, deciding, past)
    return _Outcome(score, pending, len(with_result) >= settings.series_format.games, None, ())


def derive_progress(settings: RuleSnapshot, games: Sequence[Game]) -> SeriesProgress:
    """Recompute score and completion without changing or discarding Games."""
    outcome = _outcome(settings, games)
    return SeriesProgress(
        score=outcome.score,
        pending_results=outcome.pending,
        ended=outcome.ended,
        deciding_game=outcome.deciding,
        games_past_decision=outcome.past,
        can_start_next=_next_game_block(settings, games, outcome.ended) is None,
    )


def next_game_block(settings: RuleSnapshot, games: Sequence[Game]) -> str | None:
    """Why the next ordinary Game cannot start, or None when it can.

    This one ordered gate gives ``can_start_next``, the start route and the
    Replay gate their answer (ADR-0010, ADR-0034, amended 2026-11-27). An ended
    Series comes first, so it is never told to replay.
    """
    return _next_game_block(settings, games, _outcome(settings, games).ended)


def _next_game_block(settings: RuleSnapshot, games: Sequence[Game], ended: bool) -> str | None:
    if ended:
        return "series_ended"
    current = current_game(games)
    if current is not None and current.voided:
        return "replay_required"
    if current is not None and not is_drafted_or_closed(settings, current):
        return "draft_incomplete"
    if sum(not g.voided for g in games) >= settings.series_format.games:
        return "series_full"
    return None


def replay_block(settings: RuleSnapshot, games: Sequence[Game], source: Game) -> str | None:
    """Why ``source`` cannot be replayed now, or None when it can.

    A Replay is how the next Game starts after a void, so it passes the same
    gate: the gate must answer "replay required", and ``source`` must be that
    Voided current Game.
    """
    block = next_game_block(settings, games)
    if block == "series_ended":
        return block
    current = current_game(games)
    if block != "replay_required" or current is None or current.id != source.id:
        return "replay_unavailable"
    return None


def record_first_selection(game: Game, sent: Mapping[str, str | None]) -> Game:
    """The one First Selection rule for Start Game, Replay and edits (#14).

    ``sent`` holds only the fields the analyst sent. Unsent fields are kept,
    except a stored choice when the holder changes, because it belonged to the
    other Team. A choice without a holder breaks a Structural Invariant
    (ADR-0009, amended 2026-11-27): a request that would create one is rejected,
    and one already stored is dropped rather than blocking the edit.
    """
    holder = sent.get("first_selection_holder", game.first_selection_holder)
    same_holder = holder == game.first_selection_holder
    kept = game.first_selection_choice if same_holder and holder is not None else None
    choice = sent.get("first_selection_choice", kept)
    if choice is not None and holder is None:
        raise ValueError("choice_without_holder")
    return game.model_copy(
        update={"first_selection_holder": holder, "first_selection_choice": choice}
    )


def _turn_owner(game: Game, turn: Turn) -> TeamId | None:
    """The one Team holding ``turn``'s Draft Position in ``game``, if exactly one does."""
    owners = [a.team_id for a in game.assignments if a.position == turn.position]
    return owners[0] if len(owners) == 1 else None


Cause = tuple[str, object]


def _opponent(team: TeamId) -> TeamId:
    return "B" if team == "A" else "A"


def _creates_lock(
    settings: RuleSnapshot, number: int, earlier: Game, action: DraftAction, team: TeamId
) -> bool:
    """Whether ``action`` of ``earlier`` locks its Character for ``team`` in Game ``number``."""
    variant = settings.fearless
    return (
        earlier.number < number
        and (not earlier.voided or settings.rule_settings.voided_games_count)
        and action.character_id is not None
        and (action.kind == "pick" or variant.lock_sources == "picks_and_bans")
        and (
            variant.lock_reach == "both_teams"
            or (variant.lock_reach == "picking_team" and action.team_id == team)
        )
    )


def _locks(
    settings: RuleSnapshot, games: Sequence[Game], number: int
) -> dict[TeamId, set[str]]:
    """Fearless Locks each Team carries into the Game numbered ``number``."""
    teams: tuple[TeamId, TeamId] = ("A", "B")
    return {
        team: {
            action.character_id
            for earlier in games
            for action in earlier.actions
            if action.character_id is not None
            and _creates_lock(settings, number, earlier, action, team)
        }
        for team in teams
    }


def _lock_causes(
    settings: RuleSnapshot, games: Sequence[Game], number: int, team: TeamId, character: str
) -> list[Cause]:
    """The earlier-Game actions that lock ``character`` for ``team``: a Lock's causes."""
    return [
        (earlier.id, action.model_dump())
        for earlier in games
        for action in earlier.actions
        if action.character_id == character
        and _creates_lock(settings, number, earlier, action, team)
    ]


def _denies(settings: RuleSnapshot, earlier: DraftAction, team: TeamId) -> bool:
    """Whether an earlier action in the same Game makes its Character unusable for
    ``team``: every ban, the Team's own picks and, without mirroring, any pick."""
    return (
        earlier.kind == "ban"
        or earlier.team_id == team
        or settings.rule_settings.same_character_twice == "reject"
    )


def _unusable_in_game(settings: RuleSnapshot, game: Game, team: TeamId) -> set[str]:
    """Characters ``game``'s recorded actions make unusable for ``team`` in that Game."""
    return {
        action.character_id
        for action in game.actions
        if action.character_id is not None and _denies(settings, action, team)
    }


# One function per Game Rule returns exactly the causes that produce its
# Violation (ADR-0009, amended 2026-11-29). The Violation exists iff the list is
# non-empty, and its fingerprint hashes that same list, so the check and the
# fingerprint can never disagree. ``game`` holds the actions before ``action``.


def _disabled_character_causes(
    settings: RuleSnapshot, games: Sequence[Game], game: Game, action: DraftAction
) -> list[Cause]:
    """Picking a Disabled Character (banning one is a Wasted Ban)."""
    if action.kind == "pick" and action.character_id in settings.disabled_characters:
        return [("disabled_character", action.character_id)]
    return []


def _fearless_lock_causes(
    settings: RuleSnapshot, games: Sequence[Game], game: Game, action: DraftAction
) -> list[Cause]:
    """Picking a Character locked for the picking Team."""
    if action.kind != "pick" or action.character_id is None:
        return []
    return _lock_causes(settings, games, game.number, action.team_id, action.character_id)


def _wasted_ban_causes(
    settings: RuleSnapshot, games: Sequence[Game], game: Game, action: DraftAction
) -> list[Cause]:
    """Banning a Character the opponent cannot pick in this Game anyway (CONTEXT.md).

    Causes for the rest of the Series: the opponent's Fearless Lock and the
    Disabled List. In-Game causes count only under mirroring (earlier bans and
    the opponent's picks); without it a repetition is ``duplicate_character``'s.
    Each is added only when present, so a Wasted Ban caused only by a Fearless
    Lock keeps the fingerprint stored before this rule widened (2026-11-28).
    """
    character = action.character_id
    if action.kind != "ban" or character is None:
        return []
    opponent = _opponent(action.team_id)
    causes = _lock_causes(settings, games, game.number, opponent, character)
    if settings.rule_settings.same_character_twice == "allow":
        causes += [
            (game.id, a.model_dump())
            for a in game.actions
            if a.character_id == character and _denies(settings, a, opponent)
        ]
    if character in settings.disabled_characters:
        causes.append(("disabled_character", character))
    return causes


def _duplicate_character_causes(
    settings: RuleSnapshot, games: Sequence[Game], game: Game, action: DraftAction
) -> list[Cause]:
    """A Character repeated in this Game: without mirroring any earlier occurrence;
    with it, for a pick only, an earlier ban or the same Team's earlier pick."""
    mirroring = settings.rule_settings.same_character_twice == "allow"
    if mirroring and action.kind != "pick":
        return []
    return [
        (game.id, a.model_dump())
        for a in game.actions
        if a.character_id == action.character_id
        and (not mirroring or a.kind == "ban" or a.team_id == action.team_id)
    ]


_RULE_CAUSES: dict[
    str, Callable[[RuleSnapshot, Sequence[Game], Game, DraftAction], list[Cause]]
] = {
    "disabled_character": _disabled_character_causes,
    "fearless_lock": _fearless_lock_causes,
    "wasted_ban": _wasted_ban_causes,
    "duplicate_character": _duplicate_character_causes,
}
GAME_RULES = frozenset(_RULE_CAUSES)


def _causes(
    settings: RuleSnapshot, rule: str, games: Sequence[Game], game: Game, action: DraftAction
) -> list[Cause]:
    if action.character_id is None:
        return []
    return _RULE_CAUSES[rule](settings, games, game, action)


def _violated(
    settings: RuleSnapshot, games: Sequence[Game], game: Game, action: DraftAction
) -> dict[str, list[Cause]]:
    """Each Game Rule ``action`` breaks, in rule order, with exactly its causes.

    A Wasted Ban is a Violation only under ``banning_locked: reject``; under
    ``warn`` the same causes give a notice instead (``_wasted_ban_notice``).
    """
    violated = {}
    for rule in _RULE_CAUSES:
        causes = _causes(settings, rule, games, game, action)
        if causes and (rule != "wasted_ban" or settings.rule_settings.banning_locked == "reject"):
            violated[rule] = causes
    return violated


def _wasted_ban_notice(
    settings: RuleSnapshot, games: Sequence[Game], game: Game, action: DraftAction
) -> bool:
    return settings.rule_settings.banning_locked == "warn" and bool(
        _causes(settings, "wasted_ban", games, game, action)
    )


def _fingerprint(rule: str, action: DraftAction, causes: Sequence[Cause]) -> str:
    """The hash an Acknowledgement stores: its rule, action and exact causes."""
    payload = {"rule": rule, "action": action.model_dump(), "causes": list(causes)}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def _base_state(
    settings: RuleSnapshot, catalog: Sequence[Character], games: Sequence[Game], game: Game
) -> DraftState:
    teams: tuple[TeamId, TeamId] = ("A", "B")
    locked = _locks(settings, games, game.number)
    index = len(game.actions)
    complete = draft_complete(settings, game)
    # Everything still needed to reach Closed: every pick turn in the Draft
    # Order, recorded or not, needs its Player Assignment. A stored winner that
    # does not count yet is shown as a note, not as missing (amended 2026-11-27).
    assigned = {a.turn_index for a in game.player_assignments}
    recorded_picks = {a.turn_index for a in game.actions if a.kind == "pick"}
    pick_turns = {i for i, t in enumerate(settings.draft_order.turns) if t.kind == "pick"}
    missing = []
    if not complete:
        missing.append("draft")
    if game.winner is None:
        missing.append("winner")
    if not pick_turns <= assigned & recorded_picks:
        missing.append("player_assignments")
    next_turn = None
    if index < len(settings.draft_order.turns) and not game.voided:
        turn = settings.draft_order.turns[index]
        team = _turn_owner(game, turn)
        if team is not None:
            next_turn = NextTurn(index=index, team_id=team, kind=turn.kind)
    state = DraftState(
        status=(
            "Voided"
            if game.voided
            else "Drafting"
            if not complete
            else "Drafted"
            if missing
            else "Closed"
        ),
        result_pending=complete and game.winner is None and not game.voided,
        missing=() if game.voided else tuple(missing),
        disabled_characters=settings.disabled_characters,
        retired_characters=tuple(sorted(c.id for c in catalog if c.retired)),
        locks={team: tuple(sorted(locked[team])) for team in teams},
        available={},
        next_turn=next_turn,
        complete=complete,
    )
    available = {
        team: tuple(
            sorted(
                c.id
                for c in catalog
                if c.id not in state.unavailable_for_series(team)
                | _unusable_in_game(settings, game, team)
            )
        )
        for team in teams
    }
    return state.model_copy(update={"available": available})


def derive_player_pool(
    state: DraftState, team_id: TeamId, declared_pool: Sequence[str]
) -> PlayerPool:
    """A Player's pools follow Team availability, whoever played each Character.

    Remaining excludes what the Team cannot use for the rest of the Series:
    Fearless Locks, the Disabled List and Retired Characters. The current
    Game's own bans and picks reduce Available Now only.
    """
    return PlayerPool(
        remaining=tuple(sorted(set(declared_pool) - state.unavailable_for_series(team_id))),
        available_now=tuple(sorted(set(declared_pool) & set(state.available[team_id]))),
    )


def validate_action(
    settings: RuleSnapshot,
    catalog: Sequence[Character],
    games: Sequence[Game],
    game: Game,
    action: "DraftAction",
) -> str | None:
    """Return the first Game Rule rejection without recording an action."""
    return next(iter(_violated(settings, games, game, action)), None)


def structural_error(
    settings: RuleSnapshot, catalog: Sequence[Character], game: Game, action: DraftAction
) -> str | None:
    """The Structural Invariants of one Draft Action in its turn (ADR-0009).

    Live entry, corrections and copied Replay drafts share this check, and it is
    never overridden. ``game`` holds the Draft Actions recorded before this one.
    The action fills the next turn (one Draft Action per turn), the turn exists
    in the Draft Order and belongs to the action's Team and kind, a pick is not
    skipped, and the Character is in the Character Catalog. A Retired Character
    is in the Catalog, so it passes here; only a new entry refuses it (see
    ``check_entry``).
    """
    turns = settings.draft_order.turns
    if action.turn_index != len(game.actions) or not 0 <= action.turn_index < len(turns):
        return "invalid_turn"
    turn = turns[action.turn_index]
    if _turn_owner(game, turn) != action.team_id or action.kind != turn.kind:
        return "invalid_turn"
    if action.character_id is None:
        return "cannot_skip_pick" if action.kind == "pick" else None
    if not any(c.id == action.character_id for c in catalog):
        return "unknown_character"
    return None


def check_entry(
    settings: RuleSnapshot,
    catalog: Sequence[Character],
    games: Sequence[Game],
    game: Game,
    action: DraftAction,
) -> str | None:
    """Structural checks always precede overridable Game Rules."""
    if game.voided:
        return "game_voided"
    if draft_complete(settings, game):
        return "draft_complete"
    error = structural_error(settings, catalog, game, action)
    if error is not None or action.character_id is None:
        return error
    # A Retired Character is never offered for a new entry (BS-015, CONTEXT.md).
    if any(c.id == action.character_id and c.retired for c in catalog):
        return "unknown_character"
    return validate_action(settings, catalog, games, game, action)


def record_entry(
    settings: RuleSnapshot,
    catalog: Sequence[Character],
    games: Sequence[Game],
    game: Game,
    action: DraftAction,
    reason: OverrideReason | None = None,
) -> Game:
    error = check_entry(settings, catalog, games, game, action)
    if error and (error not in GAME_RULES or reason is None):
        raise ValueError(error)
    acknowledgements = game.acknowledgements
    for rule, causes in _violated(settings, games, game, action).items():
        if reason is not None:
            acknowledgements += (
                Acknowledgement(
                    turn_index=action.turn_index,
                    rule=rule,
                    fingerprint=_fingerprint(rule, action, causes),
                    reason=reason,
                    rules_version=RULES_VERSION,
                ),
            )
    return game.model_copy(
        update={"actions": game.actions + (action,), "acknowledgements": acknowledgements}
    )


def derive_state(
    settings: RuleSnapshot, catalog: Sequence[Character], games: Sequence[Game], game: Game
) -> DraftState:
    state = _base_state(settings, catalog, games, game)
    violations = []
    notices = []
    for index, action in enumerate(game.actions):
        prefix = game.model_copy(update={"actions": game.actions[:index]})
        for rule, causes in _violated(settings, games, prefix, action).items():
            fingerprint = _fingerprint(rule, action, causes)
            acknowledgement = next(
                (
                    a
                    for a in game.acknowledgements
                    if a.turn_index == action.turn_index
                    and a.rule == rule
                    and a.fingerprint == fingerprint
                ),
                None,
            )
            violations.append(
                Violation(
                    turn_index=action.turn_index,
                    rule=rule,
                    status="acknowledged" if acknowledgement else "open",
                    reason=acknowledgement.reason if acknowledgement else None,
                    carried_from=acknowledgement.carried_from if acknowledgement else (),
                    migrated_from=acknowledgement.migrated_from if acknowledgement else None,
                )
            )
        if _wasted_ban_notice(settings, games, prefix, action):
            notices.append(Notice(turn_index=action.turn_index, rule="wasted_ban"))
    counts: dict[str, int] = {}
    for recorded in games:
        for ack in recorded.acknowledgements:
            if ack.reason.category == "profile_mismatch":
                counts[ack.rule] = counts.get(ack.rule, 0) + 1
    return state.model_copy(
        update={
            "violations": tuple(violations),
            "notices": tuple(notices),
            "profile_update_hints": tuple(
                sorted(rule for rule, count in counts.items() if count >= 2)
            ),
        }
    )


def correct_action(
    settings: RuleSnapshot,
    catalog: Sequence[Character],
    game: Game,
    turn_index: int,
    character_id: str | None,
) -> Game:
    """Replace one recorded Character; Game Rules never block corrections."""
    index = next((i for i, a in enumerate(game.actions) if a.turn_index == turn_index), None)
    if index is None:
        raise ValueError("action_not_found")
    action = game.actions[index]
    replacement = action.model_copy(update={"character_id": character_id})
    earlier = game.model_copy(update={"actions": game.actions[:index]})
    error = structural_error(settings, catalog, earlier, replacement)
    if error is not None:
        raise ValueError(error)
    return game.model_copy(
        update={"actions": tuple(replacement if a == action else a for a in game.actions)}
    )


def acknowledge_violation(
    settings: RuleSnapshot,
    catalog: Sequence[Character],
    games: Sequence[Game],
    game: Game,
    turn_index: int,
    rule: str,
    reason: OverrideReason,
) -> Game:
    """Remember the currently broken rule, action and cause without changing it."""
    for index, action in enumerate(game.actions):
        if action.turn_index != turn_index:
            continue
        prefix = game.model_copy(update={"actions": game.actions[:index]})
        violated = _violated(settings, games, prefix, action)
        if rule not in violated:
            break
        acknowledgement = Acknowledgement(
            turn_index=turn_index,
            rule=rule,
            fingerprint=_fingerprint(rule, action, violated[rule]),
            reason=reason,
            rules_version=RULES_VERSION,
        )
        return game.model_copy(
            update={
                "acknowledgements": (acknowledgement,) + game.acknowledgements,
            }
        )
    raise ValueError("violation_not_found")


def clear_action(games: Sequence[Game], game: Game, turn_index: int) -> Game:
    """Remove only the most recent action of the current Game.

    A voided current Game has nothing to clear; earlier Games are corrected by
    replacement (ADR-0008, amended 2026-11-27).
    """
    current = current_game(games)
    if (
        current is None
        or current.id != game.id
        or game.voided
        or not game.actions
        or game.actions[-1].turn_index != turn_index
    ):
        raise ValueError("cannot_clear_action")
    return game.model_copy(update={"actions": game.actions[:-1]})


def void_game(games: Sequence[Game], game: Game) -> Game:
    """Void only the current Game (ADR-0034, amended 2026-11-27).

    Voiding an earlier Game while a later one exists would change the Series'
    numbering and the Fearless Locks of the Game in progress.
    """
    current = current_game(games)
    if current is None or current.id != game.id:
        raise ValueError("void_not_current")
    return game.model_copy(update={"voided": True})


def create_replay(
    settings: RuleSnapshot,
    catalog: Sequence[Character],
    games: Sequence[Game],
    source: Game,
    identifier: str,
    choice: str,
    prefill: Game | None = None,
) -> Game:
    """Create a linked attempt; copied Game Rules flag, structural failures reject.

    The First Selection holder is left for the caller to record as the analyst
    sent it; a pre-fill is for display only and is never applied here.
    """
    error = replay_block(settings, games, source)
    if error is not None:
        raise ValueError(error)
    if choice not in {"copy_draft", "new_draft"}:
        raise ValueError("replay_choice_required")
    template = prefill or source
    replay = Game(
        id=identifier,
        number=source.number,
        replay_of=source.id,
        assignments=template.assignments,
        patch=template.patch,
        lineups=template.lineups,
    )
    if choice == "new_draft":
        return replay
    # Draft Positions are editable, but not together with a copied draft
    # (ADR-0034, amended 2026-11-27): the copied turns belong to the source's.
    if _draft_positions(replay) != _draft_positions(source):
        raise ValueError("copy_requires_same_draft_positions")
    for action in source.actions:
        error = structural_error(settings, catalog, replay, action)
        if error is not None:
            raise ValueError(error)
        original_prefix = source.model_copy(update={"actions": source.actions[: action.turn_index]})
        mapped_prefix = original_prefix.model_copy(update={"id": replay.id})
        acknowledgements = replay.acknowledgements
        for rule, causes in _violated(settings, games, replay, action).items():
            in_source = _fingerprint(
                rule, action, _causes(settings, rule, games, original_prefix, action)
            )
            original = next(
                (
                    a
                    for a in source.acknowledgements
                    if a.turn_index == action.turn_index
                    and a.rule == rule
                    and a.fingerprint == in_source
                ),
                None,
            )
            fingerprint = _fingerprint(rule, action, causes)
            if original is not None and fingerprint == _fingerprint(
                rule, action, _causes(settings, rule, games, mapped_prefix, action)
            ):
                acknowledgements += (
                    Acknowledgement(
                        turn_index=action.turn_index,
                        rule=rule,
                        fingerprint=fingerprint,
                        reason=original.reason,
                        rules_version=RULES_VERSION,
                        # Provenance is a chain: a migrated origin travels too.
                        migrated_from=original.migrated_from,
                        carried_from=original.carried_from
                        + (
                            CarriedAcknowledgement(
                                game_id=source.id,
                                game_number=source.number,
                                fingerprint=original.fingerprint,
                            ),
                        ),
                    ),
                )
        replay = replay.model_copy(
            update={
                "actions": replay.actions + (action,),
                "acknowledgements": acknowledgements,
            }
        )
    return replay


def _draft_positions(game: Game) -> dict[TeamId, str]:
    return {a.team_id: a.position for a in game.assignments}


def propose_settings(series: Series, settings: RuleSnapshot) -> Series:
    """Check an explicit rule amendment without mutating the recorded Series (BS-013)."""
    if sum(not game.voided for game in series.games) > settings.series_format.games:
        raise ValueError("series_format_too_small")
    if settings.draft_order != series.rule_snapshot.draft_order:
        for game in series.games:
            for action in game.actions:
                if not 0 <= action.turn_index < len(settings.draft_order.turns):
                    raise ValueError("incompatible_draft_order")
                turn = settings.draft_order.turns[action.turn_index]
                if turn.kind != action.kind or _turn_owner(game, turn) != action.team_id:
                    raise ValueError("incompatible_draft_order")
    return series.model_copy(update={"rule_snapshot": settings})


def _violations(series: Series, catalog: Sequence[Character]) -> set[ImpactViolation]:
    found = set()
    for game in series.games:
        characters = {a.turn_index: a.character_id for a in game.actions}
        for violation in derive_state(series.rule_snapshot, catalog, series.games, game).violations:
            found.add(
                ImpactViolation(
                    game_id=game.id,
                    game_number=game.number,
                    turn_index=violation.turn_index,
                    rule=violation.rule,
                    character_id=characters.get(violation.turn_index),
                )
            )
    return found


def _current_state(series: Series, catalog: Sequence[Character]) -> DraftState:
    """The Series' current Game state; before any Game, that of an empty Game 1."""
    game = current_game(series.games) or Game(id="", number=1, assignments=())
    return _base_state(series.rule_snapshot, catalog, series.games, game)


def settings_impact(
    before: Series,
    after: Series,
    catalog: Sequence[Character],
    pools: Sequence[SeriesPool],
) -> SettingsImpact:
    """Compare a Series with its proposed amendment (BS-013, ADR-0013 amendment).

    Violations are matched by Game, turn and Game Rule. Each supplied Player is
    listed when their Remaining Pool (what is left for the rest of the Series, as
    of the current Game, by ``derive_player_pool``) changes, whether or not they
    are in a Lineup.
    """
    old, new = _violations(before, catalog), _violations(after, catalog)
    was_state, now_state = _current_state(before, catalog), _current_state(after, catalog)

    def ordered(violations: set[ImpactViolation]) -> tuple[ImpactViolation, ...]:
        return tuple(sorted(violations, key=lambda v: (v.game_number, v.game_id, v.turn_index, v.rule)))

    changes = []
    for pool in pools:
        was = derive_player_pool(was_state, pool.team_id, pool.declared).remaining
        now = derive_player_pool(now_state, pool.team_id, pool.declared).remaining
        if was != now:
            changes.append(
                RemainingChange(player_id=pool.player_id, team_id=pool.team_id, before=was, after=now)
            )
    return SettingsImpact(
        violations_created=ordered(new - old),
        violations_cleared=ordered(old - new),
        remaining_changes=tuple(changes),
        progress_before=derive_progress(before.rule_snapshot, before.games),
        progress_after=derive_progress(after.rule_snapshot, after.games),
    )


def migrate_disabled_ban_acknowledgements(
    series: Series,
) -> tuple[Series, tuple[AcknowledgementMigration, ...]]:
    """Turn Disabled-ban Acknowledgements into wasted-ban ones (store schema 12).

    PR #38 stored a ban of a Disabled Character as ``disabled_character``; it is
    now a wasted ban (ADR-0016, amended 2026-11-28). An Acknowledgement is
    migrated only while its fingerprint still matches that legacy fingerprint
    for the current action on its turn: it keeps its reason, takes the
    wasted-ban fingerprint of the same action and cause (that Character being
    Disabled), and records ``migrated_from``. One that no longer matches, or
    whose turn has no Draft Action, is kept unchanged. Every case is reported.
    """
    games = []
    report = []
    for game in series.games:
        acknowledgements = []
        for acknowledgement in game.acknowledgements:
            if acknowledgement.rule != "disabled_character":
                acknowledgements.append(acknowledgement)
                continue
            index = next(
                (i for i, a in enumerate(game.actions) if a.turn_index == acknowledgement.turn_index),
                None,
            )
            action = game.actions[index] if index is not None else None
            if action is not None and action.kind != "ban":
                acknowledgements.append(acknowledgement)  # A Disabled pick keeps its rule.
                continue
            outcome: MigrationOutcome = "kept_no_action"
            if action is not None and action.character_id is None:
                outcome = "kept_not_matching"  # The ban was corrected to a skip since.
            elif action is not None and action.character_id is not None and index is not None:
                disabled = dict.fromkeys(
                    (*series.rule_snapshot.disabled_characters, action.character_id)
                )
                settings = series.rule_snapshot.model_copy(
                    update={"disabled_characters": tuple(disabled)}
                )
                prefix = game.model_copy(update={"actions": game.actions[:index]})
                # The format PR #38 stored, frozen here: rule, action, Disabled cause.
                legacy = _fingerprint(
                    "disabled_character", action, [("disabled_character", action.character_id)]
                )
                outcome = "kept_not_matching"
                if acknowledgement.fingerprint == legacy:
                    outcome = "migrated"
                    acknowledgement = acknowledgement.model_copy(
                        update={
                            "rule": "wasted_ban",
                            "fingerprint": _fingerprint(
                                "wasted_ban",
                                action,
                                _causes(settings, "wasted_ban", series.games, prefix, action),
                            ),
                            "migrated_from": "disabled_character",
                            "rules_version": RULES_VERSION,
                        }
                    )
            report.append(
                AcknowledgementMigration(
                    game_id=game.id,
                    game_number=game.number,
                    turn_index=acknowledgement.turn_index,
                    outcome=outcome,
                )
            )
            acknowledgements.append(acknowledgement)
        games.append(game.model_copy(update={"acknowledgements": tuple(acknowledgements)}))
    return series.model_copy(update={"games": tuple(games)}), tuple(report)


def _current_fingerprint(
    series: Series, games: Sequence[Game], game_id: str, turn_index: int, rule: str
) -> str | None:
    """The fingerprint of ``rule``'s Violation at that turn in ``games``, if it exists."""
    game = next((g for g in games if g.id == game_id), None)
    if game is None:
        return None
    index = next((i for i, a in enumerate(game.actions) if a.turn_index == turn_index), None)
    if index is None:
        return None
    action = game.actions[index]
    prefix = game.model_copy(update={"actions": game.actions[:index]})
    causes = _causes(series.rule_snapshot, rule, games, prefix, action)
    return _fingerprint(rule, action, causes) if causes else None


def _undo(games: Sequence[Game], game_id: str, edit: ActionEdit) -> tuple[Game, ...]:
    """``games`` as they were before one recorded correction or clear."""
    undone = []
    for game in games:
        if game.id == game_id:
            kept = tuple(a for a in game.actions if a.turn_index != edit.before.turn_index)
            actions = tuple(sorted((*kept, edit.before), key=lambda a: a.turn_index))
            game = game.model_copy(update={"actions": actions})
        undone.append(game)
    return tuple(undone)


def _explained_by_correction(
    series: Series, game_id: str, acknowledgement: Acknowledgement
) -> bool:
    """Whether undoing the Series' recorded corrections, latest first, makes the
    Acknowledgement's fingerprint match its Violation again."""
    edits = sorted(
        ((edit.recorded_at, game.id, edit) for game in series.games for edit in game.edit_history),
        key=lambda entry: entry[0],
        reverse=True,
    )
    games: tuple[Game, ...] = series.games
    for _, edited_game, edit in edits:
        games = _undo(games, edited_game, edit)
        fingerprint = _current_fingerprint(
            series, games, game_id, acknowledgement.turn_index, acknowledgement.rule
        )
        if fingerprint == acknowledgement.fingerprint:
            return True
    return False


def lapsed_acknowledgements(
    series: Series, catalog: Sequence[Character]
) -> tuple[LapsedAcknowledgement, ...]:
    """Stored Acknowledgements that no longer apply, whatever the cause.

    Each has the same turn and rule as an Open Violation whose causes it no longer
    matches. Nothing is rewritten (ADR-0009, amended 2026-11-29). The cause is
    named when known: a recorded correction explains it, or it was stored under an
    earlier ``RULES_VERSION``.
    """
    found = []
    for game in series.games:
        state = derive_state(series.rule_snapshot, catalog, series.games, game)
        for violation in state.violations:
            if violation.status != "open":
                continue
            stored = next(
                (
                    a
                    for a in game.acknowledgements
                    if a.turn_index == violation.turn_index and a.rule == violation.rule
                ),
                None,
            )
            fingerprint = _current_fingerprint(
                series, series.games, game.id, violation.turn_index, violation.rule
            )
            if stored is None or fingerprint is None:
                continue
            cause: Literal["rules_update", "correction"] | None = None
            if _explained_by_correction(series, game.id, stored):
                cause = "correction"
            elif stored.rules_version < RULES_VERSION:
                cause = "rules_update"
            found.append(
                LapsedAcknowledgement(
                    series_id=series.id,
                    game_id=game.id,
                    game_number=game.number,
                    replay=game.replay_of is not None,
                    turn_index=violation.turn_index,
                    rule=violation.rule,
                    reason=stored.reason,
                    cause=cause,
                    violation_fingerprint=fingerprint,
                )
            )
    return tuple(found)


def violation_fingerprint(
    series: Series, game_id: str, turn_index: int, rule: str
) -> str | None:
    """The current fingerprint of a Violation, or None when it no longer exists."""
    return _current_fingerprint(series, series.games, game_id, turn_index, rule)
