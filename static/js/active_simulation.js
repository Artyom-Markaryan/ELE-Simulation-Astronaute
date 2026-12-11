const simulationDataElement = document.getElementById("simulation-data");
let sim = JSON.parse(simulationDataElement.dataset.simulation);
let gravityTimer = null;
let landingRated = false;
let isTickRunning = false;

function render(data) {
    sim = data;
    document.getElementById("grid").textContent = (sim.space_grid || []).join("\n");
    document.getElementById("stats").innerHTML = `
        <div><strong>Position :</strong> x = ${sim.spaceship_loc.x}, y = ${sim.spaceship_loc.y}</div>
        <div><strong>Gravité :</strong> ${sim.gravity_force} m/s</div>
        <div><strong>Zone d'atterrissage</strong> : x = ${sim.landing_zone.x}, y = ${sim.landing_zone.y}</div>
        <div><strong>Propulseurs :</strong> ${sim.thrusters_activated ? "ACTIVÉS" : "DÉSACTIVÉS"} (${sim.thrusters_remaining_time} s)</div>
        <div><strong>Statut :</strong> ${sim.status}</div>
        <div><strong>Carburant :</strong> ${sim.thrusters_fuel}</div>
        <div><strong>Résultat :</strong> ${sim.landing_outcome}</div>
    `;

    const landed = sim.status === "SPACESHIP_HAS_LANDED";
    document.getElementById("btn-left").disabled = landed;
    document.getElementById("btn-right").disabled = landed;
    document.getElementById("btn-thrusters").disabled = landed || sim.thrusters_fuel <= 0;
}

async function sendPut(url, body = null) {
    const options = {
        method: "PUT",
        headers: { "Content-Type": "application/json" }
    };
    if (body !== null) {
        options.body = JSON.stringify(body);
    }
    const res = await fetch(url, options);
    return await res.json();
}

function scheduleGravityTick() {
    if (gravityTimer !== null || isTickRunning || sim.status === "SPACESHIP_HAS_LANDED") {
        return;
    }

    const intervalMs = Math.max(250, (1 / sim.gravity_force) * 1000);
    gravityTimer = setTimeout(async () => {
        gravityTimer = null;
        isTickRunning = true;

        try {
            await sendPut("/active-simulation/sync-thrusters", { activate: false });
            const afterGravity = await sendPut("/active-simulation/apply-gravity");
            render(afterGravity);

            if (afterGravity.status === "SPACESHIP_HAS_LANDED" && !landingRated) {
                landingRated = true;
                const rated = await sendPut("/active-simulation/rate-landing");
                render(rated);
            }
        } finally {
            isTickRunning = false;
            if (sim.status !== "SPACESHIP_HAS_LANDED") {
                scheduleGravityTick();
            }
        }
    }, intervalMs);
}

document.getElementById("btn-left").addEventListener("click", async () => {
    const updated = await sendPut("/active-simulation/move_spaceship", { direction: "left" });
    render(updated);
});

document.getElementById("btn-right").addEventListener("click", async () => {
    const updated = await sendPut("/active-simulation/move_spaceship", { direction: "right" });
    render(updated);
});

document.getElementById("btn-thrusters").addEventListener("click", async () => {
    const updated = await sendPut("/active-simulation/sync-thrusters", { activate: true });
    render(updated);
    scheduleGravityTick();
});

render(sim);
if (sim.status === "SPACESHIP_HAS_LANDED") {
    sendPut("/active-simulation/rate-landing").then(render);
} else {
    scheduleGravityTick();
}
