import sys
from pathlib import Path

pipeline_dir = Path(__file__).resolve().parents[1]
if str(pipeline_dir) not in sys.path:
    sys.path.insert(0, str(pipeline_dir))

import pytest

from auction import Auction, Call, Seat
from bidding_strategy import (
    AlwaysPassStrategy,
    FlanneryExperimentStrategy,
    FlanneryExperimentStrategyV1_1,
    Natural1HExperimentStrategy,
    StrategyMetadata,
    StrategyState,
    UncoveredStrategyState,
)
from duplicate_scoring import Denomination, Vulnerability
from experiment import Experiment
from evaluation import DealEvaluation, StrategyEvaluation
from deal_prng import evaluate_hand, generate_deal
from experiment_runner import run_paired_opening_experiment


def metadata(name):
    return StrategyMetadata(f"{name}-id", name, "0.1.0")


def test_experiment_reuses_identical_deal_ids():
    experiment = Experiment(
        experiment_id="exp-1",
        experiment_version="1",
        population_definition={"seeds": "0-999", "sample": "deterministic"},
        strategy_a=metadata("A"),
        strategy_b=metadata("B"),
        deal_ids=(1, 2, 3),
        dealer=Seat.NORTH,
        vulnerability=Vulnerability.NONE,
        scoring_method="duplicate",
    )
    assert experiment.deal_ids == (1, 2, 3)


def test_experiment_rejects_duplicate_deals():
    with pytest.raises(ValueError):
        Experiment(
            experiment_id="exp-1",
            experiment_version="1",
            population_definition="0-999",
            strategy_a=metadata("A"),
            strategy_b=metadata("B"),
            deal_ids=(1, 1),
            dealer=Seat.NORTH,
            vulnerability=Vulnerability.NONE,
            scoring_method="duplicate",
        )


def test_evaluation_models_do_not_invent_results():
    auction_state = Auction(Seat.NORTH, Vulnerability.NONE)
    result_a = StrategyEvaluation("A", auction_state, None, None, None)
    result_b = StrategyEvaluation("B", auction_state, None, None, None)
    evaluation = DealEvaluation(1847281, result_a, result_b)
    assert evaluation.raw_score_difference is None
    assert evaluation.imp_difference is None


def flannery_hand():
    return tuple(
        [12, 11, 0, 1]
        + [25, 24, 13, 14, 15]
        + [26, 27]
        + [39, 40]
    )


def test_experiment_opening_strategies_select_frozen_calls():
    hand = flannery_hand()
    auction_state = Auction(Seat.SOUTH, Vulnerability.NONE)

    south = StrategyState(hand, Seat.SOUTH, Vulnerability.NONE, Seat.SOUTH, auction_state)
    assert str(FlanneryExperimentStrategy().choose_call(south)) == "2D"
    assert str(Natural1HExperimentStrategy().choose_call(south)) == "1H"
    assert str(FlanneryExperimentStrategyV1_1().choose_call(south)) == "2D"


def rebid_state(hand):
    auction_state = Auction(
        Seat.SOUTH,
        Vulnerability.NONE,
        (
            Call.bid_call(2, Denomination.DIAMONDS),
            Call.pass_call(),
            Call.bid_call(2, Denomination.NOTRUMP),
        ),
    )
    return StrategyState(hand, Seat.SOUTH, Vulnerability.NONE, Seat.SOUTH, auction_state)


