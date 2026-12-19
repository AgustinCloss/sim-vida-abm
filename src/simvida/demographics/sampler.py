from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Mapping, Sequence


@dataclass(frozen=True)
class WeightedEntry:
    name: str
    weight: float


@dataclass(frozen=True)
class OriginPool:
    origin_id: str
    given_names: dict[str, dict[str, list[WeightedEntry]]]  # sex -> era -> entries
    surnames: list[WeightedEntry]


@dataclass(frozen=True)
class EraBand:
    era: str
    from_year: int
    to_year: int


@dataclass(frozen=True)
class CountryRule:
    country_code: str
    second_name_prob: float
    heritage_mode: str
    maternal_surname_prob: float
    joiner: str
    fallback_origin_id: str
    era_bands: list[EraBand]


@dataclass(frozen=True)
class CityProfile:
    city_id: str
    country_code: str
    origin_weights: dict[str, float]


@dataclass(frozen=True)
class GeneratedName:
    given_names: list[str]
    surnames: list[str]
    primary_origin_id: str

    @property
    def full_name(self) -> str:
        return " ".join(self.given_names + self.surnames)


def _weighted_choice(rng: random.Random, entries: Sequence[WeightedEntry]) -> str:
    if not entries:
        raise ValueError("Weighted pool cannot be empty.")
    names = [e.name for e in entries]
    weights = [max(0.0, float(e.weight)) for e in entries]
    if sum(weights) <= 0:
        return rng.choice(names)
    return rng.choices(names, weights=weights, k=1)[0]


def _weighted_key(rng: random.Random, weights_map: Mapping[str, float]) -> str:
    keys = list(weights_map.keys())
    weights = [max(0.0, float(weights_map[k])) for k in keys]
    if not keys or sum(weights) <= 0:
        raise ValueError("Origin weights map must have positive total weight.")
    return rng.choices(keys, weights=weights, k=1)[0]


def resolve_era(birth_year: int, rule: CountryRule) -> str:
    for band in rule.era_bands:
        if band.from_year <= birth_year <= band.to_year:
            return band.era
    return rule.era_bands[-1].era if rule.era_bands else "modern"


class DemographicSampler:
    def __init__(
        self,
        origins: Mapping[str, OriginPool],
        rules: Mapping[str, CountryRule],
        cities: Mapping[str, CityProfile],
        seed: int = 42,
    ) -> None:
        self.origins = dict(origins)
        self.rules = dict(rules)
        self.cities = dict(cities)
        self.rng = random.Random(seed)

    def _pick_given_names(
        self,
        origin: OriginPool,
        sex: str,
        era: str,
        rule: CountryRule,
    ) -> list[str]:
        sex_pool = origin.given_names.get(sex) or next(iter(origin.given_names.values()))
        era_pool = (
            sex_pool.get(era)
            or sex_pool.get("modern")
            or next(iter(sex_pool.values()))
        )

        first = _weighted_choice(self.rng, era_pool)
        names = [first]

        if self.rng.random() < rule.second_name_prob:
            candidates = [e for e in era_pool if e.name != first]
            if candidates:
                names.append(_weighted_choice(self.rng, candidates))
        return names

    def sample_person(
        self,
        city_id: str,
        sex: str,
        birth_year: int,
        origin_id: str | None = None,
    ) -> GeneratedName:
        city = self.cities[city_id]
        rule = self.rules[city.country_code]
        era = resolve_era(birth_year, rule)

        chosen_origin_id = origin_id or _weighted_key(self.rng, city.origin_weights)
        origin = self.origins.get(chosen_origin_id) or self.origins[rule.fallback_origin_id]

        given = self._pick_given_names(origin, sex, era, rule)
        surname = _weighted_choice(self.rng, origin.surnames)

        return GeneratedName(
            given_names=given,
            surnames=[surname],
            primary_origin_id=origin.origin_id,
        )

    def sample_child_name(
        self,
        city_id: str,
        sex: str,
        birth_year: int,
        parent_a_origin_id: str,
        parent_a_surnames: Sequence[str],
        parent_b_origin_id: str | None = None,
        parent_b_surnames: Sequence[str] | None = None,
    ) -> GeneratedName:
        city = self.cities[city_id]
        rule = self.rules[city.country_code]
        era = resolve_era(birth_year, rule)

        origin_weights = {parent_a_origin_id: 0.5}
        if parent_b_origin_id:
            origin_weights[parent_b_origin_id] = origin_weights.get(parent_b_origin_id, 0.0) + 0.5
        child_origin_id = _weighted_key(self.rng, origin_weights)
        origin = self.origins.get(child_origin_id) or self.origins[rule.fallback_origin_id]

        given = self._pick_given_names(origin, sex, era, rule)

        p_a = list(parent_a_surnames)
        p_b = list(parent_b_surnames or [])
        mode = rule.heritage_mode

        if mode == "hyphenated_both" and p_a and p_b:
            surnames = [f"{p_a[0]}-{p_b[0]}"]
        elif mode == "paternal_optional_maternal":
            surnames = [p_a[0]] if p_a else []
            if p_b and self.rng.random() < rule.maternal_surname_prob:
                surnames.append(p_b[0])
        else:
            surnames = [p_a[0]] if p_a else (p_b[:1] if p_b else [])

        if not surnames:
            surnames = [_weighted_choice(self.rng, origin.surnames)]

        return GeneratedName(
            given_names=given,
            surnames=surnames,
            primary_origin_id=origin.origin_id,
        )