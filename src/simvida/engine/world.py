from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import random

from simvida.demographics.sampler import DemographicSampler
from simvida.engine.city import Place, build_default_city
from simvida.engine.policies import utility_choose_action
from simvida.engine.relationships import RelationshipGraph
from simvida.events import SimEvent

SLOTS = ("mañana", "tarde", "noche")


@dataclass
class Agent:
    agent_id: str
    name: str
    sex: str
    birth_year: int
    origin_id: str
    trait: str = "extrovertido"
    fav_food: str = "chipa"
    fav_music: str = "rock"
    location: str = "casa"
    money: float = 250.0
    energy: float = 80.0
    hunger: float = 20.0
    mood: float = 75.0
    social: float = 60.0

    def clamp(self) -> None:
        self.energy = max(0.0, min(100.0, self.energy))
        self.hunger = max(0.0, min(100.0, self.hunger))
        self.mood = max(0.0, min(100.0, self.mood))
        self.social = max(0.0, min(100.0, self.social))
        self.money = max(0.0, self.money)


def _compatibility(a: Agent, b: Agent) -> float:
    score = 0.45
    if a.fav_food == b.fav_food:
        score += 0.25
    if a.fav_music == b.fav_music:
        score += 0.25
    if a.trait == b.trait:
        score += 0.15
    if {a.trait, b.trait} == {"gruñon", "extrovertido"}:
        score -= 0.25
    return max(-0.6, min(1.0, score))


def _apply_action(agent: Agent, action: str) -> str:
    if action == "dormir":
        agent.energy += 40
        agent.hunger += 12
        agent.mood += 5
        msg = f"{agent.name} descansó bien."
    elif action == "comer":
        cost = 25.0
        if agent.money >= cost:
            agent.money -= cost
            agent.hunger -= 45
            agent.mood += 12
            msg = f"{agent.name} comió {agent.fav_food} (-${cost:.0f})."
        else:
            agent.hunger -= 10
            agent.mood -= 8
            msg = f"{agent.name} no tenía plata y comió lo que había."
    elif action == "trabajar":
        gain = 60.0
        agent.money += gain
        agent.energy -= 25
        agent.hunger += 18
        agent.mood -= 5
        msg = f"{agent.name} trabajó su turno (+${gain:.0f})."
    elif action == "estudiar":
        agent.energy -= 20
        agent.hunger += 14
        agent.social -= 5
        agent.mood += 6
        msg = f"{agent.name} dedicó la franja a estudiar."
    elif action == "salir":
        cost = 15.0
        if agent.money >= cost:
            agent.money -= cost
        agent.social += 25
        agent.mood += 15
        agent.energy -= 15
        agent.hunger += 12
        msg = f"{agent.name} salió escuchando {agent.fav_music}."
    else:
        msg = f"{agent.name} no supo qué hacer ({action})."

    agent.clamp()
    return msg