@pytest.mark.parametrize(
    ("hand", "expected_call"),
    [
        (
            [12, 11, 2, 1, 24, 22, 20, 18, 16, 26, 39, 40, 41],
            "3C",
        ),
        (
            [12, 11, 2, 1, 24, 22, 20, 18, 16, 26, 27, 28, 39],
            "3D",
        ),
        (
            [12, 11, 0, 1, 25, 13, 14, 15, 16, 26, 27, 39, 40],
            "3H",
        ),
        (
            [12, 11, 2, 1, 24, 22, 20, 18, 16, 39, 40, 41, 42],
            "4C",
        ),
        (
            [12, 11, 2, 1, 24, 22, 20, 18, 16, 26, 27, 28, 29],
            "4D",
        ),
        (
            [12, 11, 0, 1, 25, 13, 14, 15, 16, 36, 26, 49, 39],
            "3NT",
        ),
        (
            [12, 11, 10, 9, 25, 22, 13, 14, 15, 26, 27, 39, 40],
            "3S",
        ),
    ],
)
def test_flannery_v1_1_opener_rebids_after_2nt(hand, expected_call):
    state = rebid_state(tuple(hand))
    assert str(FlanneryExperimentStrategyV1_1().choose_call(state)) == expected_call


def test_flannery_v1_1_leaves_ambiguous_fourteen_hcp_shape_uncovered():
    hand = (12, 11, 0, 1, 25, 24, 14, 15, 16, 26, 27, 39, 40)
    state = rebid_state(hand)

    with pytest.raises(UncoveredStrategyState) as error:
        FlanneryExperimentStrategyV1_1().choose_call(state)

    assert error.value.strategy_version == "1.1.0"
    assert error.value.seat == Seat.SOUTH


def test_flannery_v1_1_does_not_infer_responder_strength_for_2nt():
    auction_state = Auction(
        Seat.SOUTH,
        Vulnerability.NONE,
        (Call.bid_call(2, Denomination.DIAMONDS), Call.pass_call()),
    )
    north = StrategyState(
        flannery_hand(),
        Seat.NORTH,
        Vulnerability.NONE,
        Seat.SOUTH,
        auction_state,
    )

    with pytest.raises(UncoveredStrategyState):
        FlanneryExperimentStrategyV1_1().choose_call(north)


def test_always_pass_returns_pass_only_for_opponents():
    auction_state = Auction(Seat.SOUTH, Vulnerability.NONE)
    west = StrategyState(tuple(range(13)), Seat.WEST, Vulnerability.NONE, Seat.SOUTH, auction_state)
    assert str(AlwaysPassStrategy().choose_call(west)) == "Pass"

    north = StrategyState(tuple(range(13)), Seat.NORTH, Vulnerability.NONE, Seat.SOUTH, auction_state)
    with pytest.raises(UncoveredStrategyState):
        AlwaysPassStrategy().choose_call(north)


def test_paired_runner_stops_at_uncovered_north_response():
    eligible_deal_id = None
    for deal_id in range(1000):
        _, _, south, _ = generate_deal(deal_id)
        evaluation = evaluate_hand(south)
        if 11 <= evaluation["hcp"] <= 15 and evaluation["spades"] == 4 and evaluation["hearts"] == 5:
            eligible_deal_id = deal_id
            break

    assert eligible_deal_id is not None
    result = run_paired_opening_experiment((eligible_deal_id,))[0]

    assert result.strategy_a.rule_trace[0].rule_id == "FLAN-S-OPEN-001"
    assert result.strategy_b.rule_trace[0].rule_id == "NAT-S-OPEN-001"
    assert str(result.strategy_a.rule_trace[0].call) == "2D"
    assert str(result.strategy_b.rule_trace[0].call) == "1H"
    assert result.strategy_a.rule_trace[1].seat == Seat.WEST
    assert str(result.strategy_a.rule_trace[1].call) == "Pass"
    assert result.strategy_a.uncovered_seat == Seat.NORTH
    assert result.strategy_b.uncovered_seat == Seat.NORTH
    assert result.strategy_a.auction.derive_final_contract() is None


@pytest.mark.parametrize("deal_ids", [(), (True,), (1, 1)])
def test_paired_runner_rejects_invalid_deal_id_sets(deal_ids):
    with pytest.raises(ValueError):
        run_paired_opening_experiment(deal_ids)
