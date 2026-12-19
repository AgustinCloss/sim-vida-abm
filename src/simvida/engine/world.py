from __future__ import annotations

from dataclasses import dataclass, field
import random

from simvida.demographics.sampler import DemographicSampler
from simvida.engine.city import Place, build_default_city
from simvida.engine.policies import utility_choose_action
from simvida.events import SimEvent

SLOTS = ("mañana", "tarde", "noche")


@dataclass
class Agent:
    agent_id: str
    name: str
    sex: str
    birth_year: int
    origin_id: str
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
            agent.mood += 10
            msg = f"{agent.name} comió algo rico (-${cost:.0f})."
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
        msg = f"{agent.name} salió a despejarse."
    else:
        msg = f"{agent.name} no supo qué hacer ({action})."

    agent.clamp()
    return msg


@dataclass
class World:
    city_id: str
    sampler: DemographicSampler
    seed: int = 42
    npc_count: int = 18
    year: int = 2026
    day: int = 1
    slot_idx: int = 0
    places: dict[str, Place] = field(default_factory=build_default_city)
    player: Agent = field(init=False)
    npcs: list[Agent] = field(init=False)
    rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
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
            # Solo mostramos en el chat lo que pasa donde está el jugador
            if npc.location == self.player.location:
                events.append(
                    SimEvent(day, slot, "npc", f"En {self.current_place.name}, {npc.name} se puso a {action}.")
                )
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
        elif command.startswith("charlar:"):
            npc_id = command.split(":", 1)[1]
            target = next((n for n in self.npcs_at(p.location) if n.agent_id == npc_id), None)
            if not target:
                events.append(SimEvent(day, slot, "warning", "Esa persona ya no está acá."))
                return events
            p.social += 18
            p.mood += 10
            p.energy -= 8
            p.hunger += 6
            target.social += 12
            target.mood += 6
            p.clamp()
            target.clamp()
            events.append(SimEvent(day, slot, "social", f"Charlaste un buen rato con {target.name}."))
        else:
            msg = _apply_action(p, command)
            events.append(SimEvent(day, slot, "action", msg))

        events.extend(self._step_npcs(day, slot))
        self._advance_clock()
        return events