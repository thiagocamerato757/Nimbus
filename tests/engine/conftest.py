from pathlib import Path

import pytest

from nimbus.models import Assignment, DraftAction, Game
from nimbus.profiles import DEFAULT_PROFILE_DIR, load_profiles

TEST_PROFILE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "profiles"


@pytest.fixture(
    scope="session",
    autouse=True,
    params=[
        pytest.param((DEFAULT_PROFILE_DIR, "league-of-legends"), id="league-of-legends"),
        pytest.param((TEST_PROFILE_DIR, "synthetic-deadlock"), id="synthetic-deadlock"),
    ],
)
def profile(request):
    directory, identifier = request.param
    return load_profiles(directory)[identifier]


@pytest.fixture(scope="session")
def opening_ban_teams(profile):
    # Independent worked examples: LoL alternates, DS-004 groups A, BB, AA, B.
    return {
        "league-of-legends": ("A", "B", "A", "B", "A", "B"),
        "synthetic-deadlock": ("A", "B", "B", "A", "A", "B"),
    }[profile.id]


@pytest.fixture(scope="session")
def assignments(profile):
    return (
        Assignment(team_id="A", side=profile.sides[1], position="first"),
        Assignment(team_id="B", side=profile.sides[0], position="second"),
    )


@pytest.fixture(scope="session")
def character_ids(profile):
    return tuple(character.id for character in profile.catalog if not character.retired)


@pytest.fixture(scope="session")
def first_pick_index(profile):
    return next(
        i for i, turn in enumerate(profile.snapshot().draft_order.turns) if turn.kind == "pick"
    )


@pytest.fixture(scope="session")
def previous_pick(assignments, character_ids, first_pick_index):
    return Game(
        id="earlier",
        number=1,
        assignments=assignments,
        actions=(
            DraftAction(
                turn_index=first_pick_index,
                team_id="A",
                kind="pick",
                character_id=character_ids[0],
            ),
        ),
    )


@pytest.fixture(scope="session")
def owned_turn(assignments):
    """The first turn after ``after`` of ``kind`` that ``team`` owns in the Draft Order."""
    owner = {a.position: a.team_id for a in assignments}

    def find(settings, kind, team, after=-1):
        return next(
            index
            for index, turn in enumerate(settings.draft_order.turns)
            if index > after and turn.kind == kind and owner[turn.position] == team
        )

    return find


@pytest.fixture(scope="session")
def drafted(profile, assignments, character_ids):
    """Enter a Game turn by turn, each action by the Team that owns its turn.

    ``chosen`` maps turn indexes to Characters; earlier bans are skipped and
    earlier picks take filler Characters from the end of the Catalog, so every
    action passes live entry (``record_entry``) without an Override.
    """
    from nimbus.engine import record_entry

    owner = {a.position: a.team_id for a in assignments}

    def build(settings, games, number, chosen, catalog=None, upto=None):
        """Enter turns ``0`` to ``upto - 1`` (default: through the last chosen turn)."""
        catalog = catalog or profile.catalog
        fillers = iter(c for c in reversed(character_ids) if c not in chosen.values())
        game = Game(id=f"game-{number}", number=number, assignments=assignments)
        length = max(chosen) + 1 if upto is None else upto
        for index, turn in enumerate(settings.draft_order.turns[:length]):
            character = chosen.get(index, next(fillers) if turn.kind == "pick" else None)
            action = DraftAction(
                turn_index=index,
                team_id=owner[turn.position],
                kind=turn.kind,
                character_id=character,
            )
            game = record_entry(settings, catalog, [*games, game], game, action)
        return game

    return build


@pytest.fixture(scope="session")
def next_entry(assignments):
    """The Draft Action for ``game``'s next turn, by the Team that owns it."""
    owner = {a.position: a.team_id for a in assignments}

    def build(settings, game, character_id):
        index = len(game.actions)
        turn = settings.draft_order.turns[index]
        return DraftAction(
            turn_index=index, team_id=owner[turn.position], kind=turn.kind, character_id=character_id
        )

    return build
