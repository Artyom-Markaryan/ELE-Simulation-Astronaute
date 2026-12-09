import json
import time
import threading
from typing import Any
import _sqlite3


GRAVITY_FORCE: int = 2
STATUS_SPACESHIP_DESCENDING: str = "SPACESHIP_IS_DESCENDING"
STATUS_SPACESHIP_LANDED: str = "SPACESHIP_HAS_LANDED"


def update_simulation(space_size: int, landing_zone: dict[str, int], spaceship_loc: dict[str, int]) -> list[str]:
    space_grid: list[str] = []

    for row in range(space_size):
        if row == space_size - 1:
            line = [" # "] * space_size
        else:
            line = [" - "] * space_size
            if row == landing_zone["y"]:
                line[landing_zone["x"]] = " * "
            if row == spaceship_loc["y"]:
                if spaceship_loc == landing_zone:
                    line[spaceship_loc["x"]] = " O "
                else:
                    line[spaceship_loc["x"]] = " o "
        space_grid.append("".join(line))

    return space_grid


def start_simulation() -> dict[str, Any]:
    space_size: int = 16
    thrusters_fuel: float | int = 1000.0
    landing_zone: dict[str, int] = {"x": space_size - 2, "y": space_size - 2}
    spaceship_loc: dict[str, int] = {"x": 7, "y": 0}

    simulation: dict[str, Any] = {
        "space_size": space_size,
        "gravity_force": GRAVITY_FORCE,
        "status": STATUS_SPACESHIP_DESCENDING,
        "landing_outcome": "SIMULATION_IN_PROGRESS",
        "thrusters_activated": False,
        "thrusters_remaining_time": 0.0,
        "thrusters_fuel": thrusters_fuel,
        "symbols": {
            "space": "-",
            "ground": "#",
            "spaceship": "o",
            "landing_zone": "*",
        },
        "landing_zone": landing_zone,
        "spaceship_loc": spaceship_loc,
        "space_grid": update_simulation(space_size, landing_zone, spaceship_loc)
    }

    return simulation


def rate_landing(simulation: dict[str, Any]) -> dict[str, Any]:
    distance_landing_zone = abs(simulation["landing_zone"]["x"] - simulation["spaceship_loc"]["x"])

    if simulation["thrusters_activated"]:
        simulation["landing_outcome"] = "LANDED_SUCCESSFULLY_" + str(distance_landing_zone)
        return simulation
    else:
        simulation["landing_outcome"] = "SPACESHIP_IS_DAMAGED"
        return simulation


def apply_gravity(simulation: dict[str, Any]) -> dict[str, Any]:
    space_size: int = simulation["space_size"]
    landing_zone: dict[str, int] = simulation["landing_zone"]
    new_spaceship_loc: dict[str, int] = simulation["spaceship_loc"]

    if new_spaceship_loc["y"] < landing_zone["y"]:
        new_spaceship_loc["y"] += 1

    if new_spaceship_loc["y"] >= landing_zone["y"]:
        new_spaceship_loc["y"] = landing_zone["y"]
        simulation["status"] = STATUS_SPACESHIP_LANDED
        rate_landing(simulation)

    simulation["space_grid"] = update_simulation(space_size, landing_zone, new_spaceship_loc)
    return simulation


def move_spaceship(simulation: dict[str, Any], direction: str) -> dict[str, Any]:
    if simulation["status"] == STATUS_SPACESHIP_LANDED:
        return simulation

    space_size: int = simulation["space_size"]
    landing_zone: dict[str, int] = simulation["landing_zone"]
    new_spaceship_loc: dict[str, int] = simulation["spaceship_loc"]

    if direction == "left":
        new_spaceship_loc["x"] = max(0, new_spaceship_loc["x"] - 1)
    elif direction == "right":
        new_spaceship_loc["x"] = min(space_size - 1, new_spaceship_loc["x"] + 1)

    simulation["space_grid"] = update_simulation(space_size, landing_zone, new_spaceship_loc)
    return simulation


