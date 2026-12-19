"""Separation between auction state and future bidding strategies."""

from dataclasses import dataclass
from typing import Protocol, Tuple

from auction import Auction, Call, Seat
from deal_prng import evaluate_hand
from duplicate_scoring import Denomination, Vulnerability


@dataclass(frozen=True)
class StrategyMetadata:
    strategy_id: str
    strategy_name: str
    version: str

    def __post_init__(self):
        if not self.strategy_id or not self.strategy_name or not self.version:
            raise ValueError("Strategy metadata values must be non-empty")


@dataclass(frozen=True)
class StrategyState:
    hand: Tuple[int, ...]
    seat: Seat
    vulnerability: Vulnerability
    dealer: Seat
    auction: Auction

    def __post_init__(self):
        hand = tuple(self.hand)
        if len(hand) != 13:
            raise ValueError("A hand in bidding state must contain 13 cards")
        if len(set(hand)) != 13:
            raise ValueError("A hand in bidding state may not contain duplicate cards")
        if any(card not in range(52) for card in hand):
            raise ValueError("A hand contains a card outside 0-51")
        object.__setattr__(self, "hand", hand)
        object.__setattr__(self, "seat", Seat(self.seat))
        object.__setattr__(self, "vulnerability", Vulnerability(self.vulnerability))
        object.__setattr__(self, "dealer", Seat(self.dealer))
        if self.dealer != self.auction.dealer:
            raise ValueError("StrategyState dealer must match auction dealer")


class BiddingStrategy(Protocol):
    metadata: StrategyMetadata

    def choose_call(self, state: StrategyState) -> Call:
        ...


class UncoveredStrategyState(Exception):
    def __init__(
        self,
        strategy_id: str,
        strategy_version: str,
        seat: Seat,
        auction: Auction,
    ):
        self.strategy_id = strategy_id
        self.strategy_version = strategy_version
        self.seat = Seat(seat)
        self.auction = auction
        super().__init__(
            f"Uncovered strategy state: {strategy_id} {strategy_version} at {self.seat.value}"
        )


def evaluate_experiment_flannery_hand(hand: Tuple[int, ...]) -> bool:
    evaluation = evaluate_hand(list(hand))
    return (
        11 <= evaluation["hcp"] <= 15
        and evaluation["spades"] == 4
        and evaluation["hearts"] == 5
    )


@dataclass(frozen=True)
class RuleTrace:
    strategy_id: str
    strategy_version: str
    seat: Seat
    rule_id: str
    call: Call


class AlwaysPassStrategy:
    metadata = StrategyMetadata("always-pass", "Always Pass", "1.0.0")

    def choose_call(self, state: StrategyState) -> Call:
        if state.seat not in (Seat.EAST, Seat.WEST):
            raise UncoveredStrategyState(
                self.metadata.strategy_id,
                self.metadata.version,
                state.seat,
                state.auction,
            )
        return Call.pass_call()


class FlanneryExperimentStrategy:
    metadata = StrategyMetadata(
        "flannery-exp001",
        "Flannery Experiment 001",
        "1.0.0",
    )

    def choose_call(self, state: StrategyState) -> Call:
        if (
            state.seat == Seat.SOUTH
            and state.dealer == Seat.SOUTH
            and len(state.auction.calls) == 0
            and evaluate_experiment_flannery_hand(state.hand)
        ):
            return Call.bid_call(2, Denomination.DIAMONDS)

        raise UncoveredStrategyState(
            self.metadata.strategy_id,
            self.metadata.version,
            state.seat,
            state.auction,
        )


