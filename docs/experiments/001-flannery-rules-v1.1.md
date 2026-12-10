# Flannery Experiment 001 rules, version 1.1.0

| Field | Value |
|---|---|
| `strategy_id` | `flannery-exp001` |
| `strategy_name` | Flannery Experiment 001 |
| `version` | `1.1.0` |
| Base definition | [Version 1.0.0](001-flannery-rules.md) |
| Source | [BridgeBum: Flannery 2D](https://www.bridgebum.com/flannery_2d.php) |

Version 1.1.0 retains the 2D opening from version 1.0.0 and adds only the
explicitly described opener rebids after responder's artificial, forcing 2NT.
It does not define responder's choice of 2NT or any other response, nor later
continuations.

## Opener rebids after 2NT

The following source-defined shapes map to the stated rebids:

| South shape (S-H-D-C) | Experiment 001 hand condition | Call | Rule ID |
|---|---|---|---|
| 4-5-1-3 | Eligible South hand | 3C | `FLAN-S-2NT-REBID-001` |
| 4-5-3-1 | Eligible South hand | 3D | `FLAN-S-2NT-REBID-002` |
| 4-5-0-4 | Eligible South hand | 4C | `FLAN-S-2NT-REBID-003` |
| 4-5-4-0 | Eligible South hand | 4D | `FLAN-S-2NT-REBID-004` |
| 4-5-2-2 | 11-13 HCP (minimum) | 3H | `FLAN-S-2NT-REBID-005` |
| 4-5-2-2 | 15 HCP (maximum), both minors stopped | 3NT | `FLAN-S-2NT-REBID-006` |
| 4-5-2-2 | 15 HCP (maximum), not both minors stopped | 3S | `FLAN-S-2NT-REBID-007` |

For the implemented “Qx or better” minor-suit stopper check, a minor must
contain at least two cards and at least one Queen, King, or Ace.

The source describes minimum strength as “11 to a bad 14 HCP” and maximum as
“a good 14 - 16 HCP.” It does not distinguish a bad 14 from a good 14.
Experiment 001 also excludes hands above 15 HCP. Accordingly, a 4-5-2-2 hand
with 14 HCP is uncovered rather than assigned to either range.

## Uncovered states

- Responder's 2NT action is not executable because “strong” has no defined
  point threshold.
- All other responses remain uncovered for this strategy version. The source
  does not specify enough hand-selection or priority rules to choose among
  them deterministically.
- A 4-5-2-2 opener hand with 14 HCP is uncovered due to the source's
  overlapping strength descriptions.
- Any South action outside the exact 2D-Pass-2NT auction state is uncovered
  unless defined by the version 1.0.0 opening rule.
- Responder continuations after South's rebid remain uncovered.

No Pass fallback is permitted for an uncovered North/South state.
The minimal paired runner remains on version 1.0.0 and stops at North's
response; this version has not been used to produce experiment results.