def sync_thrusters(simulation: dict[str, Any], activated_until: float | int, now: float | int) -> dict[str, Any]:
    if simulation["status"] == STATUS_SPACESHIP_LANDED or simulation["thrusters_fuel"] <= 0.0:
        simulation["gravity_force"] = GRAVITY_FORCE
        simulation["thrusters_activated"] = False
        simulation["thrusters_remaining_time"] = 0.0
        return simulation

    thrusters_fuel_usage: int = 5
    gravity_force_thrusters: int = 1

    prev_remaining_time: float | int = simulation["thrusters_remaining_time"]
    remaining_time = max(0.0, round(activated_until - now, 2))

    if prev_remaining_time > 0.0:
        propulsion_time = max(0.0, prev_remaining_time - remaining_time)
        max_propulsion_time: float | int = simulation["thrusters_fuel"] / thrusters_fuel_usage
        if propulsion_time >= max_propulsion_time:
            remaining_time = 0.0
            simulation["thrusters_fuel"] = 0.0
        else:
            thrusters_fuel_used = propulsion_time * thrusters_fuel_usage
            simulation["thrusters_fuel"] -= thrusters_fuel_used

    is_activated = remaining_time > 0.0 and simulation["thrusters_fuel"] > 0.0

    simulation["gravity_force"] = gravity_force_thrusters if is_activated else GRAVITY_FORCE
    simulation["thrusters_activated"] = is_activated
    simulation["thrusters_remaining_time"] = remaining_time

    return simulation


def main():
    active_simulation = start_simulation()
    update_interval: float | int = 1 / active_simulation["gravity_force"]

    thrusters_duration = 2.0
    activated_until = 0.0

    lock = threading.Lock()
    stop_event = threading.Event()

    print("--- Début de la simulation ---")
    print(json.dumps(active_simulation, indent=2))

    def apply_gravity_thread_func():
        nonlocal update_interval
        while not stop_event.is_set():
            with lock:
                if active_simulation["status"] == STATUS_SPACESHIP_LANDED:
                    stop_event.set()
                    break
                now = time.monotonic()
                sync_thrusters(active_simulation, activated_until, now)
                apply_gravity(active_simulation)
                now = time.monotonic()
                sync_thrusters(active_simulation, activated_until, now)
                update_interval = 1 / active_simulation["gravity_force"]
                print("\n--- Mise à jour gravité ---")
                print(json.dumps(active_simulation, indent=2))

            time.sleep(update_interval)

    def move_spaceship_thread_func():
        nonlocal activated_until
        while not stop_event.is_set():
            with lock:
                if active_simulation["status"] == STATUS_SPACESHIP_LANDED:
                    stop_event.set()
                    break
                if active_simulation["spaceship_loc"]["x"] != active_simulation["landing_zone"]["x"]:
                    move_spaceship(active_simulation, "right")
                    print("\n--- Déplacement horizontal ---")
                    # print(json.dumps(active_simulation, indent=2))
                else:
                    if not active_simulation["thrusters_remaining_time"] > 1.0:
                        now = time.monotonic()
                        activated_until = now + thrusters_duration
                        sync_thrusters(active_simulation, activated_until, now)
                        if active_simulation["thrusters_activated"]:
                            print("\n--- Propulseurs activés ---")
                        else:
                            print("\n--- ATTENTION: Le vaisseau spatial n'a plus de carburant!! ---")
                        # print(json.dumps(active_simulation, indent=2))

            time.sleep(update_interval)

    apply_gravity_thread = threading.Thread(target=apply_gravity_thread_func, daemon=True)
    move_spaceship_thread = threading.Thread(target=move_spaceship_thread_func, daemon=True)

    apply_gravity_thread.start()
    move_spaceship_thread.start()

    while not stop_event.is_set():
        time.sleep(0.02)


if __name__ == "__main__":
    main()

