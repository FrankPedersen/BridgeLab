# Flannery Experiment 001 rules, version 1.2.0

| Field | Value |
|---|---|
| `strategy_id` | `flannery-exp001` |
| `strategy_name` | Flannery Experiment 001 |
| `version` | `1.2.0` |
| Base definition | [Version 1.1.0](001-flannery-rules-v1.1.md) |
| Status | Approved and frozen for Experiment 001 complete-auction runs |

Version 1.2.0 completes the bidding tree after South's `2D` opening for Experiment 001.
Versions 1.0.0 and 1.1.0 remain unchanged and frozen.

## Strength definitions

- **South (eligible opener):** 11–15 HCP, exactly 5 hearts, exactly 4 spades.
  - **Minimum:** `11–13 HCP`
  - **Maximum:** `14–15 HCP` *(resolves the 4-5-2-2 14 HCP gap from v1.1.0)*
- **North (responder):**
  - **Weak / sign-off:** `0–9 HCP`
  - **Invitational:** `10–11 HCP`
  - **Game-forcing:** `12+ HCP`
- **Minor stopper check (`minors_stopped`):** both diamonds and clubs contain at least 2 cards and at least one honour Q/K/A (`rank >= 10`).

Slam conventions remain off. East and West use `always-pass` v1.0.0. No `Pass` fallback is used for undefined states.

## Complete rule matrix

### 1. Opening (`()`) — South

| Rule ID | Condition | Call | Meaning | Priority |
|---|---|---|---|---|
| `FLAN-S-OPEN-001` | Eligible hand (11–15 HCP, 4♠, 5♥) | `2D` | Flannery opening | 1 |

### 2. Response (`2D - Pass`) — North

| Rule ID | Condition | Call | Meaning | Priority |
|---|---|---|---|---|
| `FLAN-N-RESP-GF-2NT` | `hcp >= 12` | `2NT` | Artificial forcing relay | 1 |
| `FLAN-N-RESP-INV-3H` | `10 <= hcp <= 11` and `hearts >= 3` | `3H` | Invitational heart raise | 2 |
| `FLAN-N-RESP-INV-3S` | `10 <= hcp <= 11` and `spades >= 4` and `hearts < 3` | `3S` | Invitational spade raise | 3 |
| `FLAN-N-RESP-INV-2NT` | `10 <= hcp <= 11` (otherwise) | `2NT` | Invitational relay (no major fit) | 4 |
| `FLAN-N-RESP-WK-2S` | `hcp <= 9` and `spades >= 4` and `hearts <= 2` | `2S` | Weak sign-off in spades | 5 |
| `FLAN-N-RESP-WK-2H` | `hcp <= 9` and `hearts >= 2` | `2H` | Weak sign-off in hearts | 6 |
| `FLAN-N-RESP-WK-3C` | `hcp <= 9` and `clubs >= 6` | `3C` | Weak sign-off in clubs | 7 |
| `FLAN-N-RESP-WK-3D` | `hcp <= 9` and `diamonds >= 6` | `3D` | Weak sign-off in diamonds | 8 |
| `FLAN-N-RESP-WK-2H-PREF` | `hcp <= 9` (otherwise) | `2H` | Weak preference to known 5-card hearts | 9 |

### 3. Opener rebid (`2D - Pass - resp - Pass`) — South

| Rule ID | `resp` | Condition | Call |
|---|---|---|---|
| `FLAN-S-REBID-PASS-WK` | `2H`, `2S`, `3C`, `3D` | Any eligible hand | `Pass` |
| `FLAN-S-REBID-3H-4H` | `3H` | `14 <= hcp <= 15` | `4H` |
| `FLAN-S-REBID-3H-PASS` | `3H` | `11 <= hcp <= 13` | `Pass` |
| `FLAN-S-REBID-3S-4S` | `3S` | `14 <= hcp <= 15` | `4S` |
| `FLAN-S-REBID-3S-PASS` | `3S` | `11 <= hcp <= 13` | `Pass` |
| `FLAN-S-2NT-REBID-001` | `2NT` | Shape `(4, 5, 1, 3)` | `3C` |
| `FLAN-S-2NT-REBID-002` | `2NT` | Shape `(4, 5, 3, 1)` | `3D` |
| `FLAN-S-2NT-REBID-003` | `2NT` | Shape `(4, 5, 0, 4)` | `4C` |
| `FLAN-S-2NT-REBID-004` | `2NT` | Shape `(4, 5, 4, 0)` | `4D` |
| `FLAN-S-2NT-REBID-005` | `2NT` | Shape `(4, 5, 2, 2)`, `11 <= hcp <= 13` | `3H` |
| `FLAN-S-2NT-REBID-006` | `2NT` | Shape `(4, 5, 2, 2)`, `14 <= hcp <= 15`, `minors_stopped` | `3NT` |
| `FLAN-S-2NT-REBID-007` | `2NT` | Shape `(4, 5, 2, 2)`, `14 <= hcp <= 15`, not `minors_stopped` | `3S` |

### 4. Responder continuation (`2D - Pass - resp - Pass - rebid - Pass`) — North

| Rule ID | `resp` | `rebid` | Condition | Call |
|---|---|---|---|---|
| `FLAN-N-CONT-PASS-GAME` | `3H`/`3S` | `4H`/`4S` | Any | `Pass` |
| `FLAN-N-CONT-2NT-PASS-3NT` | `2NT` | `3NT` | Any | `Pass` |
| `FLAN-N-CONT-2NT-4H` | `2NT` | `3C`/`3D`/`3H`/`3S`/`4C`/`4D` | `hearts >= 3` | `4H` |
| `FLAN-N-CONT-2NT-4S` | `2NT` | `3C`/`3D`/`3H`/`3S`/`4C`/`4D` | `spades >= 4` (and `hearts < 3`) | `4S` |
| `FLAN-N-CONT-2NT-GF-3NT` | `2NT` | `3C`/`3D`/`3H`/`3S` | `hcp >= 12` | `3NT` |
| `FLAN-N-CONT-2NT-GF-4H-PREF` | `2NT` | `4C`/`4D` | `hcp >= 12` | `4H` |
| `FLAN-N-CONT-2NT-INV-3S-4H` | `2NT` | `3S` | `10 <= hcp <= 11`, `hearts >= 2` | `4H` |
| `FLAN-N-CONT-2NT-INV-3S-3NT` | `2NT` | `3S` | `10 <= hcp <= 11`, `hearts < 2` | `3NT` |
| `FLAN-N-CONT-2NT-INV-PASS` | `2NT` | `3C`/`3D`/`3H`/`4C`/`4D` | `10 <= hcp <= 11` | `Pass` |

### 5. Opener final pass (`2D - Pass - 2NT - Pass - rebid - Pass - cont - Pass`) — South

| Rule ID | `cont` | Call |
|---|---|---|
| `FLAN-S-FINAL-PASS` | `3NT`, `4H`, `4S` | `Pass` |

Any auction state outside this specification raises `UncoveredStrategyState`.
