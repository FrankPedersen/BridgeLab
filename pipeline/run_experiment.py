"""Reproducible CLI runner for Experiment 001 (Flannery v1.2.0 vs Natural 1H v1.1.0)."""

import argparse
import json
import sys
import time
from collections import Counter
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

pipeline_dir = Path(__file__).resolve().parent
if str(pipeline_dir) not in sys.path:
    sys.path.insert(0, str(pipeline_dir))

from bidding_strategy import FlanneryExperimentStrategyV1_2, Natural1HExperimentStrategyV1_1
from build_manifest import git_commit
from dds_engine import MAX_DDS_BATCH, set_max_threads, solve_deals_batch
from deal_prng import generate_deal
from evaluation import aggregate_paired_evaluations
from experiment_runner import (
    evaluate_paired_deal,
    run_paired_complete_experiment,
    select_eligible_deal_ids,
)


def _contract_label(contract) -> str:
    if contract is None:
        return "Pass Out"
    denom = {
        "clubs": "C",
        "diamonds": "D",
        "hearts": "H",
        "spades": "S",
        "notrump": "NT",
    }[contract.denomination.value]
    return f"{contract.level}{denom}"


def main():
    parser = argparse.ArgumentParser(description="Run Experiment 001 end-to-end with batched endplay DDS.")
    parser.add_argument("--deals", type=int, default=400000, help="Generated deals to scan for eligible South hands")
    parser.add_argument("--seed-start", type=int, default=0, help="First deal seed")
    parser.add_argument("--batch-size", type=int, default=MAX_DDS_BATCH, help="DDS batch size")
    parser.add_argument(
        "--output",
        type=Path,
        default=pipeline_dir / "output" / "exp001_report_400k.json",
        help="Output JSON report path",
    )
    args = parser.parse_args()

    t0 = time.time()
    print(f"=== Experiment 001: Scanning {args.deals:,} deals (seed {args.seed_start}..{args.seed_start + args.deals - 1}) ===")
    eligible_ids = select_eligible_deal_ids(args.deals, seed_start=args.seed_start)
    t_select = time.time()
    print(f"Eligible South hands: {len(eligible_ids):,} ({len(eligible_ids) * 100.0 / args.deals:.3f}%) in {t_select - t0:.1f}s")

    strat_a = FlanneryExperimentStrategyV1_2()
    strat_b = Natural1HExperimentStrategyV1_1()
    print(f"Running complete auctions ({strat_a.metadata.version} vs {strat_b.metadata.version}) ...")
    paired_runs = run_paired_complete_experiment(eligible_ids, strat_a, strat_b)
    t_bid = time.time()
    print(f"Completed {len(paired_runs):,} paired auctions (0 uncovered states) in {t_bid - t_select:.1f}s")

    print(f"Solving post-auction DDS tables for {len(paired_runs):,} eligible deals (batch_size={args.batch_size}) ...")
    set_max_threads(0)
    dds_tables = {}
    batch_size = max(1, min(args.batch_size, MAX_DDS_BATCH))
    for offset in range(0, len(paired_runs), batch_size):
        chunk = paired_runs[offset:offset + batch_size]
        hands_list = [generate_deal(run.deal_id) for run in chunk]
        solved = solve_deals_batch(hands_list, batch_size=batch_size)
        for run, table in zip(chunk, solved):
            dds_tables[run.deal_id] = table
        done = offset + len(chunk)
        if done % 200 == 0 or done == len(paired_runs):
            elapsed_dds = time.time() - t_bid
            rate = done / elapsed_dds if elapsed_dds > 0 else 0
            print(f"  DDS progress: {done:,}/{len(paired_runs):,} ({rate:.1f} deals/s)")

    paired_evals = [evaluate_paired_deal(run, dds_tables[run.deal_id]) for run in paired_runs]

    # Diagnostic breakdown of contract pairs & biggest score swings (purely descriptive)
    diff_pairs = Counter()
    flan_contracts = Counter()
    nat_contracts = Counter()
    for ev in paired_evals:
        fa = _contract_label(ev.strategy_a.final_contract)
        nb = _contract_label(ev.strategy_b.final_contract)
        flan_contracts[fa] += 1
        nat_contracts[nb] += 1
        if ev.score_difference != 0:
            diff_pairs[(fa, nb)] += 1

    try:
        dds_version = version("endplay")
    except PackageNotFoundError:
        dds_version = None

    metadata = {
        "experimentId": "EXP-001",
        "experimentVersion": "1.0.0",
        "dealer": "South",
        "vulnerability": "none",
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
        "seedStart": args.seed_start,
        "seedEnd": args.seed_start + args.deals - 1 if args.deals > 0 else None,
        "ddsEngine": "endplay",
        "ddsVersion": dds_version,
        "scoringMethod": "duplicate_ns_none_vul",
        "gitCommit": git_commit(pipeline_dir.parent),
        "eligibleDealIds": list(eligible_ids),
    }

    report = aggregate_paired_evaluations(
        generated_deals=args.deals,
        paired_evaluations=paired_evals,
        metadata=metadata,
    )
    report["diagnostics"] = {
        "flanneryContractCounts": dict(flan_contracts.most_common()),
        "naturalContractCounts": dict(nat_contracts.most_common()),
        "topScoreDiffContractPairs": [
            {"flannery": a, "natural": b, "count": c}
            for (a, b), c in diff_pairs.most_common(12)
        ],
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    total_time = time.time() - t0
    print(f"\n[OK] Saved report to {args.output} in {total_time:.1f}s")
    print(json.dumps({
        "population": report["population"],
        "strategyA": report["strategyA"],
        "strategyB": report["strategyB"],
        "comparison": report["comparison"],
        "topScoreDiffContractPairs": report["diagnostics"]["topScoreDiffContractPairs"][:8],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
