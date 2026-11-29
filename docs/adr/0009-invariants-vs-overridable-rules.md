# Structural invariants are absolute; game rules can be overridden

Nimbus records what happened on stage, which can contradict the rules it knows because of a league ruling, a wrong earlier entry or a wrong profile. Structural invariants (one Draft Action per turn, the turn exists in the Draft Order, the Character exists in the Character Catalog) can never be overridden. Game rules from the Series' rule settings (taken from the Title profile, [ADR 0013](0013-series-snapshots-rule-settings.md)) reject a live entry but can be overridden with a reason (category and optional note), and corrections are always saved. The resulting Violations are derived, never block or auto-change anything, and are either Open or Acknowledged. The copilot never has an override.

## Considered Options

- Always reject illegal states: corrections would have to be made downstream first.
- Always accept and flag: live typos would go unnoticed.

## Amendment (2026-11-26): what an acknowledgement covers

An acknowledgement stores a fingerprint of the rule, the action and the cause. The Violation is Acknowledged while they match it, and Open if any of them differs and a rule is still broken. If all three match exactly again, for example after a correction is reversed, the acknowledgement applies again. A correction followed by its reversal therefore restores the same derived state.

## Amendment (2026-11-27): duplicate occurrence and correction feedback

When the Series' rules prohibit the same Character more than once in a Game, every occurrence after the first in Draft Order carries the duplicate Violation, regardless of which action was edited or when it was entered. The first occurrence does not carry that duplicate Violation. Saving a correction that creates a Violation on another action immediately explains the affected action, for example, "This correction makes turn 10 a duplicate", so the analyst can connect the edit to the untouched action now flagged.

## Amendment (2026-11-27): a First Selection choice without a holder

A First Selection choice without a holder is malformed data: a choice is something a holder made, so it means nothing on its own. It is a Structural Invariant, not a Game Rule: no league could allow it, and it can never be overridden. It is rejected with `choice_without_holder` at Start Game, Replay and timeline edits, and a database migration clears any such choice already stored, logging each one, so the invariant holds for all stored data. Leaving the holder and the choice empty is still always allowed ([ADR 0006](0006-first-selection-recorded-not-enforced.md)).

## Amendment (2026-11-29): a fingerprint holds exactly its Violation's causes

An Acknowledgement applies when rule, action and cause match exactly, so a Violation's fingerprint contains exactly the causes that produce that Violation, and nothing else. A correction then reopens an Acknowledgement only when its own causes change. Independent rules give independent Violations with independent fingerprints, so acknowledging or reopening one never touches another.

For a repeated Character in a Game:

- Without mirroring (`same_character_twice: reject`), the repetition produces the duplicate Violation. It is left out of the Wasted Ban's fingerprint, which keeps only its Fearless Lock and Disabled List causes. Correcting the first occurrence removes the duplicate and leaves a Wasted Ban caused by the Disabled List acknowledged.
- With mirroring (`allow`), the repetition is itself a Wasted Ban cause and stays in its fingerprint: the earlier bans, and the opponent's picks, of that Character. The banning Team's own pick denies nothing, so it is not a cause.
