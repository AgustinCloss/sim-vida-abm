from __future__ import annotations

from dataclasses import dataclass, field
import random

from simvida.demographics.sampler import DemographicSampler
from simvida.events import SimEvent

SLOTS = ("mañana", "tarde", "noche")


@dataclass
class Agent:
    name: str
    sex: str
    birth_year: int
    origin_id: str
    money: float = 250.0
    energy: float = 80.0
    hunger: float = 20.0   # 0 = lleno, 100 = hambriento
    mood: float = 75.0
    social: float = 60.0

    def clamp(self) -> None:
        self.energy = max(0.0, min(100.0, self.energy))
        self.hunger = max(0.0, min(100.0, self.hunger))
        self.mood = max(0.0, min(100.0, self.mood))
        self.social = max(0.0, min(100.0, self.social))
        self.money = max(0.0, self.money)


@dataclass
class World:
    city_id: str
    sampler: DemographicSampler
    seed: int = 42
    year: int = 2026
    day: int = 1
    slot_idx: int = 0
    player: Agent = field(init=False)
    rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
        self.rng = random.Random(self.seed)
        sex = self.rng.choice(["M", "F"])
        birth_year = self.year - 22
        generated = self.sampler.sample_person(
            city_id=self.city_id,
            sex=sex,
            birth_year=birth_year,
        )
        self.player = Agent(
            name=generated.full_name,
            sex=sex,
            birth_year=birth_year,
            origin_id=generated.primary_origin_id,
        )

    @property
    def slot(self) -> str:
        return SLOTS[self.slot_idx]

    def available_actions(self) -> list[str]:
        return ["dormir", "comer", "trabajar", "estudiar", "salir"]

    def step_player(self, action: str) -> list[SimEvent]:
        p = self.player
        events: list[SimEvent] = []
        current_day, current_slot = self.day, self.slot

        if action == "dormir":
            p.energy += 40
            p.hunger += 12
            p.mood += 5
            msg = f"{p.name} descansó bien."
        elif action == "comer":
            cost = 25.0
            if p.money >= cost:
                p.money -= cost
                p.hunger -= 45
                p.mood += 10
                msg = f"{p.name} comió algo rico (-${cost:.0f})."
            else:
                p.hunger -= 10
                p.mood -= 8
                msg = f"{p.name} no tenía plata y comió lo que había."
        elif action == "trabajar":
            gain = 60.0
            p.money += gain
            p.energy -= 25
            p.hunger += 18
            p.mood -= 5
            msg = f"{p.name} trabajó su turno (+${gain:.0f})."
        elif action == "estudiar":
            p.energy -= 20
            p.hunger += 14
            p.social -= 5
            p.mood += 6
            msg = f"{p.name} dedicó la franja a estudiar."
        elif action == "salir":
            cost = 15.0
            if p.money >= cost:
                p.money -= cost
            p.social += 25
            p.mood += 15
            p.energy -= 15
            p.hunger += 12
            msg = f"{p.name} salió a despejarse."
        else:
            msg = f"Acción desconocida: {action}"

        p.clamp()
        events.append(SimEvent(current_day, current_slot, "action", msg))

        if p.hunger >= 85:
            p.mood -= 12
            p.clamp()
            events.append(SimEvent(current_day, current_slot, "warning", f"{p.name} tiene hambre crítica."))
        if p.energy <= 15:
            p.mood -= 12
            p.clamp()
            events.append(SimEvent(current_day, current_slot, "warning", f"{p.name} está agotado."))

        self.slot_idx += 1
        if self.slot_idx >= len(SLOTS):
            self.slot_idx = 0
            self.day += 1
            if self.day % 365 == 1 and self.day > 1:
                self.year += 1

        return events