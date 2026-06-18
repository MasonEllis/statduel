from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from mlb_client import (
    MISMATCHED_TYPES_MESSAGE,
    compare_stats,
    current_season,
    get_player_stats,
    resolve_comparison_groups,
    search_players,
    get_player_info,
)

app = FastAPI(title="Stat Duel", description="Head-to-head MLB player stat matchups")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8765",
        "http://127.0.0.1:8765",
        "https://mellis.io",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TIME_RANGES = {
    "season": "Season",
    "last15": "Last 15 Games",
    "last7": "Last 7 Games",
}


@app.get("/api/health")
async def health():
    return {"status": "ok", "season": current_season()}


@app.get("/api/players/search")
async def player_search(q: str = Query("", min_length=0)):
    players = await search_players(q)
    return {"players": players}


@app.get("/api/players/compare")
async def player_compare(
    player1: int = Query(..., description="First player MLB ID"),
    player2: int = Query(..., description="Second player MLB ID"),
    range: str = Query("season", description="season, last15, or last7"),
):
    if range not in TIME_RANGES:
        raise HTTPException(400, f"Invalid range. Use one of: {', '.join(TIME_RANGES)}")

    if player1 == player2:
        raise HTTPException(400, "Select two different players")

    p1_info = await get_player_info(player1)
    p2_info = await get_player_info(player2)

    if not p1_info:
        raise HTTPException(404, f"Player {player1} not found")
    if not p2_info:
        raise HTTPException(404, f"Player {player2} not found")

    groups = resolve_comparison_groups(p1_info, p2_info)
    if groups is None:
        raise HTTPException(400, MISMATCHED_TYPES_MESSAGE)

    group1, group2 = groups
    p1 = await get_player_stats(player1, range, stat_group=group1)
    p2 = await get_player_stats(player2, range, stat_group=group2)

    if not p1 or not p2:
        raise HTTPException(404, "Failed to load player stats")

    return {
        "range": range,
        "rangeLabel": TIME_RANGES[range],
        "season": current_season(),
        "player1": p1,
        "player2": p2,
        "comparison": compare_stats(p1, p2),
    }