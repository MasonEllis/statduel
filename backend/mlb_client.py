import asyncio
from datetime import date
from typing import Any

import httpx

from images import enrich_player

MLB_BASE = "https://statsapi.mlb.com/api/v1"
SHOHEI_OHTANI_ID = 660271
MISMATCHED_TYPES_MESSAGE = "Select two hitters or two pitchers to compare."

HITTING_STATS = [
    ("gamesPlayed", "G"),
    ("plateAppearances", "PA"),
    ("atBats", "AB"),
    ("runs", "R"),
    ("hits", "H"),
    ("doubles", "2B"),
    ("triples", "3B"),
    ("homeRuns", "HR"),
    ("rbi", "RBI"),
    ("stolenBases", "SB"),
    ("baseOnBalls", "BB"),
    ("strikeOuts", "SO"),
    ("avg", "AVG"),
    ("obp", "OBP"),
    ("slg", "SLG"),
    ("ops", "OPS"),
    ("babip", "BABIP"),
]

PITCHING_STATS = [
    ("gamesPlayed", "G"),
    ("gamesStarted", "GS"),
    ("wins", "W"),
    ("losses", "L"),
    ("saves", "SV"),
    ("inningsPitched", "IP"),
    ("hits", "H"),
    ("runs", "R"),
    ("earnedRuns", "ER"),
    ("baseOnBalls", "BB"),
    ("strikeOuts", "SO"),
    ("homeRuns", "HR"),
    ("era", "ERA"),
    ("whip", "WHIP"),
    ("strikeoutsPer9Inn", "K/9"),
    ("walksPer9Inn", "BB/9"),
    ("strikeoutWalkRatio", "K/BB"),
]

HITTING_HIGHER_IS_BETTER = {
    "gamesPlayed", "plateAppearances", "atBats", "runs", "hits", "doubles",
    "triples", "homeRuns", "rbi", "stolenBases", "baseOnBalls", "avg", "obp",
    "slg", "ops", "babip",
}

HITTING_LOWER_IS_BETTER = {"strikeOuts"}

PITCHING_HIGHER_IS_BETTER = {
    "gamesPlayed", "gamesStarted", "wins", "saves", "inningsPitched",
    "strikeOuts", "strikeoutsPer9Inn", "strikeoutWalkRatio",
}

PITCHING_LOWER_IS_BETTER = {
    "losses", "hits", "runs", "earnedRuns", "baseOnBalls", "homeRuns",
    "era", "whip", "walksPer9Inn",
}


def current_season() -> int:
    today = date.today()
    return today.year if today.month >= 3 else today.year - 1


def _is_pitcher(position: dict[str, Any] | None) -> bool:
    if not position:
        return False
    return position.get("abbreviation") == "P" or position.get("type") == "Pitcher"


def is_two_way_player(player_id: int) -> bool:
    return player_id == SHOHEI_OHTANI_ID


def _stat_group_for_player(player: dict[str, Any]) -> str:
    return "pitching" if player.get("isPitcher") else "hitting"


def resolve_comparison_groups(
    player1: dict[str, Any],
    player2: dict[str, Any],
) -> tuple[str, str] | None:
    group1 = _stat_group_for_player(player1)
    group2 = _stat_group_for_player(player2)

    if group1 == group2:
        return group1, group2

    if is_two_way_player(player1["id"]):
        return group2, group2
    if is_two_way_player(player2["id"]):
        return group1, group1

    return None


def _team_from_person(person: dict[str, Any]) -> dict[str, Any] | None:
    current_team = person.get("currentTeam")
    if not current_team:
        return None
    return {
        "id": current_team.get("id"),
        "name": current_team.get("name"),
    }


async def search_players(query: str) -> list[dict[str, Any]]:
    if not query.strip():
        return []

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(
            f"{MLB_BASE}/people/search",
            params={"names": query.strip(), "hydrate": "currentTeam"},
        )
        response.raise_for_status()
        data = response.json()

    players = []
    for person in data.get("people", []):
        if not person.get("active") or not person.get("isPlayer"):
            continue
        position = person.get("primaryPosition") or {}
        players.append(
            {
                "id": person["id"],
                "fullName": person["fullName"],
                "team": _team_from_person(person),
                "position": position.get("abbreviation", ""),
                "isPitcher": _is_pitcher(position),
            }
        )

    enriched = await asyncio.gather(
        *(enrich_player(player) for player in players[:20])
    )
    return list(enriched)


