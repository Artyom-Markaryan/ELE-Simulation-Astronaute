import json
import time
import threading
import _sqlite3


STATUS_SPACESHIP_DESCENDING = "SPACESHIP_IS_DESCENDING"
STATUS_SPACESHIP_LANDED = "SPACESHIP_HAS_LANDED"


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


def start_simulation() -> dict:
    space_size = 16
    gravity_force = 2
    landing_zone = {"x": space_size - 2, "y": space_size - 2}
    spaceship_loc = {"x": 1, "y": 0}

    simulation = {
        "space_size": space_size,
        "gravity_force": gravity_force,
        "status": STATUS_SPACESHIP_DESCENDING,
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


def apply_gravity(simulation: dict) -> dict:
    landing_zone = simulation["landing_zone"]
    new_spaceship_loc = simulation["spaceship_loc"]

    if new_spaceship_loc["y"] < landing_zone["y"]:
        new_spaceship_loc["y"] += 1

    if new_spaceship_loc["y"] >= landing_zone["y"]:
        new_spaceship_loc["y"] = landing_zone["y"]
        simulation["status"] = STATUS_SPACESHIP_LANDED

    simulation["space_grid"] = update_simulation(
        simulation["space_size"],
        landing_zone,
        new_spaceship_loc
    )
    return simulation


def move_horizontal(simulation: dict, direction: str) -> dict:
    if simulation["status"] == STATUS_SPACESHIP_LANDED:
        return simulation

    space_size = simulation["space_size"]
    new_spaceship_loc = simulation["spaceship_loc"]

    if direction == "left":
        new_spaceship_loc["x"] = max(0, new_spaceship_loc["x"] - 1)
    elif direction == "right":
        new_spaceship_loc["x"] = min(space_size - 1, new_spaceship_loc["x"] + 1)

    simulation["space_grid"] = update_simulation(
        space_size,
        simulation["landing_zone"],
        new_spaceship_loc
    )
    return simulation


def main():
    active_simulation = start_simulation()
    update_delay = 1 / active_simulation["gravity_force"]

    print("--- Début de la simulation ---")
    print(json.dumps(active_simulation, indent=2))

    while active_simulation["status"] != STATUS_SPACESHIP_LANDED:
        time.sleep(update_delay)
        active_simulation = apply_gravity(active_simulation)
        active_simulation = move_horizontal(active_simulation, "right")
        print("\n--- Mise à jour gravité ---")
        print(json.dumps(active_simulation, indent=2))


if __name__ == "__main__":
    main()

