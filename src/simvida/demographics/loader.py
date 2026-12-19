from __future__ import annotations

import json
from pathlib import Path

from simvida.demographics.sampler import (
    CityProfile,
    CountryRule,
    EraBand,
    OriginPool,
    WeightedEntry,
)


def load_demographics(base_dir: Path) -> tuple[dict[str, OriginPool], dict[str, CountryRule], dict[str, CityProfile]]:
    origins: dict[str, OriginPool] = {}
    for path in (base_dir / "origins").glob("*.json"):
        raw = json.loads(path.read_text(encoding="utf-8"))
        given_names: dict[str, dict[str, list[WeightedEntry]]] = {}
        for sex, eras in raw["given_names"].items():
            given_names[sex] = {
                era: [WeightedEntry(x["name"], float(x["weight"])) for x in entries]
                for era, entries in eras.items()
            }
        origins[raw["origin_id"]] = OriginPool(
            origin_id=raw["origin_id"],
            given_names=given_names,
            surnames=[WeightedEntry(x["name"], float(x["weight"])) for x in raw["surnames"]],
        )

    rules: dict[str, CountryRule] = {}
    for path in (base_dir / "rules").glob("*.json"):
        raw = json.loads(path.read_text(encoding="utf-8"))
        heritage = raw.get("surname_heritage") or raw
        given_count = raw.get("given_name_count") or raw

        second_prob = float(given_count.get("second_name_prob", 0.2))
        heritage_mode = heritage.get("mode", heritage.get("heritage_mode", "paternal_only"))
        maternal_prob = float(
            heritage.get("maternal_surname_prob", raw.get("maternal_surname_prob", 0.0))
        )
        joiner = heritage.get("joiner", raw.get("joiner", " "))
        fallback_origin = heritage.get(
            "fallback_origin_id", raw.get("fallback_origin_id", "hispanic_es")
        )

        rules[raw["country_code"]] = CountryRule(
            country_code=raw["country_code"],
            second_name_prob=second_prob,
            heritage_mode=heritage_mode,
            maternal_surname_prob=maternal_prob,
            joiner=joiner,
            fallback_origin_id=fallback_origin,
            era_bands=[
                EraBand(b["era"], int(b["from_year"]), int(b["to_year"]))
                for b in raw.get("era_bands", [])
            ],
        )

    cities: dict[str, CityProfile] = {}
    for path in (base_dir / "cities").glob("*.json"):
        raw = json.loads(path.read_text(encoding="utf-8"))
        cities[raw["city_id"]] = CityProfile(
            city_id=raw["city_id"],
            country_code=raw["country_code"],
            origin_weights={k: float(v) for k, v in raw["origin_weights"].items()},
        )

    return origins, rules, cities