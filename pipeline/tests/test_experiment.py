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
    FlanneryExperimentStrategyV1_2,
    Natural1HExperimentStrategy,
    Natural1HExperimentStrategyV1_1,
    StrategyMetadata,
    StrategyState,
    UncoveredStrategyState,
)
from duplicate_scoring import Denomination, DoubledState, Vulnerability
from experiment import Experiment
from evaluation import (
    DealEvaluation,
    StrategyEvaluation,
    aggregate_paired_evaluations,
    duplicate_diff_to_imp,
    evaluate_contract_with_dds,
    is_game_contract,
)
from auction import FinalContract
from deal_prng import evaluate_hand, generate_deal
from experiment_runner import (
    evaluate_paired_deal,
    run_and_evaluate_experiment,
    run_complete_auction,
    run_paired_complete_experiment,
    run_paired_opening_experiment,
    select_eligible_deal_ids,
)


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


def _make_hand(spades, hearts, diamonds, clubs):
    """Build 13-card tuple from suit offsets: S=0, H=13, D=26, C=39; rank 2=0..A=12."""
    cards = (
        [0 + r for r in spades]
        + [13 + r for r in hearts]
        + [26 + r for r in diamonds]
        + [39 + r for r in clubs]
    )
    assert len(cards) == 13
    return tuple(cards)


def test_flannery_v1_2_resolves_fourteen_hcp_4522_as_maximum():
    # 14 HCP, 4-5-2-2, both minors stopped (SA(4), SJ(1), HK(3), HQ(2), DQ(2), CQ(2))
    south_stopped = _make_hand([12, 9, 0, 1], [11, 10, 0, 1, 2], [10, 0], [10, 0])
    assert evaluate_hand(list(south_stopped))["hcp"] == 14
    auction = Auction(Seat.SOUTH, Vulnerability.NONE, (
        Call.bid_call(2, Denomination.DIAMONDS),
        Call.pass_call(),
        Call.bid_call(2, Denomination.NOTRUMP),
        Call.pass_call(),
    ))
    state = StrategyState(south_stopped, Seat.SOUTH, Vulnerability.NONE, Seat.SOUTH, auction)
    call, rule_id = FlanneryExperimentStrategyV1_2().choose_call_with_trace(state)
    assert call == Call.bid_call(3, Denomination.NOTRUMP)
    assert rule_id == "FLAN-S-2NT-REBID-006"

    # 14 HCP, 4-5-2-2, clubs not stopped (no Q/K/A)
    south_unstopped = _make_hand([12, 11, 0, 1], [12, 10, 0, 1, 2], [9, 0], [0, 1])
    assert evaluate_hand(list(south_unstopped))["hcp"] == 14
    state2 = StrategyState(south_unstopped, Seat.SOUTH, Vulnerability.NONE, Seat.SOUTH, auction)
    call2, rule_id2 = FlanneryExperimentStrategyV1_2().choose_call_with_trace(state2)
    assert call2 == Call.bid_call(3, Denomination.SPADES)
    assert rule_id2 == "FLAN-S-2NT-REBID-007"


def test_complete_paired_experiment_zero_uncovered_states():
    eligible_ids = select_eligible_deal_ids(5000, seed_start=0)
    assert len(eligible_ids) >= 20
    results = run_paired_complete_experiment(eligible_ids)
    assert len(results) == len(eligible_ids)
    for item in results:
        assert item.strategy_a.auction.is_complete
        assert item.strategy_b.auction.is_complete
        assert item.strategy_a.strategy_version == "1.2.0"
        assert item.strategy_b.strategy_version == "1.1.0"
        assert all(t.rule_id for t in item.strategy_a.rule_trace)
        assert all(t.rule_id for t in item.strategy_b.rule_trace)
        # South opens 2D in Flannery v1.2 so deals are never passed out
        assert item.strategy_a.final_contract is not None


