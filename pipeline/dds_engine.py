"""True Double Dummy integration using endplay's DDS implementation."""

from typing import List, Tuple, Dict

try:
    from endplay import Deal, Denom, Player
    from endplay.dds import calc_all_tables
    from endplay import _dds
except Exception as exc:
    raise ImportError("endplay is required; install pipeline/requirements.txt") from exc

_DENOMS = (
    ("s", Denom.spades),
    ("h", Denom.hearts),
    ("d", Denom.diamonds),
    ("c", Denom.clubs),
    ("nt", Denom.nt),
)
_PLAYERS = (
    ("n", Player.north),
    ("e", Player.east),
    ("s", Player.south),
    ("w", Player.west),
)
MAX_DDS_BATCH = int(getattr(_dds, "MAXNOOFTABLES", 40))


def set_max_threads(threads: int = 0) -> None:
    """Configure endplay DDS thread count (0 = auto across all cores)."""
    _dds.SetMaxThreads(int(threads))


def _to_pbn(hands: Tuple[List[int], List[int], List[int], List[int]]) -> str:
    ranks = "23456789TJQKA"
    hand_strings = []
    for cards in hands:
        suit_strings = []
        for suit in range(4):
            suit_strings.append("".join(
                ranks[c % 13] for c in cards if c // 13 == suit
            ))
        hand_strings.append(".".join(suit_strings))
    return "N:" + " ".join(hand_strings)


def _table_to_result(table) -> Dict[str, int]:
    table_values = {}
    for suit_name, denom in _DENOMS:
        for player_name, player in _PLAYERS:
            table_values[f"dds_{suit_name}_{player_name}"] = int(table[denom, player])

    dds_spades = table_values["dds_s_n"]
    dds_hearts = table_values["dds_h_n"]
    dds_diamonds = table_values["dds_d_n"]
    dds_clubs = table_values["dds_c_n"]
    dds_nt = table_values["dds_nt_n"]

    opp_game = int(
        table[Denom.nt, Player.east] >= 9
        or table[Denom.spades, Player.east] >= 10
        or table[Denom.hearts, Player.east] >= 10
        or table[Denom.diamonds, Player.east] >= 11
        or table[Denom.clubs, Player.east] >= 11
    )

    result = {
        "dds_s": int(dds_spades),
        "dds_h": int(dds_hearts),
        "dds_d": int(dds_diamonds),
        "dds_c": int(dds_clubs),
        "dds_nt": int(dds_nt),
        "opp_game": opp_game,
        "dds_source": "endplay_dds",
    }
    result.update(table_values)
    return result


def solve_deal(hands: Tuple[List[int], List[int], List[int], List[int]], n_eval: Dict, s_eval: Dict, e_eval: Dict, w_eval: Dict) -> Dict[str, int]:
    deal = Deal(_to_pbn(hands), complete_deal=True)
    try:
        table = calc_all_tables([deal])[0]
    except Exception as exc:
        raise RuntimeError("endplay DD calculation failed") from exc
    return _table_to_result(table)


def solve_deals_batch(
    hands_list: List[Tuple[List[int], List[int], List[int], List[int]]],
    batch_size: int = MAX_DDS_BATCH,
) -> List[Dict[str, int]]:
    """Solve multiple complete deals in C++ batches via calc_all_tables."""
    if not hands_list:
        return []
    effective_batch = max(1, min(int(batch_size), MAX_DDS_BATCH))
    results: List[Dict[str, int]] = []
    for offset in range(0, len(hands_list), effective_batch):
        chunk = hands_list[offset:offset + effective_batch]
        deals = [Deal(_to_pbn(hands), complete_deal=True) for hands in chunk]
        try:
            tables = list(calc_all_tables(deals))
        except Exception as exc:
            raise RuntimeError("endplay batched DD calculation failed") from exc
        if len(tables) != len(chunk):
            raise RuntimeError(f"endplay returned {len(tables)} tables for {len(chunk)} deals")
        results.extend(_table_to_result(table) for table in tables)
    return results
