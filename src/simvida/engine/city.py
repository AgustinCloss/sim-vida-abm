from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Place:
    place_id: str
    name: str
    actions: tuple[str, ...]
    neighbors: tuple[str, ...]


def build_default_city() -> dict[str, Place]:
    places = [
        Place(
            place_id="casa",
            name="Casa",
            actions=("dormir", "comer"),
            neighbors=("plaza", "oficina", "universidad"),
        ),
        Place(
            place_id="plaza",
            name="Plaza",
            actions=("salir",),
            neighbors=("casa", "cafeteria", "gimnasio"),
        ),
        Place(
            place_id="cafeteria",
            name="Cafetería",
            actions=("comer", "salir"),
            neighbors=("plaza", "oficina", "universidad"),
        ),
        Place(
            place_id="oficina",
            name="Oficina",
            actions=("trabajar",),
            neighbors=("casa", "cafeteria"),
        ),
        Place(
            place_id="universidad",
            name="Universidad",
            actions=("estudiar",),
            neighbors=("casa", "cafeteria", "gimnasio"),
        ),
        Place(
            place_id="gimnasio",
            name="Gimnasio",
            actions=("salir",),
            neighbors=("plaza", "universidad"),
        ),
    ]
    return {p.place_id: p for p in places}