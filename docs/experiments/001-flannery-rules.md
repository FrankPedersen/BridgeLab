# Strategy identity

| Field | Value |
|---|---|
| `strategy_id` | `flannery-exp001` |
| `strategy_name` | Flannery Experiment 001 |
| `version` | `1.0.0` |

These identifiers are frozen for this experiment version. A change to a
bidding rule requires a new strategy version; published results must identify
the version used.

## Scope

This document freezes the opening-only version 1.0.0. The implementation is
`FlanneryExperimentStrategy` in `pipeline/bidding_strategy.py`. Version 1.1.0
adds only explicitly sourced rebids after 2NT; see
[`001-flannery-rules-v1.1.md`](001-flannery-rules-v1.1.md).
Experiment 001 compares this strategy with Natural 1H on the same deals:

- South is dealer and opener.
- South has 11–15 HCP inclusive, exactly five hearts, and exactly four
  spades.
- There are no additional South-hand, North-hand, or opponent-hand filters.
- Vulnerability is None.
- East and West use `always-pass` version `1.0.0`, taking each of their normal
  turns and passing whenever legally entitled to act.
- Competitive bidding, opponent doubles/redoubles, passed-hand bidding,
  opening-seat variation, and vulnerability variation are off.
- The fixed Experiment 001 opening is 2D. This does not claim that every
  real-world Flannery agreement has this definition.

The strategy's information is restricted to the acting player's own hand,
seat, dealer, vulnerability, previous calls, and public strategy
configuration. It must not receive partner/opponent cards, the complete deal,
DDS results, future calls, contract potential, scores, or prior simulation
statistics.

The general auction, DDS, scoring, and experiment structures already exist
in the repository. This version specifies only the opening action.

## Opening rule

**Specified for Experiment 001 v1:** South, when acting at the start of the
auction with the eligible hand defined above, opens 2D. No suit-quality,
controls, losing-trick-count, vulnerability, positional, or honour-location
conditions may be added.

## Response rules

**UNDEFINED IN VERSION 1.0.0.** Response rules are specified only in part by
the source adopted for version 1.1.0. The 1.1.0 rules do not provide enough
information to select every response.

## Opener rebids

**UNDEFINED IN VERSION 1.0.0.** Version 1.1.0 adds only rebids after the
specific 2D-Pass-2NT auction; all other South continuations remain uncovered.

## Responder continuations

**UNDEFINED - DOMAIN DECISION REQUIRED.** No North continuation after a South
rebid has been approved.

## Sign-offs

**UNDEFINED - DOMAIN DECISION REQUIRED.** No sign-off actions or conditions
have been approved.

## Invitations

**UNDEFINED - DOMAIN DECISION REQUIRED.** No invitational calls, ranges, or
accept/decline continuations have been approved.

## Game-forcing actions

**UNDEFINED - DOMAIN DECISION REQUIRED.** No game-forcing call or continuation
has been approved.

## Slam policy

Slam conventions are off unless explicitly included in a later approved
strategy specification. No slam exploration or slam-convention calls are
specified for this version.

## Unsupported auction states

All North/South actions after the specified South 2D opening are uncovered
in version 1.0.0. Version 1.1.0 adds selected South rebids after 2D-Pass-2NT;
see its rule document. Other uncovered states must not silently choose Pass
or any other call.

The always-pass policy applies only to East and West. It does not define a
North/South action.

## Rule matrix

Priority is only meaningful for specified rules. The sole opening rule below
has priority 1 in its exact state. No priority order has been approved for
the undefined states. An undefined row is a gap record, not an executable
rule or a permitted call.

| Rule ID | Auction state | Acting seat | Hand requirements | Call | Meaning | Forcing status | Priority | Next state |
|---------|---------------|-------------|-------------------|------|---------|----------------|----------|------------|
| FLAN-S-OPEN-001 | Auction empty; South is dealer | South | 11–15 HCP, exactly 5 hearts, exactly 4 spades; no other hand criteria | 2D | Experiment 001 Flannery opening | Not applicable to opening | 1 | West acts; under the experiment's opponent policy West passes. North is then to act. |
| FLAN-RESP-UNDEFINED | South 2D, West Pass | North | UNDEFINED - DOMAIN DECISION REQUIRED | UNDEFINED - DOMAIN DECISION REQUIRED | Response meaning not specified | UNDEFINED - DOMAIN DECISION REQUIRED | UNDEFINED | Uncovered strategy state |
| FLAN-REBID-UNDEFINED | A North response has occurred and South is next | South | UNDEFINED - DOMAIN DECISION REQUIRED | UNDEFINED - DOMAIN DECISION REQUIRED | Opener continuation not specified | UNDEFINED - DOMAIN DECISION REQUIRED | UNDEFINED | Uncovered strategy state |
| FLAN-CONT-UNDEFINED | A South rebid has occurred and North is next | North | UNDEFINED - DOMAIN DECISION REQUIRED | UNDEFINED - DOMAIN DECISION REQUIRED | Responder continuation not specified | UNDEFINED - DOMAIN DECISION REQUIRED | UNDEFINED | Uncovered strategy state |
| FLAN-LATER-UNDEFINED | Any later North/South turn not covered by an approved rule | North or South | UNDEFINED - DOMAIN DECISION REQUIRED | UNDEFINED - DOMAIN DECISION REQUIRED | No approved rule | UNDEFINED - DOMAIN DECISION REQUIRED | UNDEFINED | Uncovered strategy state; do not use a Pass fallback |

## Rule traceability

Each decision should record at least `strategy_id`, `strategy_version`,
acting seat, `rule_id`, and call. The minimal paired runner records the
version 1.0.0 opening rule and opponent pass; it does not yet execute the
version 1.1.0 rebid rules.

## Approval status

Version 1.0.0 specifies only the opening action. Version 1.1.0 uses the
explicit rebids from the cited BridgeBum source, while retaining uncovered
states wherever that source does not define a deterministic call.