def test_flannery_and_natural_specific_auction_paths():
    # South max 14 HCP, 4-5-2-2, both minors stopped (SA, SJ, HK, HQ, DQ, CQ)
    south = _make_hand([12, 9, 0, 1], [11, 10, 0, 1, 2], [10, 0], [10, 0])
    # Disjoint North: 13 HCP GF with 3 hearts (SK(3), SQ(2), HA(4), DK(3), CJ(1))
    north = _make_hand([11, 10, 2], [12, 3, 4], [11, 1, 2], [9, 1, 2, 3])
    assert evaluate_hand(list(south))["hcp"] == 14
    assert evaluate_hand(list(north))["hcp"] == 13
    used = set(south) | set(north)
    assert len(used) == 26
    remaining = [c for c in range(52) if c not in used]
    east = tuple(remaining[:13])
    west = tuple(remaining[13:])
    hands = (north, east, south, west)

    flan = run_complete_auction(0, hands, FlanneryExperimentStrategyV1_2())
    nat = run_complete_auction(0, hands, Natural1HExperimentStrategyV1_1())
    # Flannery v1.2.0 leaves South's 3NT rebid in place (FLAN-N-CONT-2NT-PASS-3NT); Natural jumps to 4H.
    assert flan.final_contract == FinalContract(3, Denomination.NOTRUMP, Seat.NORTH, DoubledState.UNDOUBLED)
    assert nat.final_contract == FinalContract(4, Denomination.HEARTS, Seat.SOUTH, DoubledState.UNDOUBLED)
    assert flan.rule_trace[0].rule_id == "FLAN-S-OPEN-001"
    assert flan.rule_trace[2].rule_id == "FLAN-N-RESP-GF-2NT"
    assert flan.rule_trace[4].rule_id == "FLAN-S-2NT-REBID-006"
    assert flan.rule_trace[6].rule_id == "FLAN-N-CONT-2NT-PASS-3NT"
    assert nat.rule_trace[0].rule_id == "NAT-S-OPEN-001"
    assert nat.rule_trace[2].rule_id == "NAT-N-RESP-GF-4H"


def test_natural_v1_1_weak_pass_and_scoring_denominators():
    # South 14 HCP 4-5-2-2
    south = _make_hand([12, 9, 0, 1], [11, 10, 0, 1, 2], [10, 0], [10, 0])
    # Disjoint North 0 HCP -> Natural passes 1H; Flannery plays 2H sign-off (North is declarer)
    north = _make_hand([3, 4, 5], [3, 4, 5], [1, 2, 3], [1, 2, 3, 4])
    used = set(south) | set(north)
    assert len(used) == 26
    remaining = [c for c in range(52) if c not in used]
    hands = (north, tuple(remaining[:13]), south, tuple(remaining[13:]))

    flan = run_complete_auction(0, hands, FlanneryExperimentStrategyV1_2())
    nat = run_complete_auction(0, hands, Natural1HExperimentStrategyV1_1())
    assert flan.final_contract == FinalContract(2, Denomination.HEARTS, Seat.NORTH, DoubledState.UNDOUBLED)
    assert nat.final_contract == FinalContract(1, Denomination.HEARTS, Seat.SOUTH, DoubledState.UNDOUBLED)

    # 8 tricks for both N and S in hearts -> Flannery 2H (N) = +110, Natural 1H (S) = +110
    # Give N 7 tricks (2H down 1 = -50) and S 8 tricks (1H+1 = +110) to test asymmetric declarer lookup
    dds = {f"dds_{s}_{p}": 9 for s in ("s", "h", "d", "c", "nt") for p in ("n", "e", "s", "w")}
    dds["dds_h_n"] = 7
    dds["dds_h_s"] = 8
    from experiment_runner import PairedAuctionResult
    pr = PairedAuctionResult(deal_id=99, strategy_a=flan, strategy_b=nat)
    evaluated = evaluate_paired_deal(pr, dds)
    assert evaluated.strategy_a.duplicate_score == -50
    assert evaluated.strategy_b.duplicate_score == 110
    assert evaluated.score_difference == -160
    assert evaluated.winner == "NATURAL"

    agg = aggregate_paired_evaluations(generated_deals=10, paired_evaluations=[evaluated])
    assert agg["population"]["generatedDeals"] == 10
    assert agg["population"]["eligibleDeals"] == 1
    assert agg["population"]["populationPercentage"] == 10.0
    assert agg["strategyA"]["contractsDown"] == 1
    assert agg["strategyB"]["contractsMade"] == 1
    assert agg["comparison"]["naturalHigherCount"] == 1
    assert agg["comparison"]["meanScoreDifference"] == -160.0

    # Passed-out evaluation must score 0
    passed_out = Auction(Seat.SOUTH, Vulnerability.NONE, (
        Call.pass_call(), Call.pass_call(), Call.pass_call(), Call.pass_call()
    ))
    po_eval = evaluate_contract_with_dds("test", "1.0.0", passed_out, (), dds)
    assert po_eval.final_contract is None
    assert po_eval.duplicate_score == 0
    assert is_game_contract(FinalContract(3, Denomination.NOTRUMP, Seat.SOUTH, DoubledState.UNDOUBLED))
    assert not is_game_contract(FinalContract(3, Denomination.HEARTS, Seat.SOUTH, DoubledState.UNDOUBLED))
    assert is_game_contract(FinalContract(4, Denomination.HEARTS, Seat.SOUTH, DoubledState.UNDOUBLED))
    assert is_game_contract(FinalContract(6, Denomination.SPADES, Seat.SOUTH, DoubledState.UNDOUBLED))


