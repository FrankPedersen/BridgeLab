"""Structures and aggregation helpers for auction and contract evaluations."""

from dataclasses import dataclass
import math
from statistics import mean, median, stdev
from typing import Any, Dict, List, Optional, Sequence, Tuple

from auction import Auction, FinalContract, Seat
from bidding_strategy import RuleTrace
from duplicate_scoring import Denomination, Vulnerability, score_contract


@dataclass(frozen=True)
class StrategyEvaluation:
    strategy_id: str
    auction: Auction
    final_contract: Optional[FinalContract]
    dds_tricks: Optional[int]
    duplicate_score: Optional[int]


@dataclass(frozen=True)
class DealEvaluation:
    deal_id: int
    strategy_a: StrategyEvaluation
    strategy_b: StrategyEvaluation
    raw_score_difference: Optional[int] = None
    imp_difference: Optional[int] = None


@dataclass(frozen=True)
class CompleteStrategyEvaluation:
    strategy_id: str
    strategy_version: str
    auction: Auction
    rule_trace: Tuple[RuleTrace, ...]
    final_contract: Optional[FinalContract]
    required_tricks: Optional[int]
    dds_tricks: Optional[int]
    trick_difference: Optional[int]
    duplicate_score: int


@dataclass(frozen=True)
class PairedDealEvaluation:
    deal_id: int
    experiment_id: str
    experiment_version: str
    dealer: Seat
    vulnerability: Vulnerability
    strategy_a: CompleteStrategyEvaluation
    strategy_b: CompleteStrategyEvaluation
    score_difference: int
    winner: str  # "FLANNERY", "NATURAL", or "TIE"


def is_game_contract(contract: FinalContract) -> bool:
    """Inclusive game threshold per Experiment 001 Section 24."""
    if contract.denomination == Denomination.NOTRUMP:
        return contract.level >= 3
    if contract.denomination in (Denomination.HEARTS, Denomination.SPADES):
        return contract.level >= 4
    return contract.level >= 5


def _dds_key(contract: FinalContract) -> str:
    denom_key = {
        Denomination.SPADES: "s",
        Denomination.HEARTS: "h",
        Denomination.DIAMONDS: "d",
        Denomination.CLUBS: "c",
        Denomination.NOTRUMP: "nt",
    }[contract.denomination]
    player_key = {
        Seat.NORTH: "n",
        Seat.EAST: "e",
        Seat.SOUTH: "s",
        Seat.WEST: "w",
    }[contract.declarer]
    return f"dds_{denom_key}_{player_key}"


def evaluate_contract_with_dds(
    strategy_id: str,
    strategy_version: str,
    auction: Auction,
    rule_trace: Tuple[RuleTrace, ...],
    dds_table: Dict[str, Any],
) -> CompleteStrategyEvaluation:
    """Evaluate a completed auction strictly post-auction using DDS for its contract only."""
    if not auction.is_complete:
        raise ValueError("Cannot evaluate an incomplete auction")

    contract = auction.derive_final_contract()
    if contract is None:
        return CompleteStrategyEvaluation(
            strategy_id=strategy_id,
            strategy_version=strategy_version,
            auction=auction,
            rule_trace=rule_trace,
            final_contract=None,
            required_tricks=None,
            dds_tricks=None,
            trick_difference=None,
            duplicate_score=0,
        )

    required_tricks = contract.level + 6
    dds_tricks = int(dds_table[_dds_key(contract)])
    trick_difference = dds_tricks - required_tricks
    raw_score = score_contract(
        level=contract.level,
        denomination=contract.denomination,
        declarer_seat=contract.declarer.value,
        vulnerability=auction.vulnerability,
        doubled_state=contract.doubled_state,
        tricks_made=dds_tricks,
    )
    ns_score = raw_score if contract.declarer in (Seat.NORTH, Seat.SOUTH) else -raw_score

    return CompleteStrategyEvaluation(
        strategy_id=strategy_id,
        strategy_version=strategy_version,
        auction=auction,
        rule_trace=rule_trace,
        final_contract=contract,
        required_tricks=required_tricks,
        dds_tricks=dds_tricks,
        trick_difference=trick_difference,
        duplicate_score=ns_score,
    )


