from __future__ import annotations

from simvida.engine.world import World


def run_cli_chat(world: World) -> None:
    p = world.player
    print(f"\n=== SimVida v0.2 | {world.city_id} | Seed {world.seed} ===")
    print(f"Sos {p.name} ({p.origin_id}, nacido en {p.birth_year}).")
    print(f"Ciudad viva con {len(world.npcs)} NPCs distribuidos.\n")

    while True:
        place = world.current_place
        here = world.npcs_at(place.place_id)
        print(
            f"[Día {world.day} · {world.slot} · {place.name}] "
            f"${p.money:.0f} | Energía {p.energy:.0f} | Hambre {p.hunger:.0f} | "
            f"Ánimo {p.mood:.0f} | Social {p.social:.0f}"
        )

        menu: list[tuple[str, str]] = []
        for act in world.available_actions():
            menu.append((act, act))
        for dest in place.neighbors:
            menu.append((f"ir a {world.places[dest].name}", f"ir:{dest}"))
        for npc in here[:4]:
            menu.append((f"charlar con {npc.name}", f"charlar:{npc.agent_id}"))

        print("Opciones:")
        for i, (label, _) in enumerate(menu, start=1):
            print(f"  {i}. {label}")

        raw = input("Elegí número (o 'salir_juego'): ").strip().lower()
        if raw in {"salir_juego", "quit", "q"}:
            print("Partida cerrada.")
            break

        if not raw.isdigit() or not (1 <= int(raw) <= len(menu)):
            print("Opción no válida.")
            continue

        _, command = menu[int(raw) - 1]
        for ev in world.step_player(command):
            print(f"  > [{ev.kind}] {ev.message}")