@dataclass
class World:
    city_id: str
    sampler: DemographicSampler
    catalog_dir: Path | None = None
    seed: int = 42
    npc_count: int = 20
    year: int = 2026
    day: int = 1
    slot_idx: int = 0
    places: dict[str, Place] = field(default_factory=build_default_city)
    relations: RelationshipGraph = field(default_factory=RelationshipGraph)
    player: Agent = field(init=False)
    npcs: list[Agent] = field(init=False)
    rng: random.Random = field(init=False)
    traits: list[str] = field(init=False)
    foods: list[str] = field(init=False)
    music: list[str] = field(init=False)

    def _load_catalog(self) -> None:
        default_traits = ["extrovertido", "solitario", "romantico", "ambicioso", "gruñon"]
        default_foods = ["chipa", "asado", "empanadas", "milanesas"]
        default_music = ["rock", "pop", "folklore", "electronica"]

        if not self.catalog_dir:
            self.traits, self.foods, self.music = default_traits, default_foods, default_music
            return

        traits_path = self.catalog_dir / "traits.json"
        tastes_path = self.catalog_dir / "tastes.json"
        if traits_path.exists():
            raw_t = json.loads(traits_path.read_text(encoding="utf-8"))
            self.traits = list(raw_t.get("traits", {}).keys()) or default_traits
        else:
            self.traits = default_traits

        if tastes_path.exists():
            raw_s = json.loads(tastes_path.read_text(encoding="utf-8"))
            self.foods = list(raw_s.get("foods", [])) or default_foods
            self.music = list(raw_s.get("music", [])) or default_music
        else:
            self.foods, self.music = default_foods, default_music

    def __post_init__(self) -> None:
        self._load_catalog()
        self.rng = random.Random(self.seed)
        place_ids = list(self.places.keys())

        p_sex = self.rng.choice(["M", "F"])
        p_birth = self.year - 22
        p_gen = self.sampler.sample_person(self.city_id, p_sex, p_birth)
        self.player = Agent(
            agent_id="player",
            name=p_gen.full_name,
            sex=p_sex,
            birth_year=p_birth,
            origin_id=p_gen.primary_origin_id,
            trait=self.rng.choice(self.traits),
            fav_food=self.rng.choice(self.foods),
            fav_music=self.rng.choice(self.music),
            location="casa",
        )

        self.npcs = []
        for i in range(self.npc_count):
            sex = self.rng.choice(["M", "F"])
            birth_year = self.year - self.rng.randint(18, 65)
            gen = self.sampler.sample_person(self.city_id, sex, birth_year)
            self.npcs.append(
                Agent(
                    agent_id=f"npc_{i+1}",
                    name=gen.full_name,
                    sex=sex,
                    birth_year=birth_year,
                    origin_id=gen.primary_origin_id,
                    trait=self.rng.choice(self.traits),
                    fav_food=self.rng.choice(self.foods),
                    fav_music=self.rng.choice(self.music),
                    location=self.rng.choice(place_ids),
                    money=self.rng.uniform(80.0, 400.0),
                    energy=self.rng.uniform(40.0, 95.0),
                    hunger=self.rng.uniform(10.0, 60.0),
                    mood=self.rng.uniform(45.0, 90.0),
                    social=self.rng.uniform(30.0, 85.0),
                )
            )

    @property
    def slot(self) -> str:
        return SLOTS[self.slot_idx]

    @property
    def current_place(self) -> Place:
        return self.places[self.player.location]

    def npcs_at(self, place_id: str) -> list[Agent]:
        return [n for n in self.npcs if n.location == place_id]

    def available_actions(self) -> list[str]:
        return list(self.current_place.actions)

    def _advance_clock(self) -> None:
        self.slot_idx += 1
        if self.slot_idx >= len(SLOTS):
            self.slot_idx = 0
            self.day += 1
            if self.day % 365 == 1 and self.day > 1:
                self.year += 1

    def _step_npcs(self, day: int, slot: str) -> list[SimEvent]:
        events: list[SimEvent] = []
        for npc in self.npcs:
            target_place, action = utility_choose_action(npc, self.places, self.rng)
            npc.location = target_place
            _apply_action(npc, action)

        # Encuentros autónomos entre NPCs que coinciden en un lugar
        by_place: dict[str, list[Agent]] = {}
        for npc in self.npcs:
            by_place.setdefault(npc.location, []).append(npc)

        for place_id, group in by_place.items():
            if len(group) < 2:
                continue
            a, b = self.rng.sample(group, 2)
            if self.rng.random() < 0.35:
                compat = _compatibility(a, b)
                flirt = (a.trait == "romantico" or b.trait == "romantico") and self.rng.random() < 0.25
                self.relations.adjust_chat(a.agent_id, b.agent_id, compat, flirt=flirt)
                if place_id == self.player.location:
                    tag = "coquetearon" if flirt else "charlaron"
                    events.append(SimEvent(day, slot, "npc", f"{a.name} y {b.name} {tag} en {self.places[place_id].name}."))

        for npc in self.npcs_at(self.player.location)[:3]:
            events.append(SimEvent(day, slot, "npc", f"Ves a {npc.name} ({npc.trait}) acá."))
        return events

    def step_player(self, command: str) -> list[SimEvent]:
        p = self.player
        day, slot = self.day, self.slot
        events: list[SimEvent] = []

        if command.startswith("ir:"):
            dest = command.split(":", 1)[1]
            if dest in self.current_place.neighbors:
                p.location = dest
                p.energy -= 5
                p.hunger += 6
                p.clamp()
                events.append(SimEvent(day, slot, "move", f"Fuiste a {self.places[dest].name}."))
            else:
                events.append(SimEvent(day, slot, "warning", "No podés ir directo ahí desde acá."))
                return events
        elif command.startswith(("charlar:", "coquetear:", "avanzar:")):
            verb, npc_id = command.split(":", 1)
            target = next((n for n in self.npcs_at(p.location) if n.agent_id == npc_id), None)
            if not target:
                events.append(SimEvent(day, slot, "warning", "Esa persona ya no está acá."))
                return events

            if verb == "avanzar":
                ok, msg = self.relations.try_advance_romance(p.agent_id, target.agent_id)
                events.append(SimEvent(day, slot, "romance" if ok else "social", f"{target.name}: {msg}"))
            else:
                flirt = verb == "coquetear"
                compat = _compatibility(p, target)
                da, _ = self.relations.adjust_chat(p.agent_id, target.agent_id, compat, flirt=flirt)
                p.social += 16 if not flirt else 12
                p.mood += 10 if da >= 0 else -8
                p.energy -= 8
                p.hunger += 6
                p.clamp()
                label = self.relations.label_for(p.agent_id, target.agent_id)
                verbo_txt = "coqueteaste con" if flirt else "charlaste con"
                events.append(SimEvent(day, slot, "social", f"{verbo_txt.capitalize()} {target.name} ({label}, Δamistad {da:+.1f})."))
        else:
            msg = _apply_action(p, command)
            events.append(SimEvent(day, slot, "action", msg))

        events.extend(self._step_npcs(day, slot))
        self._advance_clock()
        return events