def _summarize_strategy(evals: Sequence[CompleteStrategyEvaluation]) -> Dict[str, Any]:
    total = len(evals)
    passed_out = 0
    partscore = 0
    game_reached = 0
    game_made = 0
    small_slam_reached = 0
    small_slam_made = 0
    grand_slam_reached = 0
    grand_slam_made = 0
    contracts_made = 0
    contracts_down = 0
    scores: List[int] = []

    for item in evals:
        scores.append(item.duplicate_score)
        contract = item.final_contract
        if contract is None:
            passed_out += 1
            continue

        made = (item.trick_difference or 0) >= 0
        if made:
            contracts_made += 1
        else:
            contracts_down += 1

        if is_game_contract(contract):
            game_reached += 1
            if made:
                game_made += 1
        else:
            partscore += 1

        if contract.level == 6:
            small_slam_reached += 1
            if made:
                small_slam_made += 1
        elif contract.level == 7:
            grand_slam_reached += 1
            if made:
                grand_slam_made += 1

    played = total - passed_out
    return {
        "eligibleDeals": total,
        "passedOut": passed_out,
        "partscoreReached": partscore,
        "gameReached": game_reached,
        "gameMade": game_made,
        "smallSlamReached": small_slam_reached,
        "smallSlamMade": small_slam_made,
        "grandSlamReached": grand_slam_reached,
        "grandSlamMade": grand_slam_made,
        "contractsPlayed": played,
        "contractsMade": contracts_made,
        "contractsDown": contracts_down,
        "madeRatePct": round(contracts_made * 100.0 / played, 2) if played else None,
        "averageDuplicateScore": round(float(mean(scores)), 2) if scores else None,
        "medianDuplicateScore": round(float(median(scores)), 2) if scores else None,
    }


_WBF_IMP_UPPER_BOUNDS = (
    10, 40, 80, 120, 160, 210, 260, 310, 360, 420, 490, 590,
    740, 890, 1090, 1290, 1490, 1740, 1990, 2240, 2490, 2990, 3490, 3990,
)


def duplicate_diff_to_imp(score_diff: int) -> int:
    """Convert a raw duplicate-score difference (A - B) to signed WBF IMPs."""
    abs_diff = abs(int(score_diff))
    imp = 24
    for value, upper in enumerate(_WBF_IMP_UPPER_BOUNDS):
        if abs_diff <= upper:
            imp = value
            break
    if score_diff < 0:
        return -imp
    return imp


def _mean_se_ci95(values: Sequence[float]) -> Dict[str, Optional[float]]:
    n = len(values)
    if n == 0:
        return {"mean": None, "stdDev": None, "stdError": None, "ci95Low": None, "ci95High": None}
    m = float(mean(values))
    if n < 2:
        return {"mean": round(m, 4), "stdDev": None, "stdError": None, "ci95Low": None, "ci95High": None}
    sd = float(stdev(values))
    se = sd / math.sqrt(n)
    margin = 1.96 * se
    return {
        "mean": round(m, 4),
        "stdDev": round(sd, 4),
        "stdError": round(se, 4),
        "ci95Low": round(m - margin, 4),
        "ci95High": round(m + margin, 4),
    }


def _sign_test_stats(wins_a: int, wins_b: int) -> Dict[str, Optional[float]]:
    n = wins_a + wins_b
    if n == 0:
        return {"nonTieDeals": 0, "zScore": None, "pValueTwoSided": None}
    z = (wins_a - 0.5 * n) / math.sqrt(n * 0.25)
    p = math.erfc(abs(z) / math.sqrt(2.0))
    return {
        "nonTieDeals": n,
        "zScore": round(z, 4),
        "pValueTwoSided": p,
    }


def aggregate_paired_evaluations(
    generated_deals: int,
    paired_evaluations: Sequence[PairedDealEvaluation],
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compute Experiment 001 Section 26 aggregates with exact denominators."""
    eligible_deals = len(paired_evaluations)
    if generated_deals < eligible_deals:
        raise ValueError("generated_deals cannot be smaller than eligible_deals")

    strategy_a_evals = [item.strategy_a for item in paired_evaluations]
    strategy_b_evals = [item.strategy_b for item in paired_evaluations]
    diffs = [item.score_difference for item in paired_evaluations]
    imp_diffs = [duplicate_diff_to_imp(d) for d in diffs]

    flannery_higher = sum(1 for item in paired_evaluations if item.winner == "FLANNERY")
    natural_higher = sum(1 for item in paired_evaluations if item.winner == "NATURAL")
    ties = sum(1 for item in paired_evaluations if item.winner == "TIE")

    def pct(count: int, denom: int) -> Optional[float]:
        return round(count * 100.0 / denom, 2) if denom else None

    score_stats = _mean_se_ci95(diffs)
    imp_stats = _mean_se_ci95(imp_diffs)
    sign_stats = _sign_test_stats(flannery_higher, natural_higher)

    return {
        "population": {
            "generatedDeals": generated_deals,
            "eligibleDeals": eligible_deals,
            "populationPercentage": pct(eligible_deals, generated_deals),
        },
        "strategyA": _summarize_strategy(strategy_a_evals),
        "strategyB": _summarize_strategy(strategy_b_evals),
        "comparison": {
            "flanneryHigherCount": flannery_higher,
            "flanneryHigherPct": pct(flannery_higher, eligible_deals),
            "naturalHigherCount": natural_higher,
            "naturalHigherPct": pct(natural_higher, eligible_deals),
            "tieCount": ties,
            "tiePct": pct(ties, eligible_deals),
            "meanScoreDifference": round(float(mean(diffs)), 2) if diffs else None,
            "medianScoreDifference": round(float(median(diffs)), 2) if diffs else None,
            "scoreDifferenceStats": score_stats,
            "impDifferenceStats": imp_stats,
            "pairedSignTest": sign_stats,
        },
        "metadata": metadata or {},
    }
