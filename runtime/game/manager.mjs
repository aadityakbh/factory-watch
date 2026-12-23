/** Explicit, one-lane launch only. The owner assigns capacity and controls lifecycle. */
import fs from "node:fs";
import path from "node:path";
import { createServer } from "node:net";
import { createSocket } from "node:dgram";
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { setTimeout as sleep } from "node:timers/promises";
import { plan, prepare, material, requireOk, put } from "./adapter.mjs";
import { digest, evidence, controlHash } from "./runner/dist/draw.js";
import { trackedMilestones } from "./runner/dist/benchmarks.js";

function free(port, udp = false) {
  return new Promise((resolve, reject) => {
    const sock = udp ? createSocket("udp4") : createServer();
    sock.once("error", reject);
    const done = () => sock.close(resolve);
    if (udp) sock.bind(port, "127.0.0.1", done);
    else sock.listen(port, "127.0.0.1", done);
  });
}
export async function start(key, options = {}) {
  const { lane, runner, port, rcon, udp, benchmark, specPath, reference, role } =
    plan(key);
  const actor = options.actor || process.env.CODEX_BIN;
  requireOk(
    typeof actor === "string" && path.isAbsolute(actor),
    "Provide an absolute CODEX_BIN actor",
  );
  fs.accessSync(actor, fs.constants.X_OK);
  requireOk(
    process.platform === "darwin",
    "A matching local macOS Factorio client is required",
  );
  for (const p of [port, rcon]) await free(p);
  await free(udp, true);
  if (!fs.existsSync(lane)) prepare(key, options);
  else {
    requireOk(!options.advice, "Use advice during preparation only");
    material(key);
    requireOk(
      fs.realpathSync(lane) === lane &&
        fs.readdirSync(lane).sort().join(",") ===
          "baseline.zip,practice.json,roster.json",
      "Practice lane is not pristine",
    );
  }
  const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));
  const proof = fs.readFileSync(path.join(lane, "practice.json"));
  const actorHash = digest(fs.readFileSync(actor));
  const clock = {
    started_at: new Date().toISOString(),
    start_hr_ns: String(process.hrtime.bigint()),
    practice_sha256: digest(proof),
    actor_sha256: actorHash,
  };
  put(path.join(lane, "practice-clock.json"), clock);
  evidence(lane, runner, { ...spec, milestones: trackedMilestones(spec) }, controlHash);
  const operator = randomBytes(24).toString("hex");
  const player = randomBytes(24).toString("hex");
  fs.writeFileSync(path.join(lane, "operator"), operator, { flag: "wx", mode: 0o600 });
  const env = { ...process.env };
  for (const k of Object.keys(env))
    if (/^(AUTORIO_|RACE_|RCON_|OBS_|TIMED_|FACTORIO_API_|PRACTICE_)/.test(k))
      delete env[k];
  for (const [name, value] of Object.entries(options.playerEnv || {})) {
    requireOk(
      /^(PRACTICE_|TIMED_)[A-Z0-9_]+$/.test(name) && typeof value === "string",
      "Unsupported actor environment option",
    );
    env[name] = value;
  }
  Object.assign(env, {
    CODEX_BIN: actor,
    AUTORIO_DATA_DIR: lane,
    AUTORIO_PORT: String(port),
    RCON_PORT: String(rcon),
    RACE_UDP: String(udp),
    RACE_OPERATOR: operator,
    RACE_PLAYER: player,
    RACE_ROLE: key,
    FACTORIO_WINDOW_SIZE: "800x640",
    AUTORIO_STARTUP_SECONDS: "300",
    PRACTICE_LANE: key,
    PRACTICE_REFERENCE: reference,
    PRACTICE_ROLE: role,
  });
  const log = fs.openSync(path.join(lane, "manager.log"), "wx", 0o600);
  let manager, err;
  try {
    manager = spawn(process.execPath, ["dist/server.js"], {
      cwd: runner,
      env,
      detached: true,
      stdio: ["ignore", log, log],
    });
    manager.once("error", (e) => {
      err = e;
    });
    manager.unref();
  } finally {
    fs.closeSync(log);
  }
  const request = async (endpoint, op, body) => {
    const headers =
      op === null
        ? {}
        : op
          ? { "X-Race-Operator": operator }
          : { "X-Race-Player": player };
    const response = await fetch("http://127.0.0.1:" + port + endpoint, {
      headers: { ...headers, "Content-Type": "application/json" },
      method: body ? "POST" : "GET",
      body: body ? JSON.stringify(body) : undefined,
      redirect: "error",
      signal: AbortSignal.timeout(7000),
    });
    return { status: response.status, body: await response.json() };
  };
  let ready = false;
  for (let n = 0; n < 80; n++) {
    if (err) throw err;
    requireOk(
      manager.exitCode === null && manager.signalCode === null,
      "Manager exited before readiness",
    );
    if (fs.existsSync(path.join(lane, "manager.pid"))) {
      requireOk(
        fs.readFileSync(path.join(lane, "manager.pid"), "utf8").trim() ===
          String(manager.pid),
        "Manager PID mismatch",
      );
      let resp;
      try {
        resp = await request("/api/runs", true);
      } catch (e) {
        if (e.cause?.code !== "ECONNREFUSED") throw e;
      }
      if (resp) {
        requireOk(
          resp.status === 200 && resp.body.runs?.length === 0,
          "Manager must have no prior runs",
        );
        ready = true;
        break;
      }
    }
    await sleep(200);
  }
  requireOk(ready, "Manager readiness timeout");
  for (const probe of [
    ["/api/runs", null],
    ["/api/runs", false],
    ["/api/rcon/command", true, {}],
    ["/api/agent/observe/player", true],
  ])
    requireOk(
      (await request(...probe)).status === 403,
      "Manager permission check failed",
    );
  requireOk(digest(fs.readFileSync(actor)) === actorHash, "Actor changed during start");
  const accepted = await request("/api/runs", true, {
    benchmark,
    max_seconds: spec.max_seconds,
    reasoning_effort: "low",
    ...(options.model ? { model: options.model } : {}),
    agent: "codex",
    recording: false,
    capture_video: false,
    terminal: false,
  });
  requireOk(
    accepted.status === 202 &&
      accepted.body.id &&
      accepted.body.benchmark?.id === benchmark,
    "Practice start refused. Check manager log before another attempt.",
  );
  return {
    key,
    lane,
    id: accepted.body.id,
    state: accepted.body.state,
    port,
    managerPid: manager.pid,
    role,
    reference,
  };
}
