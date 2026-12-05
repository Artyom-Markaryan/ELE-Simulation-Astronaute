import json
import time
import _sqlite3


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
        "status": "SPACESHIP_IS_DESCENDING",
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
    spaceship_loc = simulation["spaceship_loc"]

    if spaceship_loc["y"] < landing_zone["y"]:
        spaceship_loc["y"] += 1

    if spaceship_loc["y"] >= landing_zone["y"]:
        spaceship_loc["y"] = landing_zone["y"]
        simulation["status"] = "SPACESHIP_HAS_LANDED"

    simulation["space_grid"] = update_simulation(
        simulation["space_size"],
        landing_zone,
        spaceship_loc
    )
    return simulation


def main():
    active_simulation = start_simulation()
    update_delay = 1 / active_simulation["gravity_force"]

    print(json.dumps(active_simulation, indent=2))

    while active_simulation["status"] != "SPACESHIP_HAS_LANDED":
        time.sleep(update_delay)
        active_simulation = apply_gravity(active_simulation)
        print("\n--- Mise à jour gravité ---")
        print(json.dumps(active_simulation, indent=2))


if __name__ == "__main__":
    main()

