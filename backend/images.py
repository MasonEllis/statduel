from __future__ import annotations

import asyncio
from datetime import date
from typing import Any

import httpx

MLB_BASE = "https://statsapi.mlb.com/api/v1"
MLB_PHOTO_BASE = (
    "https://img.mlbstatic.com/mlb-photos/image/upload/{size},q_auto:best"
    "/v1/people/{player_id}/{path}"
)
ESPN_HEADSHOT_URL = "https://a.espncdn.com/i/headshots/mlb/players/full/{espn_id}.png"
ESPN_SEARCH_URL = "https://site.api.espn.com/apis/search/v2"

_team_cache: dict[int, dict[str, Any]] = {}
_team_cache_lock = asyncio.Lock()
_espn_id_cache: dict[str, str | None] = {}
_photo_cache: dict[tuple[int, str], dict[str, str | None]] = {}


def current_season() -> int:
    today = date.today()
    return today.year if today.month >= 3 else today.year - 1


async def _ensure_team_cache() -> None:
    global _team_cache
    if _team_cache:
        return

    async with _team_cache_lock:
        if _team_cache:
            return

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                f"{MLB_BASE}/teams",
                params={"sportId": 1},
            )
            response.raise_for_status()
            data = response.json()

        for team in data.get("teams", []):
            file_code = team.get("fileCode", "").lower()
            team_id = team["id"]
            _team_cache[team_id] = {
                "id": team_id,
                "name": team.get("name"),
                "abbreviation": team.get("abbreviation"),
                "fileCode": file_code,
            }


async def get_team_info(team_id: int | None) -> dict[str, Any] | None:
    if not team_id:
        return None

    await _ensure_team_cache()
    cached = _team_cache.get(team_id)
    if cached:
        return dict(cached)

    return {
        "id": team_id,
        "name": None,
        "abbreviation": None,
        "fileCode": None,
    }


def _card_url(player_id: int, path: str, size: str = "w_320") -> str:
    return MLB_PHOTO_BASE.format(size=size, player_id=player_id, path=path)


def _card_candidates(player_id: int, season: int, size: str) -> list[str]:
    return [
        _card_url(player_id, f"cards/vertical/{season}", size),
        _card_url(player_id, f"cards/vertical/{season - 1}", size),
        _card_url(player_id, "action/vertical/current", size),
    ]


async def _url_exists(client: httpx.AsyncClient, url: str) -> bool:
    try:
        response = await client.head(url, follow_redirects=True)
        if response.status_code != 200:
            return False
        final_url = str(response.url).lower()
        return "generic" not in final_url
    except httpx.HTTPError:
        return False


async def _find_card_url(
    client: httpx.AsyncClient,
    player_id: int,
    size: str = "w_320",
) -> str | None:
    season = current_season()
    for url in _card_candidates(player_id, season, size):
        if await _url_exists(client, url):
            return url
    return None


async def _espn_player_id(
    client: httpx.AsyncClient,
    full_name: str,
) -> str | None:
    cache_key = full_name.lower()
    if cache_key in _espn_id_cache:
        return _espn_id_cache[cache_key]

    try:
        response = await client.get(
            ESPN_SEARCH_URL,
            params={"query": full_name, "limit": 1, "type": "player"},
        )
        response.raise_for_status()
        data = response.json()
        results = data.get("results", [])
        if not results:
            _espn_id_cache[cache_key] = None
            return None

        contents = results[0].get("contents", [])
        if not contents:
            _espn_id_cache[cache_key] = None
            return None

        player = contents[0]
        if player.get("type") != "player":
            _espn_id_cache[cache_key] = None
            return None

        espn_id = player.get("link", {}).get("web", "").rstrip("/").split("/")[-1]
        if not espn_id.isdigit():
            image_url = player.get("image", {}).get("default", "")
            espn_id = image_url.rstrip("/").split("/")[-1].replace(".png", "")

        if espn_id and espn_id.isdigit():
            _espn_id_cache[cache_key] = espn_id
            return espn_id
    except httpx.HTTPError:
        pass

    _espn_id_cache[cache_key] = None
    return None


async def _espn_headshot_url(
    client: httpx.AsyncClient,
    full_name: str,
) -> str | None:
    espn_id = await _espn_player_id(client, full_name)
    if not espn_id:
        return None

    url = ESPN_HEADSHOT_URL.format(espn_id=espn_id)
    if await _url_exists(client, url):
        return url
    return None


async def resolve_player_images(
    player_id: int,
    full_name: str,
    size: str = "w_320",
) -> dict[str, str | None]:
    cache_key = (player_id, size)
    if cache_key in _photo_cache:
        return _photo_cache[cache_key]

    async with httpx.AsyncClient(timeout=10.0) as client:
        card_url = await _find_card_url(client, player_id, size)
        if card_url:
            result = {"photoUrl": card_url, "photoType": "card"}
            _photo_cache[cache_key] = result
            return result

        headshot_url = await _espn_headshot_url(client, full_name)
        result = {
            "photoUrl": headshot_url,
            "photoType": "headshot" if headshot_url else None,
        }
        _photo_cache[cache_key] = result
        return result


async def enrich_player(
    player: dict[str, Any],
    size: str = "w_320",
) -> dict[str, Any]:
    team = player.get("team") or {}
    team_id = team.get("id")
    team_info = await get_team_info(team_id)
    images = await resolve_player_images(player["id"], player["fullName"], size)

    return {
        **player,
        **images,
        "team": team_info
        or {
            "id": team_id,
            "name": team.get("name"),
            "abbreviation": team.get("abbreviation"),
            "fileCode": team.get("fileCode"),
        },
    }


async def enrich_players(
    players: list[dict[str, Any]],
    size: str = "w_320",
) -> list[dict[str, Any]]:
    await _ensure_team_cache()
    return await asyncio.gather(*(enrich_player(player, size) for player in players))


