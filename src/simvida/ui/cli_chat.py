from __future__ import annotations

from simvida.engine.world import World


def run_cli_chat(world: World) -> None:
    p = world.player
    print(f"\n=== SimVida v0.1 | {world.city_id} | Seed {world.seed} ===")
    print(f"Arrancás como {p.name} ({p.origin_id}, nacido en {p.birth_year}).\n")

    while True:
        print(
            f"[Día {world.day} · {world.slot}] "
            f"${p.money:.0f} | Energía {p.energy:.0f} | Hambre {p.hunger:.0f} | "
            f"Ánimo {p.mood:.0f} | Social {p.social:.0f}"
        )
        actions = world.available_actions()
        options = ", ".join(f"{i+1}:{a}" for i, a in enumerate(actions))
        raw = input(f"Elegí ({options}) o 'salir_juego': ").strip().lower()

        if raw in {"salir_juego", "quit", "q"}:
            print("Partida cerrada.")
            break

        chosen: str | None = None
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(actions):
                chosen = actions[idx]
        elif raw in actions:
            chosen = raw

        if not chosen:
            print("Opción no válida.")
            continue

        for ev in world.step_player(chosen):
            print(f"  > [{ev.kind}] {ev.message}")