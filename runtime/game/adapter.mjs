/** Practice-only. Importing this module never starts a manager or game. */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { keys, maps, digest, verifyRelease, controlHash } from "./runner/dist/draw.js";
export const base = path.dirname(fileURLToPath(import.meta.url));
export const runner = path.join(base, "runner");
const release = "fadbabd25addec811066dc87251ce46053160493bc62f1e0b029bebc77a7da02";
const templates = "f12c69d1b883d0333c86619f1f48ba21aabca4cb99cac09876b62b3d460ec213";
export function requireOk(v, message) {
  if (!v) throw Error(message);
}
export function put(file, data) {
  const out = Buffer.isBuffer(data)
    ? data
    : Buffer.from(JSON.stringify(data, null, 2) + "\n");
  fs.writeFileSync(file, out, { flag: "wx", mode: 0o600 });
  return digest(out);
}
export function plan(key) {
  requireOk(typeof key === "string" && Object.hasOwn(keys, key), "Unknown practice lane");
  const reference = keys[key],
    role = key === "test105" || key === "test106" ? "reference" : "challenger";
  const index = Number(key.slice(4)),
    port = 38450 + 10 * index;
  const lane = path.join(base, "lanes", key),
    benchmark = "rocket-" + key;
  return {
    key,
    lane,
    runner,
    reference,
    role,
    port,
    rcon: port + 1,
    udp: port + 2,
    benchmark,
    specPath: path.join(runner, "benchmarks", benchmark + ".json"),
  };
}
export function material(key, { advice = "" } = {}) {
  const info = plan(key),
    { role, reference, benchmark } = info;
  const record = maps[reference];
  const tag = reference === "jehor" ? "JeHor" : "Zaspar";
  const label =
    role === "reference"
      ? tag + " reference"
      : tag + " challenger " + (Number(key.slice(4)) % 2 ? "A" : "B");
  const target = reference === "jehor" ? "1:42:41" : "1:59:01";
  const title = label + " practice";
  const focus =
    role === "reference" ? "Reference strategy practice" : "Independent rocket practice";
  const mapFile = path.join(base, "../initial-practice", reference + "-practice.zip");
  const archive = fs.readFileSync(mapFile);
  const milestones = fs.readFileSync(path.join(base, "milestones.json"));
  requireOk(
    digest(milestones) === templates && verifyRelease(runner) === release,
    "Unrecognized practice release",
  );
  requireOk(
    digest(archive) === record.baseline && fs.realpathSync(mapFile) === mapFile,
    "Practice map mismatch",
  );
  requireOk(
    typeof advice === "string" && advice.length <= 40000,
    "Expected concise practice advice",
  );
  const roster = {
    category: "practice",
    key,
    agents: 1,
    label,
    focus,
    reference,
    role,
    target_seconds: record.target,
    source_version: record.version,
    version: "2.1.28",
    baseline_sha256: record.baseline,
    raw_init_sha256: record.initial,
    record_eligible: false,
  };
  const task = [
    "Launch a rocket in base Factorio as quickly as possible. Your target is " +
      target +
      " on the real clock. Keep going through the first confirmed launch even if you miss that time.",
    "This is a practice game. Use one engineer, normal movement, reach, inventory, day and night and game speed. Use only the assigned factorio.py observations and action jobs. No other games, people, advisers, private logs, replay files, network calls beyond the assigned API, hidden map data, raw commands, operator methods, imported blueprints, state edits, teleports, gifts, time changes, reloads or score manipulation. Keep your code inside the player workspace. Report setbacks honestly.",
    "Build as you learn from actual visible terrain. Salvage what you can, establish fuel and smelting, then automate parts and research. Queue useful hand crafting while walking. Protect power and supplies when leaving. Overlap expansion with science. Verify actual production and consumption through oil, higher science, silo and launch. Do not infer victory from a launch request.",
    advice.trim(),
  ]
    .filter(Boolean)
    .join("\n\n");
  const spec = {
    id: benchmark,
    title,
    task,
    map_gen: { seed: record.seed },
    always_day: false,
    starting_items: "freeplay",
    max_seconds: 57600,
    sample_seconds: 2,
    milestones: JSON.parse(milestones),
    completion: "rocket-launched",
  };
  return {
    info,
    spec,
    archive,
    roster,
    meta: {
      ...roster,
      source_sha256: record.source,
      release_sha256: release,
      control_mod_sha256: controlHash,
    },
  };
}
export function prepare(key, opts = {}) {
  const { info, spec, archive, roster, meta } = material(key, opts);
  const { lane, specPath } = info;
  for (const dir of [path.dirname(lane), path.dirname(specPath)])
    requireOk(fs.realpathSync(dir) === dir, "Unexpected practice destination");
  requireOk(!fs.existsSync(lane) && !fs.existsSync(specPath), "Lane already registered");
  fs.mkdirSync(lane, { mode: 0o700 });
  put(path.join(lane, "baseline.zip"), archive);
  meta.roster_sha256 = put(path.join(lane, "roster.json"), roster);
  meta.benchmark_sha256 = put(specPath, spec);
  put(path.join(lane, "practice.json"), meta);
  return info;
}
export async function launch(key, opts = {}) {
  const { start } = await import("./manager.mjs");
  return start(key, opts);
}
