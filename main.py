import json
import _sqlite3


def start_simulation() -> str:
    space_size = 16
    spaceship_col = 1
    landing_col = 14

    grid: list[list[str]] = []

    for row in range(space_size):
        if row == space_size - 1:
            # Dernière ligne : la terre (#)
            line = ["# "] * (space_size - 1) + ["#"]
        elif row == space_size - 2:
            # Avant-dernière ligne : espace (-) avec le lieu d'atterrissage (*)
            line = ["- "] * (space_size - 1) + ["-"]
            line[landing_col] = "* "
        else:
            # Autres lignes : espace (-)
            line = ["- "] * (space_size - 1) + ["-"]

        # Le vaisseau spatial (o) commence toujours à la première ligne
        if row == 0:
            line[spaceship_col] = "o "

        grid.append(line)

    simulation = {
        "grid_size": space_size,
        "symbols": {
            "space": "-",
            "ground": "#",
            "spaceship": "o",
            "landing_zone": "*",
        },
        "spaceship": {"row": 0, "col": spaceship_col},
        "landing_zone": {"row": space_size - 2, "col": landing_col},
        "grid_rows": ["".join(row) for row in grid],
    }

    return json.dumps(simulation, indent=2)


def main():
    simulation_json = start_simulation()
    print(simulation_json)

    # simulation_parsed = json.loads(simulation_json)
    # print("\nAperçu de la grille:")
    # print("\n".join(simulation_parsed["grid_rows"]))


if __name__ == "__main__":
    main()

