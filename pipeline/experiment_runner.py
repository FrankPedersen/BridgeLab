"""Experiment 001 opening and complete paired auction runners."""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from auction import Auction, Call, FinalContract, Seat
from bidding_strategy import (
    AlwaysPassStrategy,
    BiddingStrategy,
    FlanneryExperimentStrategy,
    FlanneryExperimentStrategyV1_2,
    Natural1HExperimentStrategy,
    Natural1HExperimentStrategyV1_1,
    RuleTrace,
    StrategyState,
    UncoveredStrategyState,
    evaluate_experiment_flannery_hand,
)
from deal_prng import generate_deal
from duplicate_scoring import Vulnerability
from evaluation import (
    PairedDealEvaluation,
    aggregate_paired_evaluations,
    evaluate_contract_with_dds,
)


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


@dataclass(frozen=True)
class CompleteAuctionRun:
    strategy_id: str
    strategy_version: str
    auction: Auction
    rule_trace: Tuple[RuleTrace, ...]
    final_contract: Optional[FinalContract]


@dataclass(frozen=True)
class PairedAuctionResult:
    deal_id: int
    strategy_a: CompleteAuctionRun
    strategy_b: CompleteAuctionRun


def select_eligible_deal_ids(deal_count: int, seed_start: int = 0) -> Tuple[int, ...]:
    """Select eligible Experiment 001 deal IDs strictly from South's hand criteria."""
    if deal_count < 0:
        raise ValueError("deal_count must be non-negative")
    eligible = []
    for deal_id in range(seed_start, seed_start + deal_count):
        _, _, south, _ = generate_deal(deal_id)
        if evaluate_experiment_flannery_hand(tuple(south)):
            eligible.append(deal_id)
    return tuple(eligible)


def _call_with_trace(strategy: BiddingStrategy, state: StrategyState) -> Tuple[Call, str]:
    if hasattr(strategy, "choose_call_with_trace"):
        return strategy.choose_call_with_trace(state)
    call = strategy.choose_call(state)
    return call, f"{strategy.metadata.strategy_id}:{strategy.metadata.version}:{state.seat.value}"


def run_complete_auction(
    deal_id: int,
    hands: Hands,
    strategy: BiddingStrategy,
    max_calls: int = 40,
) -> CompleteAuctionRun:
    """Run one complete four-seat auction with strict per-seat information isolation."""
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
    opponent_strategy = AlwaysPassStrategy()
    trace: List[RuleTrace] = []

    while not auction.is_complete:
        if len(auction.calls) >= max_calls:
            raise RuntimeError(f"Auction exceeded max_calls={max_calls} on deal {deal_id}")

        seat = auction.next_player
        assert seat is not None
        state = StrategyState(
            hands_by_seat[seat],
            seat,
            Vulnerability.NONE,
            Seat.SOUTH,
            auction,
        )

        if seat in (Seat.EAST, Seat.WEST):
            call = opponent_strategy.choose_call(state)
            rule_id = "PASS-EAST-001" if seat == Seat.EAST else "PASS-WEST-001"
            trace.append(
                RuleTrace(
                    opponent_strategy.metadata.strategy_id,
                    opponent_strategy.metadata.version,
                    seat,
                    rule_id,
                    call,
                )
            )
        else:
            call, rule_id = _call_with_trace(strategy, state)
            trace.append(
                RuleTrace(
                    strategy.metadata.strategy_id,
                    strategy.metadata.version,
                    seat,
                    rule_id,
                    call,
                )
            )
        auction = auction.with_call(call)

    return CompleteAuctionRun(
        strategy_id=strategy.metadata.strategy_id,
        strategy_version=strategy.metadata.version,
        auction=auction,
        rule_trace=tuple(trace),
        final_contract=auction.derive_final_contract(),
    )


def run_paired_complete_experiment(
    deal_ids: Tuple[int, ...],
    strategy_a: Optional[BiddingStrategy] = None,
    strategy_b: Optional[BiddingStrategy] = None,
) -> Tuple[PairedAuctionResult, ...]:
    """Run complete paired auctions for both strategies on identical deals."""
    if not deal_ids:
        raise ValueError("Experiment deal_ids must not be empty")
    strat_a = strategy_a or FlanneryExperimentStrategyV1_2()
    strat_b = strategy_b or Natural1HExperimentStrategyV1_1()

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
            PairedAuctionResult(
                deal_id=deal_id,
                strategy_a=run_complete_auction(deal_id, hands, strat_a),
                strategy_b=run_complete_auction(deal_id, hands, strat_b),
            )
        )
    return tuple(results)