class FlanneryExperimentStrategyV1_1(FlanneryExperimentStrategy):
    metadata = StrategyMetadata(
        "flannery-exp001",
        "Flannery Experiment 001",
        "1.1.0",
    )

    def choose_call(self, state: StrategyState) -> Call:
        if (
            state.seat == Seat.SOUTH
            and state.dealer == Seat.SOUTH
            and not state.auction.calls
        ):
            if evaluate_experiment_flannery_hand(state.hand):
                return Call.bid_call(2, Denomination.DIAMONDS)
            raise UncoveredStrategyState(
                self.metadata.strategy_id,
                self.metadata.version,
                state.seat,
                state.auction,
            )

        if (
            state.seat == Seat.SOUTH
            and state.dealer == Seat.SOUTH
            and state.auction.calls
            == (
                Call.bid_call(2, Denomination.DIAMONDS),
                Call.pass_call(),
                Call.bid_call(2, Denomination.NOTRUMP),
            )
        ):
            hand = evaluate_hand(list(state.hand))
            if not evaluate_experiment_flannery_hand(state.hand):
                raise UncoveredStrategyState(
                    self.metadata.strategy_id,
                    self.metadata.version,
                    state.seat,
                    state.auction,
                )
            suit_cards = hand["suit_cards"]
            shape = (
                hand["spades"],
                hand["hearts"],
                hand["diamonds"],
                hand["clubs"],
            )

            rebids_by_shape = {
                (4, 5, 1, 3): (3, Denomination.CLUBS),
                (4, 5, 3, 1): (3, Denomination.DIAMONDS),
                (4, 5, 0, 4): (4, Denomination.CLUBS),
                (4, 5, 4, 0): (4, Denomination.DIAMONDS),
            }
            if shape in rebids_by_shape:
                level, denomination = rebids_by_shape[shape]
                return Call.bid_call(level, denomination)

            if shape == (4, 5, 2, 2):
                if 11 <= hand["hcp"] <= 13:
                    return Call.bid_call(3, Denomination.HEARTS)
                if hand["hcp"] == 15:
                    minors_stopped = all(
                        len(suit_cards[suit]) >= 2
                        and any(rank >= 10 for rank in suit_cards[suit])
                        for suit in (2, 3)
                    )
                    if minors_stopped:
                        return Call.bid_call(3, Denomination.NOTRUMP)
                    return Call.bid_call(3, Denomination.SPADES)

        raise UncoveredStrategyState(
            self.metadata.strategy_id,
            self.metadata.version,
            state.seat,
            state.auction,
        )


class Natural1HExperimentStrategy:
    metadata = StrategyMetadata(
        "natural-1h-exp001",
        "Natural 1H Experiment 001",
        "1.0.0",
    )

    def choose_call(self, state: StrategyState) -> Call:
        if (
            state.seat == Seat.SOUTH
            and state.dealer == Seat.SOUTH
            and len(state.auction.calls) == 0
            and evaluate_experiment_flannery_hand(state.hand)
        ):
            return Call.bid_call(1, Denomination.HEARTS)

        raise UncoveredStrategyState(
            self.metadata.strategy_id,
            self.metadata.version,
            state.seat,
            state.auction,
        )


def _has_both_minors_stopped(suit_cards) -> bool:
    return all(
        len(suit_cards[suit]) >= 2
        and any(rank >= 10 for rank in suit_cards[suit])
        for suit in (2, 3)
    )


