# Title profiles are hand-edited YAML, checked at load

The first release has no profile editor. Each Title has a rules file and a separate Character Catalog file (the catalog changes with every new Character, the rules rarely do), both validated when loaded.

- **Rules file:** stable id, display name and format version; display labels for Character and Character Pool; team size and optional Roles; the two Side names, a coupled flag and, if coupled, which Side picks first; default First Selection holder to pre-fill; named Draft Orders and a default; allowed Series Formats and a default; Fearless presets and a default; rule settings for banning a locked Character (allow, warn, reject), the same Character twice in a Game (allow, reject) and whether Voided Games count; default countdown seconds for ban and pick turns; the default number of Games a report covers; the clear-majority threshold for inferring a pick's Role ([ADR 0023](0023-pick-role-resolution.md)); the minimum sample size below which a statistic is low confidence, the game terms with digits allowed in report text ([ADR 0021](0021-numbers-are-code-interpretation-is-ai.md)); the rate change that counts as material for a saved report ([ADR 0025](0025-saved-reports-are-snapshots.md)); the shortlist's band thresholds ([ADR 0026](0026-copilot-shortlist-then-enrichment.md)); and, per language, the game terms left untranslated ([ADR 0024](0024-ai-output-in-english-or-portuguese.md)).
- **Catalog file:** each Character's stable id, display name, aliases and Retired flag. No roles or tags ([ADR 0017](0017-character-roles-derived-from-data.md)).

For rule settings, "reject" means an Override is needed, "warn" accepts with a notice and no Violation, and "allow" is silent. The timer only informs: running out never skips a turn or blocks entry.

## Amendment (2026-11-28): allowing duplicate Characters means mirroring

The developer resolved [#15](https://github.com/thiagocamerato757/Nimbus/issues/15): `same_character_twice: allow` permits opposing Teams to each pick the same Character once, because mirroring is a choice between Teams, never permission to field two copies on one Team. A current pick therefore removes that Character from Available Now for the picking Team and keeps it for the opponent; a current ban removes it for both Teams. A same-Team repeat or a pick of a banned Character still requires the existing duplicate Game Rule Override. Permitting same-Team duplicates would require a separate future setting. Fearless Locks in later Games keep their existing reach and sources, including when both Teams mirrored a Character. The `reject` setting retains its existing behavior.

## Amendment (2026-11-28, PR #38 and #39 reviews): duplicate picks and Wasted Bans

This states exactly what the earlier amendment's duplicate rule means. The `same_character_twice` setting concerns picks. With `allow`, only mirroring is silent: each opposing Team may pick the same Character once, with no Violation and no notice. Two outcomes remain Game Rules, so they are rejected but can be overridden ([ADR 0009](0009-invariants-vs-overridable-rules.md)), and they are never Structural Invariants:

- the same Team picking a Character twice in a Game;
- picking a Character banned earlier in the same Game.

Live entry refuses them without an Override, and an Override records them as Acknowledged Violations (`duplicate_character`). `reject` is unchanged.

A ban is a **Wasted Ban** (CONTEXT.md) when the opponent cannot use the Character in this Game anyway. That covers a Character:

- Fearless-locked for the opponent, for the rest of the Series;
- Disabled, for the rest of the Series;
- only under mirroring, already banned in this Game;
- only under mirroring, already picked by the opponent in this Game (the banning Team's own pick is still available to the opponent).

One rule covers all four, and it follows `banning_locked`, which used to apply only to Fearless-locked Characters. `reject` makes it an overridable Game Rule (`wasted_ban`), `warn` accepts it with a notice and no Violation, and `allow` is silent. Independent rules give independent Violations. With `same_character_twice: reject`, a Character repeated in a Game, bans included, carries the duplicate Violation of the [ADR 0009](0009-invariants-vs-overridable-rules.md) amendment. A repeated ban is also a Wasted Ban when another cause applies (a Fearless Lock or the Disabled List). Each Violation is acknowledged separately. The in-Game repeat alone is left to the duplicate rule, and it is left out of the Wasted Ban's fingerprint ([ADR 0009](0009-invariants-vs-overridable-rules.md), amended 2026-11-29). Picking a Disabled Character always breaks its own Game Rule (`disabled_character`). A Wasted Ban caused only by a Fearless Lock keeps its stored fingerprint, so existing Acknowledgements still apply.

Schema 12 migrates Acknowledgements that PR #38 stored as `disabled_character` on bans, after the usual verified backup ([ADR 0032](0032-sqlite-storage-and-backups.md)). It migrates one only while its stored fingerprint matches the legacy `disabled_character` fingerprint of the current action on its turn. That Acknowledgement becomes `wasted_ban` with the new fingerprint, keeps its reason, records its provenance (`migrated_from: disabled_character`, shown as "migrated from disabled_character") and stays acknowledged.

Two kinds are kept unchanged and never deleted: one that no longer matches (its action was corrected since, including to a skip), and one whose turn has no Draft Action. Every case is logged, as in the orphan First Selection choice migration. Provenance is a chain: a Replay that copies a migrated Acknowledgement carries `migrated_from` alongside `carried_from`.
