from __future__ import annotations

from pathlib import Path

from simvida.demographics.loader import load_demographics
from simvida.demographics.sampler import DemographicSampler
from simvida.engine.world import World
from simvida.ui.cli_chat import run_cli_chat


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    origins, rules, cities = load_demographics(repo_root / "data" / "demographics")
    sampler = DemographicSampler(origins=origins, rules=rules, cities=cities, seed=42)
    world = World(city_id="posadas_ar", sampler=sampler, seed=42)
    run_cli_chat(world)


if __name__ == "__main__":
    main()