class FlanneryExperimentStrategyV1_2:
    metadata = StrategyMetadata(
        "flannery-exp001",
        "Flannery Experiment 001",
        "1.2.0",
    )

    def choose_call(self, state: StrategyState) -> Call:
        call, _ = self.choose_call_with_trace(state)
        return call

    def choose_call_with_trace(self, state: StrategyState) -> Tuple[Call, str]:
        if state.dealer != Seat.SOUTH:
            raise UncoveredStrategyState(
                self.metadata.strategy_id,
                self.metadata.version,
                state.seat,
                state.auction,
            )

        calls = state.auction.calls
        hand = evaluate_hand(list(state.hand))
        hcp = hand["hcp"]
        spades = hand["spades"]
        hearts = hand["hearts"]
        diamonds = hand["diamonds"]
        clubs = hand["clubs"]

        # 1. Opening (South)
        if state.seat == Seat.SOUTH and len(calls) == 0:
            if evaluate_experiment_flannery_hand(state.hand):
                return Call.bid_call(2, Denomination.DIAMONDS), "FLAN-S-OPEN-001"
            raise UncoveredStrategyState(
                self.metadata.strategy_id,
                self.metadata.version,
                state.seat,
                state.auction,
            )

        open_2d = Call.bid_call(2, Denomination.DIAMONDS)
        pass_call = Call.pass_call()
        bid_2nt = Call.bid_call(2, Denomination.NOTRUMP)
        bid_2h = Call.bid_call(2, Denomination.HEARTS)
        bid_2s = Call.bid_call(2, Denomination.SPADES)
        bid_3c = Call.bid_call(3, Denomination.CLUBS)
        bid_3d = Call.bid_call(3, Denomination.DIAMONDS)
        bid_3h = Call.bid_call(3, Denomination.HEARTS)
        bid_3s = Call.bid_call(3, Denomination.SPADES)
        bid_3nt = Call.bid_call(3, Denomination.NOTRUMP)
        bid_4c = Call.bid_call(4, Denomination.CLUBS)
        bid_4d = Call.bid_call(4, Denomination.DIAMONDS)
        bid_4h = Call.bid_call(4, Denomination.HEARTS)
        bid_4s = Call.bid_call(4, Denomination.SPADES)

        # 2. Response (North): 2D - Pass - ?
        if state.seat == Seat.NORTH and calls == (open_2d, pass_call):
            if hcp >= 12:
                return bid_2nt, "FLAN-N-RESP-GF-2NT"
            if 10 <= hcp <= 11:
                if hearts >= 3:
                    return bid_3h, "FLAN-N-RESP-INV-3H"
                if spades >= 4:
                    return bid_3s, "FLAN-N-RESP-INV-3S"
                return bid_2nt, "FLAN-N-RESP-INV-2NT"
            # 0-9 HCP weak/sign-off
            if spades >= 4 and hearts <= 2:
                return bid_2s, "FLAN-N-RESP-WK-2S"
            if hearts >= 2:
                return bid_2h, "FLAN-N-RESP-WK-2H"
            if clubs >= 6:
                return bid_3c, "FLAN-N-RESP-WK-3C"
            if diamonds >= 6:
                return bid_3d, "FLAN-N-RESP-WK-3D"
            return bid_2h, "FLAN-N-RESP-WK-2H-PREF"

        # 3. Opener rebid (South): 2D - Pass - resp - Pass - ?
        if (
            state.seat == Seat.SOUTH
            and len(calls) == 4
            and calls[0] == open_2d
            and calls[1] == pass_call
            and calls[3] == pass_call
        ):
            if not evaluate_experiment_flannery_hand(state.hand):
                raise UncoveredStrategyState(
                    self.metadata.strategy_id,
                    self.metadata.version,
                    state.seat,
                    state.auction,
                )
            resp = calls[2]
            if resp in (bid_2h, bid_2s, bid_3c, bid_3d):
                return pass_call, "FLAN-S-REBID-PASS-WK"
            if resp == bid_3h:
                if 14 <= hcp <= 15:
                    return bid_4h, "FLAN-S-REBID-3H-4H"
                return pass_call, "FLAN-S-REBID-3H-PASS"
            if resp == bid_3s:
                if 14 <= hcp <= 15:
                    return bid_4s, "FLAN-S-REBID-3S-4S"
                return pass_call, "FLAN-S-REBID-3S-PASS"
            if resp == bid_2nt:
                shape = (spades, hearts, diamonds, clubs)
                shape_rebids = {
                    (4, 5, 1, 3): (bid_3c, "FLAN-S-2NT-REBID-001"),
                    (4, 5, 3, 1): (bid_3d, "FLAN-S-2NT-REBID-002"),
                    (4, 5, 0, 4): (bid_4c, "FLAN-S-2NT-REBID-003"),
                    (4, 5, 4, 0): (bid_4d, "FLAN-S-2NT-REBID-004"),
                }
                if shape in shape_rebids:
                    return shape_rebids[shape]
                if shape == (4, 5, 2, 2):
                    if 11 <= hcp <= 13:
                        return bid_3h, "FLAN-S-2NT-REBID-005"
                    if _has_both_minors_stopped(hand["suit_cards"]):
                        return bid_3nt, "FLAN-S-2NT-REBID-006"
                    return bid_3s, "FLAN-S-2NT-REBID-007"

        # 4. Responder continuation (North): 2D - Pass - resp - Pass - rebid - Pass - ?
        if (
            state.seat == Seat.NORTH
            and len(calls) == 6
            and calls[0] == open_2d
            and calls[1] == pass_call
            and calls[3] == pass_call
            and calls[5] == pass_call
        ):
            resp = calls[2]
            rebid = calls[4]
            if resp in (bid_3h, bid_3s) and rebid in (bid_4h, bid_4s):
                return pass_call, "FLAN-N-CONT-PASS-GAME"
            if resp == bid_2nt:
                if rebid == bid_3nt:
                    return pass_call, "FLAN-N-CONT-2NT-PASS-3NT"
                if rebid in (bid_3c, bid_3d, bid_3h, bid_3s, bid_4c, bid_4d):
                    if hearts >= 3:
                        return bid_4h, "FLAN-N-CONT-2NT-4H"
                    if spades >= 4:
                        return bid_4s, "FLAN-N-CONT-2NT-4S"
                    if hcp >= 12:
                        if rebid in (bid_4c, bid_4d):
                            return bid_4h, "FLAN-N-CONT-2NT-GF-4H-PREF"
                        return bid_3nt, "FLAN-N-CONT-2NT-GF-3NT"
                    if 10 <= hcp <= 11:
                        if rebid == bid_3s:
                            if hearts >= 2:
                                return bid_4h, "FLAN-N-CONT-2NT-INV-3S-4H"
                            return bid_3nt, "FLAN-N-CONT-2NT-INV-3S-3NT"
                        return pass_call, "FLAN-N-CONT-2NT-INV-PASS"

        # 5. Opener final pass (South): 2D - Pass - 2NT - Pass - rebid - Pass - cont - Pass - ?
        if (
            state.seat == Seat.SOUTH
            and len(calls) == 8
            and calls[0] == open_2d
            and calls[1] == pass_call
            and calls[2] == bid_2nt
            and calls[3] == pass_call
            and calls[5] == pass_call
            and calls[7] == pass_call
            and calls[6] in (bid_3nt, bid_4h, bid_4s)
        ):
            return pass_call, "FLAN-S-FINAL-PASS"

        raise UncoveredStrategyState(
            self.metadata.strategy_id,
            self.metadata.version,
            state.seat,
            state.auction,
        )


