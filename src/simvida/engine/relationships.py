from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RelationEdge:
    friendship: float = 0.0   # -100 a 100
    romance: float = 0.0      # 0 a 100
    status: str = "none"      # none | dating | engaged | married

    def clamp(self) -> None:
        self.friendship = max(-100.0, min(100.0, self.friendship))
        self.romance = max(0.0, min(100.0, self.romance))

    def label(self, reciprocal_romance: float = 0.0) -> str:
        if self.status == "married":
            return "esposo/a"
        if self.status == "engaged":
            return "prometido/a"
        if self.status == "dating":
            return "novio/a"
        if self.romance >= 45.0 and reciprocal_romance < 25.0:
            return "interés romántico (no correspondido)"
        if self.romance >= 30.0:
            return "interés romántico"
        if self.friendship <= -35.0:
            return "enemigo/a"
        if self.friendship <= -10.0:
            return "rival"
        if self.friendship >= 75.0:
            return "mejor amigo/a"
        if self.friendship >= 45.0:
            return "buen amigo/a"
        if self.friendship >= 18.0:
            return "amigo/a"
        if self.friendship > 0.0:
            return "conocido/a"
        return "desconocido/a"


class RelationshipGraph:
    def __init__(self) -> None:
        # edges[(source_id, target_id)] = RelationEdge
        self._edges: dict[tuple[str, str], RelationEdge] = {}

    def edge(self, source_id: str, target_id: str) -> RelationEdge:
        key = (source_id, target_id)
        if key not in self._edges:
            self._edges[key] = RelationEdge()
        return self._edges[key]

    def label_for(self, source_id: str, target_id: str) -> str:
        e = self.edge(source_id, target_id)
        rev = self.edge(target_id, source_id)
        return e.label(reciprocal_romance=rev.romance)

    def adjust_chat(
        self,
        a_id: str,
        b_id: str,
        compatibility: float,
        flirt: bool = False,
    ) -> tuple[float, float]:
        ea = self.edge(a_id, b_id)
        eb = self.edge(b_id, a_id)

        delta_a = compatibility * 12.0 + (4.0 if flirt else 0.0)
        delta_b = compatibility * 10.0 + (3.0 if flirt else 0.0)

        ea.friendship += delta_a
        eb.friendship += delta_b
        if flirt:
            ea.romance += max(2.0, compatibility * 14.0)
            eb.romance += max(0.0, compatibility * 9.0)

        ea.clamp()
        eb.clamp()
        return delta_a, delta_b

    def try_advance_romance(self, a_id: str, b_id: str) -> tuple[bool, str]:
        ea = self.edge(a_id, b_id)
        eb = self.edge(b_id, a_id)

        order = ["none", "dating", "engaged", "married"]
        idx = order.index(ea.status)
        if idx >= len(order) - 1:
            return False, "Ya están casados."

        nxt = order[idx + 1]
        thresholds = {
            "dating": (35.0, 35.0, 20.0),
            "engaged": (60.0, 55.0, 45.0),
            "married": (75.0, 70.0, 65.0),
        }
        req_friend, req_rom_a, req_rom_b = thresholds[nxt]

        if ea.friendship >= req_friend and ea.romance >= req_rom_a and eb.romance >= req_rom_b:
            ea.status = nxt
            eb.status = nxt
            return True, f"¡Nuevo estado de relación: {nxt}!"
        return False, "Todavía no hay suficiente confianza o química mutua."