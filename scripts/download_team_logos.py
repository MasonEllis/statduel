"""Download all 30 MLB team logos into frontend/public/team-logos/."""

from __future__ import annotations

import json
import pathlib
import sys

import httpx

ESPN_SCOREBOARD_URL = (
    "https://a.espncdn.com/i/teamlogos/mlb/500/scoreboard/{code}.png"
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "frontend" / "src" / "team-logo-map.json"
OUTPUT_DIR = ROOT / "frontend" / "public" / "team-logos"


def load_teams() -> list[dict[str, str | int]]:
    with MAP_PATH.open(encoding="utf-8") as handle:
        data = json.load(handle)
    return data["teams"]


def main() -> int:
    teams = load_teams()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []

    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        for team in sorted(teams, key=lambda entry: entry["id"]):
            team_id = int(team["id"])
            file_name = str(team["file"])
            source_code = str(team["source"])
            url = ESPN_SCOREBOARD_URL.format(code=source_code)
            response = client.get(url)
            if response.status_code != 200 or not response.content:
                failures.append(f"{file_name} ({source_code}): HTTP {response.status_code}")
                continue

            output_path = OUTPUT_DIR / f"{file_name}.png"
            output_path.write_bytes(response.content)
            print(f"saved {output_path.name} <- {source_code} (id {team_id})")

    stale_files = [
        path
        for path in OUTPUT_DIR.glob("*.png")
        if path.stem.isdigit()
    ]
    for path in stale_files:
        path.unlink()
        print(f"removed stale {path.name}")

    if failures:
        print("Failures:", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1

    print(f"Downloaded {len(teams)} team logos to {OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())