def _extract_stat_split(stats: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not stats:
        return None
    splits = stats[0].get("splits", [])
    if not splits:
        return None
    for split in splits:
        if split.get("sport", {}).get("id") == 1:
            return split.get("stat", {})
    return splits[0].get("stat", {})


async def _fetch_player_stats(
    player_id: int,
    stat_type: str,
    group: str,
    season: int,
    limit: int | None = None,
) -> dict[str, Any] | None:
    hydrate = f"stats(group={group},type={stat_type}"
    if limit is not None:
        hydrate += f",limit={limit}"
    hydrate += ")"

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(
            f"{MLB_BASE}/people/{player_id}",
            params={"hydrate": hydrate, "season": season},
        )
        response.raise_for_status()
        data = response.json()

    people = data.get("people", [])
    if not people:
        return None
    return _extract_stat_split(people[0].get("stats", []))


async def get_player_info(player_id: int) -> dict[str, Any] | None:
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(
            f"{MLB_BASE}/people/{player_id}",
            params={"hydrate": "currentTeam"},
        )
        response.raise_for_status()
        data = response.json()

    people = data.get("people", [])
    if not people:
        return None
    person = people[0]
    position = person.get("primaryPosition") or {}
    player = {
        "id": person["id"],
        "fullName": person["fullName"],
        "team": _team_from_person(person),
        "position": position.get("abbreviation", ""),
        "isPitcher": _is_pitcher(position),
    }
    return await enrich_player(player, size="w_480")


async def get_player_stats(
    player_id: int,
    time_range: str,
    season: int | None = None,
    stat_group: str | None = None,
) -> dict[str, Any] | None:
    season = season or current_season()
    info = await get_player_info(player_id)
    if not info:
        return None

    group = stat_group or _stat_group_for_player(info)

    if time_range == "season":
        stat_type = "season"
        limit = None
    elif time_range == "last15":
        stat_type = "lastXGames"
        limit = 15
    elif time_range == "last7":
        stat_type = "lastXGames"
        limit = 7
    else:
        raise ValueError(f"Unknown time range: {time_range}")

    raw_stats = await _fetch_player_stats(player_id, stat_type, group, season, limit)
    if not raw_stats:
        return {**info, "stats": {}, "statGroup": group}

    stat_defs = PITCHING_STATS if info["isPitcher"] else HITTING_STATS
    formatted = {}
    for key, label in stat_defs:
        value = raw_stats.get(key)
        if value is not None:
            formatted[key] = {"label": label, "value": value}

    return {**info, "stats": formatted, "statGroup": group}


def compare_stats(
    player1: dict[str, Any],
    player2: dict[str, Any],
) -> list[dict[str, Any]]:
    if player1.get("statGroup") != player2.get("statGroup"):
        return []

    stat_defs = (
        PITCHING_STATS
        if player1.get("statGroup") == "pitching"
        else HITTING_STATS
    )

    rows = []
    for key, label in stat_defs:
        s1 = player1.get("stats", {}).get(key)
        s2 = player2.get("stats", {}).get(key)
        if s1 is None and s2 is None:
            continue

        v1 = s1["value"] if s1 else None
        v2 = s2["value"] if s2 else None
        winner = _determine_winner(key, v1, v2, player1.get("statGroup", "hitting"))

        rows.append(
            {
                "key": key,
                "label": label,
                "player1": v1,
                "player2": v2,
                "winner": winner,
            }
        )
    return rows


def _parse_numeric(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).lstrip(".")
    try:
        return float(text)
    except ValueError:
        return None


def _determine_winner(
    key: str, v1: Any, v2: Any, stat_group: str = "hitting"
) -> str | None:
    n1 = _parse_numeric(v1)
    n2 = _parse_numeric(v2)
    if n1 is None or n2 is None:
        return None
    if n1 == n2:
        return "tie"

    if stat_group == "pitching":
        higher = PITCHING_HIGHER_IS_BETTER
        lower = PITCHING_LOWER_IS_BETTER
    else:
        higher = HITTING_HIGHER_IS_BETTER
        lower = HITTING_LOWER_IS_BETTER

    if key in lower:
        return "player1" if n1 < n2 else "player2"
    if key in higher:
        return "player1" if n1 > n2 else "player2"
    return "player1" if n1 > n2 else "player2"