class Natural1HExperimentStrategyV1_1:
    metadata = StrategyMetadata(
        "natural-1h-exp001",
        "Natural 1H Experiment 001",
        "1.1.0",
    )

    def choose_call(self, state: StrategyState) -> Call:
        call, _ = self.choose_call_with_trace(state)
        return call

    def choose_call_with_trace(self, state: StrategyState) -> Tuple[Call, str]:
        if state.dealer != Seat.SOUTH:
            raise UncoveredStrategyState(
                self.metadata.strategy_id,
                self.metadata.version,
                state.seat,
                state.auction,
            )

        calls = state.auction.calls
        hand = evaluate_hand(list(state.hand))
        hcp = hand["hcp"]
        spades = hand["spades"]
        hearts = hand["hearts"]

        open_1h = Call.bid_call(1, Denomination.HEARTS)
        pass_call = Call.pass_call()
        bid_1s = Call.bid_call(1, Denomination.SPADES)
        bid_1nt = Call.bid_call(1, Denomination.NOTRUMP)
        bid_2h = Call.bid_call(2, Denomination.HEARTS)
        bid_2s = Call.bid_call(2, Denomination.SPADES)
        bid_2nt = Call.bid_call(2, Denomination.NOTRUMP)
        bid_3h = Call.bid_call(3, Denomination.HEARTS)
        bid_3s = Call.bid_call(3, Denomination.SPADES)
        bid_3nt = Call.bid_call(3, Denomination.NOTRUMP)
        bid_4h = Call.bid_call(4, Denomination.HEARTS)
        bid_4s = Call.bid_call(4, Denomination.SPADES)

        # 1. Opening (South)
        if state.seat == Seat.SOUTH and len(calls) == 0:
            if evaluate_experiment_flannery_hand(state.hand):
                return open_1h, "NAT-S-OPEN-001"
            raise UncoveredStrategyState(
                self.metadata.strategy_id,
                self.metadata.version,
                state.seat,
                state.auction,
            )

        # 2. Response (North): 1H - Pass - ?
        if state.seat == Seat.NORTH and calls == (open_1h, pass_call):
            if hcp <= 5:
                return pass_call, "NAT-N-RESP-PASS"
            if hcp >= 12:
                if hearts >= 3:
                    return bid_4h, "NAT-N-RESP-GF-4H"
                if spades >= 4:
                    return bid_1s, "NAT-N-RESP-GF-1S"
                return bid_3nt, "NAT-N-RESP-GF-3NT"
            if 10 <= hcp <= 11:
                if hearts >= 3:
                    return bid_3h, "NAT-N-RESP-INV-3H"
                if spades >= 4:
                    return bid_1s, "NAT-N-RESP-INV-1S"
                return bid_2nt, "NAT-N-RESP-INV-2NT"
            # 6-9 HCP weak/minimal
            if hearts >= 3:
                return bid_2h, "NAT-N-RESP-WK-2H"
            if spades >= 4:
                return bid_1s, "NAT-N-RESP-WK-1S"
            return bid_1nt, "NAT-N-RESP-WK-1NT"

        # 3. Opener rebid (South): 1H - Pass - resp - Pass - ?
        if (
            state.seat == Seat.SOUTH
            and len(calls) == 4
            and calls[0] == open_1h
            and calls[1] == pass_call
            and calls[3] == pass_call
        ):
            if not evaluate_experiment_flannery_hand(state.hand):
                raise UncoveredStrategyState(
                    self.metadata.strategy_id,
                    self.metadata.version,
                    state.seat,
                    state.auction,
                )
            resp = calls[2]
            if resp in (bid_1nt, bid_2h, bid_3nt, bid_4h):
                return pass_call, "NAT-S-REBID-PASS"
            if resp == bid_3h:
                if 14 <= hcp <= 15:
                    return bid_4h, "NAT-S-REBID-3H-4H"
                return pass_call, "NAT-S-REBID-3H-PASS"
            if resp == bid_2nt:
                if 14 <= hcp <= 15:
                    return bid_3nt, "NAT-S-REBID-2NT-3NT"
                return pass_call, "NAT-S-REBID-2NT-PASS"
            if resp == bid_1s:
                if 14 <= hcp <= 15:
                    return bid_3s, "NAT-S-REBID-1S-3S"
                return bid_2s, "NAT-S-REBID-1S-2S"

        # 4. Responder continuation (North): 1H - Pass - resp - Pass - rebid - Pass - ?
        if (
            state.seat == Seat.NORTH
            and len(calls) == 6
            and calls[0] == open_1h
            and calls[1] == pass_call
            and calls[3] == pass_call
            and calls[5] == pass_call
        ):
            resp = calls[2]
            rebid = calls[4]
            if resp in (bid_3h, bid_2nt) and rebid in (bid_4h, bid_3nt):
                return pass_call, "NAT-N-CONT-PASS-GAME"
            if resp == bid_1s and rebid == bid_2s:
                if hcp >= 12:
                    return bid_4s, "NAT-N-CONT-1S-2S-4S"
                return pass_call, "NAT-N-CONT-1S-2S-PASS"
            if resp == bid_1s and rebid == bid_3s:
                if hcp >= 10:
                    return bid_4s, "NAT-N-CONT-1S-3S-4S"
                return pass_call, "NAT-N-CONT-1S-3S-PASS"

        # 5. Opener final pass (South): 1H - Pass - 1S - Pass - rebid - Pass - 4S - Pass - ?
        if (
            state.seat == Seat.SOUTH
            and len(calls) == 8
            and calls[0] == open_1h
            and calls[1] == pass_call
            and calls[2] == bid_1s
            and calls[3] == pass_call
            and calls[5] == pass_call
            and calls[6] == bid_4s
            and calls[7] == pass_call
        ):
            return pass_call, "NAT-S-FINAL-PASS"

        raise UncoveredStrategyState(
            self.metadata.strategy_id,
            self.metadata.version,
            state.seat,
            state.auction,
        )
