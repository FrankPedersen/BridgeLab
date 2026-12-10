"""Minimal Experiment 001 opening runner."""

from dataclasses import dataclass
from typing import Tuple

from auction import Auction, Seat
from bidding_strategy import (
    AlwaysPassStrategy,
    BiddingStrategy,
    FlanneryExperimentStrategy,
    Natural1HExperimentStrategy,
    RuleTrace,
    StrategyState,
    UncoveredStrategyState,
    evaluate_experiment_flannery_hand,
)
from deal_prng import generate_deal
from duplicate_scoring import Vulnerability


Hands = Tuple[Tuple[int, ...], Tuple[int, ...], Tuple[int, ...], Tuple[int, ...]]


@dataclass(frozen=True)
class OpeningRun:
    strategy_id: str
    strategy_version: str
    auction: Auction
    rule_trace: Tuple[RuleTrace, ...]
    uncovered_seat: Seat | None


@dataclass(frozen=True)
class PairedOpeningResult:
    deal_id: int
    strategy_a: OpeningRun
    strategy_b: OpeningRun


def _run_opening(deal_id: int, hands: Hands, strategy: BiddingStrategy) -> OpeningRun:
    north, east, south, west = hands
    hands_by_seat = {
        Seat.NORTH: tuple(north),
        Seat.EAST: tuple(east),
        Seat.SOUTH: tuple(south),
        Seat.WEST: tuple(west),
    }

    if not evaluate_experiment_flannery_hand(hands_by_seat[Seat.SOUTH]):
        raise ValueError(
            f"Deal {deal_id} is outside the Experiment 001 eligible South population"
        )

    auction = Auction(Seat.SOUTH, Vulnerability.NONE)
    trace = []

    south_state = StrategyState(
        hands_by_seat[Seat.SOUTH],
        Seat.SOUTH,
        Vulnerability.NONE,
        Seat.SOUTH,
        auction,
    )
    try:
        call = strategy.choose_call(south_state)
    except UncoveredStrategyState as error:
        return OpeningRun(
            strategy.metadata.strategy_id,
            strategy.metadata.version,
            auction,
            tuple(trace),
            error.seat,
        )

    if strategy.metadata.strategy_id == "flannery-exp001":
        rule_id = "FLAN-S-OPEN-001"
    elif strategy.metadata.strategy_id == "natural-1h-exp001":
        rule_id = "NAT-S-OPEN-001"
    else:
        raise ValueError("Opening runner received an unsupported strategy")

    trace.append(
        RuleTrace(
            strategy.metadata.strategy_id,
            strategy.metadata.version,
            Seat.SOUTH,
            rule_id,
            call,
        )
    )
    auction = auction.with_call(call)

    west_state = StrategyState(
        hands_by_seat[Seat.WEST],
        Seat.WEST,
        Vulnerability.NONE,
        Seat.SOUTH,
        auction,
    )
    pass_call = AlwaysPassStrategy().choose_call(west_state)
    trace.append(
        RuleTrace(
            "always-pass",
            "1.0.0",
            Seat.WEST,
            "PASS-WEST-001",
            pass_call,
        )
    )
    auction = auction.with_call(pass_call)

    north_state = StrategyState(
        hands_by_seat[Seat.NORTH],
        Seat.NORTH,
        Vulnerability.NONE,
        Seat.SOUTH,
        auction,
    )
    try:
        strategy.choose_call(north_state)
    except UncoveredStrategyState as error:
        return OpeningRun(
            strategy.metadata.strategy_id,
            strategy.metadata.version,
            auction,
            tuple(trace),
            error.seat,
        )

    raise RuntimeError("Opening runner unexpectedly resolved a North/South response state")


def run_paired_opening_experiment(deal_ids: Tuple[int, ...]) -> Tuple[PairedOpeningResult, ...]:
    if not deal_ids:
        raise ValueError("Experiment deal_ids must not be empty")
    results = []
    seen_deal_ids = set()
    for deal_id in deal_ids:
        if not isinstance(deal_id, int) or isinstance(deal_id, bool):
            raise ValueError("Experiment deal IDs must be integers")
        if deal_id in seen_deal_ids:
            raise ValueError("Experiment deal_ids must not contain duplicates")
        seen_deal_ids.add(deal_id)

        hands = generate_deal(deal_id)
        results.append(
            PairedOpeningResult(
                deal_id=deal_id,
                strategy_a=_run_opening(
                    deal_id,
                    hands,
                    FlanneryExperimentStrategy(),
                ),
                strategy_b=_run_opening(
                    deal_id,
                    hands,
                    Natural1HExperimentStrategy(),
                ),
            )
        )
    return tuple(results)
