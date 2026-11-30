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

An Acknowledgement applies when rule, action and cause match exactly. A Violation's fingerprint therefore contains exactly the causes that produce that Violation, and nothing else. The rule holds by construction, with no exception:

- one function per Game Rule returns the list of causes of its Violation;
- the Violation exists if and only if that list is non-empty;
- the fingerprint is computed from that same list.

A Wasted Ban is a Violation only under `banning_locked: reject`; under `warn` the same list gives a notice instead. The check and the fingerprint never compute causes separately, because that divergence let them disagree. A correction reopens an Acknowledgement only when its own causes change, and independent rules give independent Violations.

- **Fearless Lock:** the earlier-Game actions that create the Lock for the picking Team. Under Fearless Off no action creates a Lock, so none is a cause.
- **Wasted Ban:** the earlier-Game actions that lock the Character for the opponent, and the Disabled List. Only under mirroring, the earlier bans and the opponent's picks of that Character in this Game are causes too.
- **Duplicate:** without mirroring, every earlier occurrence in this Game. With mirroring, and for a pick only: an earlier ban or the same Team's earlier pick. A mirrored pick by the opponent is not a cause.
- **Disabled Character:** for a pick, the Character being on the Disabled List.

Without mirroring, a repetition produces the duplicate Violation, so it stays out of the Wasted Ban's fingerprint. With mirroring, it is a Wasted Ban cause and stays in it.

## Amendment (2026-11-29): a rule change reopens, never rewrites

When a rule change makes a stored Acknowledgement stop matching, its Violation reopens. Nimbus never recomputes stored fingerprints to keep an Acknowledgement acknowledged, so reopening never stores wrong data. The schema-12 migration of Disabled-ban Acknowledgements ([ADR 0016](0016-title-profile-format.md), amended 2026-11-28) predates this policy and stays. No further fingerprint-recomputing migrations are added.

On the first start after a rules update (`RULES_VERSION` in the engine), the UI summarizes the **Acknowledgements that no longer apply**: every stored Acknowledgement whose Violation, with the same turn and rule, is Open again, whatever the cause. Each item names its cause when it is known:

- **correction:** undoing the Series' recorded corrections, latest first, makes the Acknowledgement match again. Such a correction was already explained when it was saved, so this list is a summary.
- **rules update:** the Acknowledgement was stored under an earlier `RULES_VERSION`. Every new Acknowledgement records the version its fingerprint was computed with.

Each newly listed item is logged once. The list survives restarts and is never repeated. Dismissing it stores, for each item, its Violation's fingerprint at that moment. On a later rules update, a dismissed item is listed again only if that fingerprint changed. No earlier version's rule code is kept.
