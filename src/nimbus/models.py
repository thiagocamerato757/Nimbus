"""Values shared by the profile, pure engine and API boundaries."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

TeamId = Literal["A", "B"]
Position = Literal["first", "second"]
ActionKind = Literal["ban", "pick"]
FirstSelectionDefault = Literal["none", "loser", "winner", "alternate"]


class Value(BaseModel):
    model_config = ConfigDict(frozen=True)


class Character(Value):
    id: str
    name: str
    aliases: tuple[str, ...] = ()
    retired: bool = False


class Turn(Value):
    position: Position
    kind: ActionKind


class DraftOrder(Value):
    id: str
    name: str
    turns: tuple[Turn, ...]


class RuleSettings(Value):
    banning_locked: Literal["allow", "warn", "reject"]
    same_character_twice: Literal["allow", "reject"]
    voided_games_count: bool


class Fearless(Value):
    id: Literal["off", "soft", "hard", "custom"] = "hard"
    lock_reach: Literal["none", "picking_team", "both_teams"] = "both_teams"
    lock_sources: Literal["picks", "picks_and_bans"] = "picks"

    @model_validator(mode="after")
    def check_combination(self) -> "Fearless":
        if self.lock_reach == "picking_team" and self.lock_sources == "picks_and_bans":
            raise ValueError(
                "picking_team with picks_and_bans is not a defined Fearless combination"
            )
        preset = {
            ("none", "picks"): "off",
            ("picking_team", "picks"): "soft",
            ("both_teams", "picks"): "hard",
        }.get((self.lock_reach, self.lock_sources), "custom")
        object.__setattr__(self, "id", preset)
        return self


class SeriesFormat(Value):
    kind: Literal["best_of", "fixed_length"] = "best_of"
    games: int = Field(default=5, strict=True, gt=0)

    @model_validator(mode="after")
    def check_odd(self) -> "SeriesFormat":
        if self.kind == "best_of" and self.games % 2 == 0:
            raise ValueError("Best-of requires an odd number of Games")
        return self


class RuleSnapshot(Value):
    disabled_characters: tuple[str, ...] = ()
    sides: tuple[str, str] | None = None
    sides_coupled: bool = False
    first_pick_side: str | None = None
    default_first_selection_holder: FirstSelectionDefault = "none"
    draft_order: DraftOrder
    rule_settings: RuleSettings
    fearless: Fearless = Fearless()
    series_format: SeriesFormat = SeriesFormat()


class RosterTeam(Value):
    id: str
    name: str


class Player(Value):
    declared_pools: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    id: str
    name: str
    usual_role: str | None = None
    current_team_id: str | None = None


class Team(Value):
    id: TeamId
    name: str
    roster_id: str | None = None


class Assignment(Value):
    team_id: TeamId
    side: str
    position: Position


class OverrideReason(Value):
    category: Literal["official_ruling", "profile_mismatch", "earlier_entry_wrong", "other"]
    note: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def require_other_note(self) -> "OverrideReason":
        if self.category == "other" and not (self.note or "").strip():
            raise ValueError("Other requires a note")
        return self


class CarriedAcknowledgement(Value):
    game_id: str
    game_number: int
    fingerprint: str


class Acknowledgement(Value):
    turn_index: int
    rule: str
    fingerprint: str
    carried_from: tuple[CarriedAcknowledgement, ...] = Field(default=(), exclude_if=lambda v: not v)
    # The rule this Acknowledgement was stored under before a schema migration.
    migrated_from: str | None = Field(default=None, exclude_if=lambda v: v is None)
    # The engine's RULES_VERSION when this fingerprint was computed; 1 before it existed.
    rules_version: int = Field(default=1, exclude_if=lambda v: v == 1)
    reason: OverrideReason


MigrationOutcome = Literal["migrated", "kept_not_matching", "kept_no_action"]


class AcknowledgementMigration(Value):
    """What a schema migration did with one stored Acknowledgement."""

    game_id: str
    game_number: int
    turn_index: int
    outcome: MigrationOutcome


class LapsedAcknowledgement(Value):
    """A stored Acknowledgement that no longer applies: its Violation is Open again.

    ``cause`` is known when undoing recorded corrections makes it apply again
    ("correction") or when it was stored under an earlier rules version
    ("rules_update"). ``violation_fingerprint`` identifies the Violation as it is now.
    """

    series_id: str
    game_id: str
    game_number: int
    replay: bool
    turn_index: int
    rule: str
    reason: OverrideReason
    cause: Literal["rules_update", "correction"] | None
    violation_fingerprint: str


class Violation(Value):
    carried_from: tuple[CarriedAcknowledgement, ...] = Field(default=(), exclude_if=lambda v: not v)
    migrated_from: str | None = Field(default=None, exclude_if=lambda v: v is None)
    turn_index: int
    rule: str
    status: Literal["open", "acknowledged"]
    reason: OverrideReason | None = None


class Notice(Value):
    turn_index: int
    rule: str


class DraftAction(Value):
    turn_index: int
    team_id: TeamId
    kind: ActionKind
    character_id: str | None


class ActionEdit(Value):
    recorded_at: str
    before: DraftAction
    after: DraftAction | None


class PlayerAssignment(Value):
    turn_index: int
    player_id: str


def empty_lineups() -> dict[TeamId, tuple[str, ...]]:
    return {"A": (), "B": ()}


class Game(Value):
    first_selection_holder: TeamId | None = None
    first_selection_choice: Literal["side", "draft_position"] | None = None
    replay_of: str | None = None
    winner: TeamId | None = None
    voided: bool = False
    player_assignments: tuple[PlayerAssignment, ...] = ()
    lineups: dict[TeamId, tuple[str, ...]] = Field(default_factory=empty_lineups)
    patch: str | None = None
    id: str
    number: int
    assignments: tuple[Assignment, ...]
    actions: tuple[DraftAction, ...] = ()
    acknowledgements: tuple[Acknowledgement, ...] = ()
    edit_history: tuple[ActionEdit, ...] = ()


class Series(Value):
    patch: str | None = None
    record_type: Literal["official", "scrim"] = "official"
    id: str
    profile_id: str
    teams: tuple[Team, ...]
    our_team: TeamId | None
    rule_snapshot: RuleSnapshot
    games: tuple[Game, ...] = ()


class NextTurn(Value):
    index: int
    team_id: TeamId
    kind: ActionKind


class PlayerPool(Value):
    remaining: tuple[str, ...]
    available_now: tuple[str, ...]


class DraftState(Value):
    # Each reason a Character is unavailable for the rest of the Series stays a
    # separate field (with ``locks``), so the UI can show why.
    disabled_characters: tuple[str, ...] = ()
    retired_characters: tuple[str, ...] = ()
    status: Literal["Drafting", "Drafted", "Closed", "Voided"] = "Drafting"
    result_pending: bool = False
    missing: tuple[str, ...] = ()
    locks: dict[TeamId, tuple[str, ...]]
    available: dict[TeamId, tuple[str, ...]]
    next_turn: NextTurn | None
    complete: bool
    violations: tuple[Violation, ...] = ()
    notices: tuple[Notice, ...] = ()
    profile_update_hints: tuple[str, ...] = ()

    def unavailable_for_series(self, team: TeamId) -> frozenset[str]:
        """What ``team`` cannot use for the rest of the Series: its Fearless Locks,
        the Disabled List and Retired Characters. Remaining excludes all of it."""
        return frozenset(
            (*self.locks[team], *self.disabled_characters, *self.retired_characters)
        )


class GameView(Game):
    first_selection_prefill: TeamId | None = None
    player_pools: dict[str, PlayerPool] = Field(default_factory=dict)
    state: DraftState


class SeriesProgress(Value):
    score: dict[TeamId, int]
    pending_results: tuple[int, ...]
    ended: bool
    can_start_next: bool
    deciding_game: int | None = None
    games_past_decision: tuple[int, ...] = ()


class SeriesView(Series):
    next_first_selection_holder: TeamId | None = None
    progress: SeriesProgress
    games: tuple[GameView, ...] = ()


class SeriesPool(Value):
    """A Player's Declared Pool as one Series Team uses it."""

    player_id: str
    team_id: TeamId
    declared: tuple[str, ...]


class ImpactViolation(Value):
    game_id: str
    game_number: int
    turn_index: int
    rule: str
    character_id: str | None


class RemainingChange(Value):
    player_id: str
    team_id: TeamId
    before: tuple[str, ...]
    after: tuple[str, ...]


class SettingsImpact(Value):
    """What a proposed rule amendment changes, derived before anything is saved (BS-013)."""

    violations_created: tuple[ImpactViolation, ...]
    violations_cleared: tuple[ImpactViolation, ...]
    remaining_changes: tuple[RemainingChange, ...]
    progress_before: SeriesProgress
    progress_after: SeriesProgress
