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