def test_run_and_evaluate_experiment_with_precomputed_dds():
    # Use a tiny population with synthetic DDS tables to test full orchestration without heavy DDS runtime
    eligible = select_eligible_deal_ids(200, seed_start=0)
    assert len(eligible) > 0
    synthetic_tables = {
        deal_id: {f"dds_{s}_{p}": 9 for s in ("s", "h", "d", "c", "nt") for p in ("n", "e", "s", "w")}
        for deal_id in eligible
    }
    report = run_and_evaluate_experiment(
        generated_deals=200,
        seed_start=0,
        dds_tables_by_deal_id=synthetic_tables,
        manifest_ref={"datasetVersion": "test"},
    )
    assert report["population"]["generatedDeals"] == 200
    assert report["population"]["eligibleDeals"] == len(eligible)
    assert report["metadata"]["strategyA"]["version"] == "1.2.0"
    assert report["metadata"]["strategyB"]["version"] == "1.1.0"
    assert report["metadata"]["manifestRef"] == {"datasetVersion": "test"}
    assert len(report["metadata"]["eligibleDealIds"]) == len(eligible)


def test_wbf_imp_conversion_and_paired_statistics():
    assert duplicate_diff_to_imp(0) == 0
    assert duplicate_diff_to_imp(10) == 0
    assert duplicate_diff_to_imp(20) == 1
    assert duplicate_diff_to_imp(-40) == -1
    assert duplicate_diff_to_imp(160) == 4
    assert duplicate_diff_to_imp(-420) == -9
    assert duplicate_diff_to_imp(4000) == 24
    assert duplicate_diff_to_imp(-4500) == -24

    # Check pairedSignTest & SE/CI fields are populated when evaluating >=2 eligible deals
    eligible = select_eligible_deal_ids(500, seed_start=0)
    assert len(eligible) >= 2
    synthetic_tables = {
        deal_id: {f"dds_{s}_{p}": 9 for s in ("s", "h", "d", "c", "nt") for p in ("n", "e", "s", "w")}
        for deal_id in eligible
    }
    report = run_and_evaluate_experiment(
        generated_deals=500,
        seed_start=0,
        dds_tables_by_deal_id=synthetic_tables,
    )
    comp = report["comparison"]
    assert comp["scoreDifferenceStats"]["stdError"] is not None
    assert comp["scoreDifferenceStats"]["ci95Low"] <= comp["scoreDifferenceStats"]["mean"] <= comp["scoreDifferenceStats"]["ci95High"]
    assert comp["impDifferenceStats"]["stdError"] is not None
    assert comp["pairedSignTest"]["nonTieDeals"] == comp["flanneryHigherCount"] + comp["naturalHigherCount"]
