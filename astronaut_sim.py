import random
import threading
import time
from typing import Any
from flask import Flask, render_template, request, jsonify, redirect, url_for

app = Flask(__name__)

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


def start_simulation(spaceship_fuel: float | int) -> dict[str, Any]:
    space_size: int = 16
    landing_zone: dict[str, int] = {"x": random.randint(0, space_size - 1), "y": space_size - 2}
    spaceship_loc: dict[str, int] = {"x": 7, "y": 0}

    simulation: dict[str, Any] = {
        "space_size": space_size,
        "gravity_force": GRAVITY_FORCE,
        "status": STATUS_SPACESHIP_DESCENDING,
        "landing_outcome": "SIMULATION_IN_PROGRESS",
        "thrusters_activated": False,
        "thrusters_activated_on_landing": False,
        "thrusters_remaining_time": 0.0,
        "spaceship_fuel": spaceship_fuel,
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

    if simulation["thrusters_activated_on_landing"]:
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


def sync_thrusters(simulation: dict[str, Any], deadline: float | int, now: float | int) -> dict[str, Any]:
    if simulation["status"] == STATUS_SPACESHIP_LANDED or simulation["spaceship_fuel"] <= 0.0:
        simulation["gravity_force"] = GRAVITY_FORCE
        simulation["thrusters_activated"] = False
        simulation["thrusters_remaining_time"] = 0.0
        return simulation

    spaceship_fuel_usage: int = 5
    gravity_force_thrusters: int = 1

    prev_remaining_time: float | int = simulation["thrusters_remaining_time"]
    remaining_time = max(0.0, round(deadline - now, 2))

    if prev_remaining_time > 0.0:
        propulsion_time = max(0.0, prev_remaining_time - remaining_time)
        max_propulsion_time: float | int = simulation["spaceship_fuel"] / spaceship_fuel_usage
        if propulsion_time >= max_propulsion_time:
            remaining_time = 0.0
            simulation["spaceship_fuel"] = 0.0
        else:
            spaceship_fuel_used = propulsion_time * spaceship_fuel_usage
            simulation["spaceship_fuel"] -= spaceship_fuel_used

    is_activated = remaining_time > 0.0 and simulation["spaceship_fuel"] > 0.0

    simulation["gravity_force"] = gravity_force_thrusters if is_activated else GRAVITY_FORCE
    simulation["thrusters_activated"] = is_activated
    simulation["thrusters_remaining_time"] = remaining_time

    return simulation


active_simulation: dict[str, Any] | None = None
last_update_time: float | int = 0.0

THRUSTERS_DURATION: float | int = 2.0
activated_until: float | int = 0.0

lock = threading.Lock()

NoActiveSimulationError: dict[str, str] = {"error": "La Simulation d'Astronaute n'est pas en cours"}


@app.get("/")
def index():
    global active_simulation
    with lock:
        if active_simulation is not None:
            active_simulation = None
    return render_template("index.html")


@app.post("/start-simulation")
def post_start_simulation():
    global active_simulation, activated_until, last_update_time
    with lock:
        spaceship_fuel: float | int = request.form.get("spaceship_fuel", type=float) or 1000.0
        active_simulation = start_simulation(spaceship_fuel)
        last_update_time = time.monotonic()
        activated_until = 0.0

    return redirect(url_for("get_active_simulation"))


@app.get("/active-simulation")
def get_active_simulation():
    with lock:
        if active_simulation is None:
            return redirect(url_for("index"))

        active_simulation_copy = dict[str, Any](active_simulation)

    return render_template("active_simulation.html", simulation=active_simulation_copy)


@app.get("/active-simulation/data")
def get_active_simulation_data():
    with lock:
        if active_simulation is None:
            return jsonify(NoActiveSimulationError), 404

        return jsonify(active_simulation)


@app.put("/active-simulation/update-simulation")
def put_update_simulation():
    with lock:
        if active_simulation is None:
            return jsonify(NoActiveSimulationError), 404

        active_simulation["space_grid"] = update_simulation(
            active_simulation["space_size"],
            active_simulation["landing_zone"],
            active_simulation["spaceship_loc"],
        )

        return jsonify(active_simulation)


@app.put("/active-simulation/apply-gravity")
def put_apply_gravity():
    global activated_until
    with lock:
        if active_simulation is None:
            return jsonify(NoActiveSimulationError), 404

        now = time.monotonic()
        sync_thrusters(active_simulation, activated_until, now)
        is_activated_before: bool = active_simulation["thrusters_activated"]

        apply_gravity(active_simulation)

        if active_simulation["status"] == STATUS_SPACESHIP_LANDED:
            active_simulation["thrusters_activated_on_landing"] = is_activated_before
            now = time.monotonic()
            sync_thrusters(active_simulation, activated_until, now)

        return jsonify(active_simulation)


@app.put("/active-simulation/move-spaceship")
def put_move_spaceship():
    with lock:
        if active_simulation is None:
            return jsonify(NoActiveSimulationError), 404

        request_json: dict[str, Any] = request.get_json(silent=True) or {}
        direction: str | None = request_json.get("direction") or request.args.get("direction")
        if direction not in ("left", "right"):
            return jsonify({"error": "La direction spécifiée est incorrecte"}), 400

        move_spaceship(active_simulation, direction)
        return jsonify(active_simulation)


@app.put("/active-simulation/sync-thrusters")
def put_sync_thrusters():
    global activated_until
    with lock:
        if active_simulation is None:
            return jsonify(NoActiveSimulationError), 404

        request_json: dict[str, Any] = request.get_json(silent=True) or {}
        is_activate = bool(request_json.get("activate"))
        
        now = time.monotonic()
        sync_thrusters(active_simulation, activated_until, now)

        if (
            is_activate
            and active_simulation["status"] != STATUS_SPACESHIP_LANDED
            and active_simulation["spaceship_fuel"] > 0.0
        ):
            activated_until = now + THRUSTERS_DURATION
            sync_thrusters(active_simulation, activated_until, now)

        return jsonify(active_simulation)


@app.put("/active-simulation/rate-landing")
def put_rate_landing():
    with lock:
        if active_simulation is None:
            return jsonify(NoActiveSimulationError), 404

        rate_landing(active_simulation)

        return jsonify(active_simulation)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")

