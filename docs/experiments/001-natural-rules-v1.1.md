# Natural 1H Experiment 001 rules, version 1.1.0

| Field | Value |
|---|---|
| `strategy_id` | `natural-1h-exp001` |
| `strategy_name` | Natural 1H Experiment 001 |
| `version` | `1.1.0` |
| Base definition | [Version 1.0.0](001-natural-rules.md) |
| Status | Approved and frozen for Experiment 001 complete-auction runs |

Version 1.1.0 completes the bidding tree after South's `1H` opening for Experiment 001,
using the same HCP thresholds as Flannery v1.2.0 for a controlled comparison.
Version 1.0.0 remains unchanged and frozen.

## Strength definitions

- **South (eligible opener):** 11–15 HCP, exactly 5 hearts, exactly 4 spades.
  - **Minimum:** `11–13 HCP`
  - **Maximum:** `14–15 HCP`
- **North (responder):**
  - **Pass:** `0–5 HCP`
  - **Weak / minimal response:** `6–9 HCP`
  - **Invitational:** `10–11 HCP`
  - **Game-forcing:** `12+ HCP`

Slam conventions remain off. East and West use `always-pass` v1.0.0. No `Pass` fallback is used for undefined states.

## Complete rule matrix

### 1. Opening (`()`) — South

| Rule ID | Condition | Call | Meaning | Priority |
|---|---|---|---|---|
| `NAT-S-OPEN-001` | Eligible hand (11–15 HCP, 4♠, 5♥) | `1H` | Natural 1H opening | 1 |

### 2. Response (`1H - Pass`) — North

| Rule ID | Condition | Call | Meaning | Priority |
|---|---|---|---|---|
| `NAT-N-RESP-PASS` | `hcp <= 5` | `Pass` | Weak pass | 1 |
| `NAT-N-RESP-GF-4H` | `hcp >= 12` and `hearts >= 3` | `4H` | Game-forcing heart raise | 2 |
| `NAT-N-RESP-GF-1S` | `hcp >= 12` and `spades >= 4` and `hearts < 3` | `1S` | Natural 1S (GF strength) | 3 |
| `NAT-N-RESP-GF-3NT` | `hcp >= 12` (otherwise) | `3NT` | Game-forcing notrump | 4 |
| `NAT-N-RESP-INV-3H` | `10 <= hcp <= 11` and `hearts >= 3` | `3H` | Invitational heart raise | 5 |
| `NAT-N-RESP-INV-1S` | `10 <= hcp <= 11` and `spades >= 4` and `hearts < 3` | `1S` | Natural 1S (INV strength) | 6 |
| `NAT-N-RESP-INV-2NT` | `10 <= hcp <= 11` (otherwise) | `2NT` | Invitational notrump | 7 |
| `NAT-N-RESP-WK-2H` | `6 <= hcp <= 9` and `hearts >= 3` | `2H` | Simple heart raise | 8 |
| `NAT-N-RESP-WK-1S` | `6 <= hcp <= 9` and `spades >= 4` and `hearts < 3` | `1S` | Natural 1S (weak strength) | 9 |
| `NAT-N-RESP-WK-1NT` | `6 <= hcp <= 9` (otherwise) | `1NT` | Minimal notrump response | 10 |

### 3. Opener rebid (`1H - Pass - resp - Pass`) — South

| Rule ID | `resp` | Condition | Call |
|---|---|---|---|
| `NAT-S-REBID-PASS` | `1NT`, `2H`, `3NT`, `4H` | Any eligible hand | `Pass` |
| `NAT-S-REBID-3H-4H` | `3H` | `14 <= hcp <= 15` | `4H` |
| `NAT-S-REBID-3H-PASS` | `3H` | `11 <= hcp <= 13` | `Pass` |
| `NAT-S-REBID-2NT-3NT` | `2NT` | `14 <= hcp <= 15` | `3NT` |
| `NAT-S-REBID-2NT-PASS` | `2NT` | `11 <= hcp <= 13` | `Pass` |
| `NAT-S-REBID-1S-3S` | `1S` | `14 <= hcp <= 15` | `3S` |
| `NAT-S-REBID-1S-2S` | `1S` | `11 <= hcp <= 13` | `2S` |

### 4. Responder continuation (`1H - Pass - resp - Pass - rebid - Pass`) — North

| Rule ID | `resp` | `rebid` | Condition | Call |
|---|---|---|---|---|
| `NAT-N-CONT-PASS-GAME` | `3H`/`2NT` | `4H`/`3NT` | Any | `Pass` |
| `NAT-N-CONT-1S-2S-4S` | `1S` | `2S` | `hcp >= 12` | `4S` |
| `NAT-N-CONT-1S-2S-PASS` | `1S` | `2S` | `hcp <= 11` | `Pass` |
| `NAT-N-CONT-1S-3S-4S` | `1S` | `3S` | `hcp >= 10` | `4S` |
| `NAT-N-CONT-1S-3S-PASS` | `1S` | `3S` | `hcp <= 9` | `Pass` |

### 5. Opener final pass (`1H - Pass - 1S - Pass - rebid - Pass - 4S - Pass`) — South

| Rule ID | `cont` | Call |
|---|---|---|
| `NAT-S-FINAL-PASS` | `4S` | `Pass` |

Any auction state outside this specification raises `UncoveredStrategyState`.