def evaluate_paired_deal(
    paired_result: PairedAuctionResult,
    dds_table: Dict[str, Any],
    experiment_id: str = "EXP-001",
    experiment_version: str = "1.0.0",
) -> PairedDealEvaluation:
    """Score both completed auctions on one deal using DDS only post-auction."""
    eval_a = evaluate_contract_with_dds(
        paired_result.strategy_a.strategy_id,
        paired_result.strategy_a.strategy_version,
        paired_result.strategy_a.auction,
        paired_result.strategy_a.rule_trace,
        dds_table,
    )
    eval_b = evaluate_contract_with_dds(
        paired_result.strategy_b.strategy_id,
        paired_result.strategy_b.strategy_version,
        paired_result.strategy_b.auction,
        paired_result.strategy_b.rule_trace,
        dds_table,
    )
    score_diff = eval_a.duplicate_score - eval_b.duplicate_score
    if score_diff > 0:
        winner = "FLANNERY"
    elif score_diff < 0:
        winner = "NATURAL"
    else:
        winner = "TIE"

    return PairedDealEvaluation(
        deal_id=paired_result.deal_id,
        experiment_id=experiment_id,
        experiment_version=experiment_version,
        dealer=Seat.SOUTH,
        vulnerability=Vulnerability.NONE,
        strategy_a=eval_a,
        strategy_b=eval_b,
        score_difference=score_diff,
        winner=winner,
    )


def run_and_evaluate_experiment(
    generated_deals: int,
    seed_start: int = 0,
    dds_tables_by_deal_id: Optional[Dict[int, Dict[str, Any]]] = None,
    strategy_a: Optional[BiddingStrategy] = None,
    strategy_b: Optional[BiddingStrategy] = None,
    manifest_ref: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run EXP-001 end-to-end: select population -> complete auctions -> DDS eval -> aggregate."""
    strat_a = strategy_a or FlanneryExperimentStrategyV1_2()
    strat_b = strategy_b or Natural1HExperimentStrategyV1_1()
    eligible_ids = select_eligible_deal_ids(generated_deals, seed_start=seed_start)

    # Step 1: Complete all auctions strictly before any DDS lookup
    paired_runs = run_paired_complete_experiment(eligible_ids, strat_a, strat_b) if eligible_ids else ()

    # Step 2: Obtain DDS tables strictly post-auction
    tables: Dict[int, Dict[str, Any]] = dict(dds_tables_by_deal_id or {})
    missing_ids = [run.deal_id for run in paired_runs if run.deal_id not in tables]
    if missing_ids:
        from dds_engine import set_max_threads, solve_deals_batch

        set_max_threads(0)
        hands_list = [generate_deal(deal_id) for deal_id in missing_ids]
        solved = solve_deals_batch(hands_list)
        for deal_id, dds_result in zip(missing_ids, solved):
            tables[deal_id] = dds_result

    # Step 3: Evaluate contracts and aggregate
    paired_evals = tuple(
        evaluate_paired_deal(run, tables[run.deal_id])
        for run in paired_runs
    )

    from importlib.metadata import PackageNotFoundError, version
    from pathlib import Path
    from build_manifest import git_commit

    try:
        dds_version = version("endplay")
    except PackageNotFoundError:
        dds_version = None

    metadata = {
        "experimentId": "EXP-001",
        "experimentVersion": "1.0.0",
        "dealer": Seat.SOUTH.value,
        "vulnerability": Vulnerability.NONE.value,
        "opponentStrategy": {"strategyId": "always-pass", "version": "1.0.0"},
        "strategyA": {
            "strategyId": strat_a.metadata.strategy_id,
            "strategyName": strat_a.metadata.strategy_name,
            "version": strat_a.metadata.version,
        },
        "strategyB": {
            "strategyId": strat_b.metadata.strategy_id,
            "strategyName": strat_b.metadata.strategy_name,
            "version": strat_b.metadata.version,
        },
        "rngAlgorithm": "Mulberry32",
        "seedStart": seed_start,
        "seedEnd": seed_start + generated_deals - 1 if generated_deals > 0 else None,
        "ddsEngine": "endplay",
        "ddsVersion": dds_version,
        "scoringMethod": "duplicate_ns_none_vul",
        "gitCommit": git_commit(Path(__file__).resolve().parents[1]),
        "manifestRef": manifest_ref,
        "eligibleDealIds": list(eligible_ids),
    }

    return aggregate_paired_evaluations(
        generated_deals=generated_deals,
        paired_evaluations=paired_evals,
        metadata=metadata,
    )
