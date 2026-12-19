from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from simvida.engine.city import Place
    from simvida.engine.world import Agent


def utility_choose_action(
    agent: Agent,
    places: dict[str, Place],
    rng: random.Random,
) -> tuple[str, str]:
    """Devuelve (target_place_id, action) evaluando necesidades del agente."""
    scores: dict[str, float] = {
        "dormir": (100.0 - agent.energy) / 100.0,
        "comer": agent.hunger / 100.0,
        "salir": (100.0 - agent.social) / 100.0 * 0.8 + (100.0 - agent.mood) / 100.0 * 0.3,
        "trabajar": 0.65 if agent.money < 120 else 0.30,
        "estudiar": 0.25 if agent.energy > 40 else 0.05,
    }

    # Pequeño ruido para que los NPCs no sean clones robóticos
    best_action = max(scores, key=lambda a: scores[a] + rng.uniform(0.0, 0.20))

    # Elegir un lugar que soporte esa acción (priorizando el actual o uno vecino)
    current = places[agent.location]
    if best_action in current.actions:
        return current.place_id, best_action

    neighbor_candidates = [
        n for n in current.neighbors if best_action in places[n].actions
    ]
    if neighbor_candidates:
        return rng.choice(neighbor_candidates), best_action

    all_candidates = [
        pid for pid, p in places.items() if best_action in p.actions
    ]
    return rng.choice(all_candidates), best_action