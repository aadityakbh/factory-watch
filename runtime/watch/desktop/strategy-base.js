// Keep the original Watch renderer and use the five Zaspar phases for live practice.
// Replace only the six inputs to that renderer. The archive has its own clock.
(() => {
  "use strict";
  // Each page owns its data feed. Swarm already has live clocks in /api/swarm.
  // Loading the game renderer here would also start six hidden canvases and
  // independent board, replay, and live polling loops.
  const nav = document.querySelector("header nav");
  const go = (where) => {
    if (location.hash !== "#" + where) location.hash = where;
    location.reload();
  };
  if (location.hash === "#swarm") {
    const home = document.getElementById("home");
    home.textContent = "Watch";
    home.onclick = () => go("live");
    const archive = document.createElement("button");
    archive.className = "fwBack";
    archive.textContent = "Archive";
    archive.onclick = () => go("archive");
    nav.append(archive);
    document.body.classList.add("streamWall", "analyticsOnly");
    document.title = "Factory Watch · Swarm analytics";
    const message = document.getElementById("sync");
    message.textContent = "Loading analytics…";
    const css = document.createElement("link");
    css.rel = "stylesheet";
    css.href = "/swarm.css";
    document.head.append(css);
    const load = () => {
      const js = document.createElement("script");
      js.src = "/swarm.js";
      js.onerror = () => {
        js.remove();
        message.textContent = "Reconnecting…";
        setTimeout(load, 5000);
      };
      js.onload = () => {
        message.hidden = true;
        const panel = document.getElementById("swarmPanel");
        // Swarm closes via its own button, Escape or a navigation link.
        // The overlay uses history.replaceState, without firing hashchange.
        if (panel)
          new MutationObserver(() => {
            if (panel.hidden && location.hash !== "#archive") go("live");
          }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
      };
      document.head.append(js);
    };
    document.body.hidden = false;
    load();
    return;
  }
  window.addEventListener("hashchange", () => {
    if (location.hash === "#swarm") location.reload();
  });
  const archival = location.hash === "#archive";
  window.factoryStream = !archival;
  window.factoryTabs = true;
  const main = document.createElement("script");
  main.src = "/wall.js";
  main.onload = () => {
    const swarm = btn(nav, "fwBack", "Swarm analytics", () => go("swarm"));
    swarm.id = "swarmTab";
    label($("home"), "Watch");
    $("home").classList.toggle("active", !archival);
    $("home").setAttribute("aria-current", archival ? "false" : "page");
    $("home").onclick = () => {
      if (archival || location.hash === "#swarm") go("live");
      else if (dialog.open) dialog.close();
    };
    const link = btn(nav, "fwBack", "Archive", () => {
      if (!archival) go("archive");
      else $("archived").click();
    });
    link.classList.toggle("active", archival);
    if (archival) link.setAttribute("aria-current", "page");
    document.body.classList.toggle("streamWall", !archival);
    if (archival) {
      document.body.hidden = false;
      const stamp = finishLine;
      finishLine = (t) => {
        const end = finishTick();
        return end && t > end ? clock((t - end) / 60) + " past Zaspar’s finish" : stamp(t);
      };
      return;
    }
    // A long practice run can outlast the recording. Never project a reference
    // beyond its last observation or compare an old count to the current clock.
    const sampleAt = (r, t = r.tick) =>
      r.scale?.findLast((p) => p.minute * 3600 <= t && scaleData[p.minute]);
    const metricNames = {
      iron: "Iron plates made",
      greenUsed: "Green packs used",
      blue: "Blue made",
      blueUsed: "Blue packs used",
      ironPerMinute: "Iron/min",
    };
    const pair = (a, k, format = amount) =>
      Number.isFinite(a?.us?.[k]) && Number.isFinite(scaleData[a?.minute]?.[k])
        ? format(a.us[k]) + " vs " + format(scaleData[a.minute][k])
        : "No sample";
    const subtitle = (e) => (e?.step != null ? e.label + " placed" : splitName(e?.label || ""));
    const proof = (r) =>
      r.continuous && r.launches === 1 ? "Full game won" :
      r.verifiedFromStart
        ? "Verified from start"
        : r.startTick > 751
          ? "Checkpoint test"
          : r.startTick === 751 ? "From start" : "Start unknown";
    const tag = (i) => "Game " + String.fromCharCode(65 + i);
    const split = paceAnchor;
    const timing = (e, k) => {
      if (!e) return "—";
      const seconds = Math.round(e[k] / 60);
      const hours = Math.round(Math.max(e.us, e.ref) / 60) >= 3600;
      const prefix = hours && seconds < 3600 ? "00:" : "";
      return (e.approx ? "≈" : "") + prefix + clock(seconds);
    };
    const gap = (e) => paceScore(e)?.text || "No matching action";
    const clocks = (e) => "Ours " + timing(e, "us") + " · " + (e.runner || "Zaspar") + " " + timing(e, "ref");
    const moves = (r) =>
      r.lastStep != null
        ? amount(r.completed ?? 0) + " / " + amount(r.lastStep + 1) + " moves"
        : "Waiting for moves";
    const hint = (e) =>
      e.approx
        ? "Approximate. Clocks show the first recorded samples. Overlapping windows cannot establish who was first."
        : "The split uses the exact placement ticks. Clocks are rounded to seconds.";

    const original = {
      sync: syncEngines,
      caption: trialCaption,
      chapter: chapterState,
      log: inspectEngine,
      compare: trialLog,
      advance: advanceTrial,
    };
    let snapshot = null,
      stale = false,
      entries = [];
    function scienceLabel(value) {
      return String(value || "").replace(/production[-_ ]science[-_ ]pack/gi, "purple science");
    }
    function compact(s) {
      return scienceLabel(s).replaceAll("-", " ").replaceAll("_", " ");
    }
    const amount = (x) => (Number.isFinite(x) ? count(Math.floor(x)) : "—");
    const timed = (r) => (r.tick ? clock(r.tick / 60) : "Starting");
    function title(r) {
      if (r.type === "Guest") return "Zaspar · replay test";
      const code = r.name;
      const guided = /^uct68-(\d+)-(\d+)$/.exec(code);
      if (guided) return "Tree search · " + guided[1] + "." + (+guided[2] + 1);
      const supply = /^(lab-boost|science-push)-(\d+)-(\d+)$/.exec(code);
      if (supply) return supply[2] + " per machine · " + supply[3] + " extra per lab";
      const paired = /^cross68-([01])([01])([01])$/.exec(code);
      if (paired)
        return (
          (paired[3] === "1" ? "Plastic" : "Iron") +
          " first · " +
          (paired[1] === "1" ? 19 : 16) +
          " sets · " +
          (paired[2] === "1" ? 24 : 12) +
          " furnaces"
        );
      const labs = /^lab-swap(\d+)(early)?$/.exec(code);
      if (labs) return "Supply " + labs[1] + " labs" + (labs[2] ? " early" : "");
      const rush = /^(lab|rapid-)(\d+)(d|late)?$/.exec(code);
      if (rush)
        return (
          (rush[1] === "lab" ? "Lab supply" : "Belt delivery") +
          " · " +
          rush[2] +
          " sets" +
          (rush[3] === "d" ? " + extra" : rush[3] ? " late" : "")
        );
      const pair = /^paired([45])-(late|wide|first|split)$/.exec(code);
      if (pair)
        return (
          pair[1] +
          " blue assemblers · " +
          {
            late: "Refill later",
            wide: "Refill first",
            split: "Split delivery",
            first: "First batch",
          }[pair[2]]
        );
      if (code.startsWith("triple-"))
        return (
          "Blue science · " +
          ({
            first: "1 delivery",
            top: "5 deliveries",
            line: "3 deliveries",
            short: "2 deliveries",
            reverse: "4 deliveries",
            fast: "3 trips · smaller circuit batch",
          }[code.slice(7)] || compact(code.slice(7)))
        );
      if (code === "blue70-start") return "Blue science · From the start";
      const blue = /^(give70|blue70)-(\d+)-(\d+)$/.exec(code);
      if (blue)
        return (
          ["Gear supply", "Boilers first", "Build first"][+blue[2]] +
          " · " +
          (blue[1] === "blue70" ? "4 per pickup" : blue[3] === "1" ? "2 lab trips" : "1 lab trip")
        );
      if (code === "tree68-start") return "Tree search · From the start";
      if (code === "manual68-start") return "Hand-planned route · From the start";
      if (code === "sulfur62-start") return "Sulfur · from start";
      let mix = code.match(
        /^(power62|flow54|engine64|plastic58|fuel64|kits64|gear64|drive64|stream64|science68|smart68)-(\d+)-(\d+)$/,
      );
      if (mix) {
        const plan = {
          power62: [
            "Labs first",
            "Fuel first",
            "Red first",
            "Red, then fuel",
            "Fuel, then green",
            "Gears first",
          ],
          flow54: ["Labs first", "Pipes first", "Red first", "Belts first"],
          plastic58: [
            "Iron first",
            "Labs first",
            "Iron, then gears",
            "Plastic first",
            "Gear stock",
          ],
          engine64: [
            "Labs first",
            "Parts first",
            "Coal first",
            "Refuel first",
            "Engines first",
            "Refuel before labs",
          ],
        };
        const unit = mix[1].includes("64") ? "engines" : "packs";
        return (
          (plan[mix[1]]?.[Number(mix[2])] || "Plan " + (+mix[2] + 1)) + " · " + mix[3] + " " + unit
        );
      }
      if (code.endsWith("-start")) return "Fresh start · " + compact(code.slice(0, -6));
      const a = code.match(/^(?:chem-(feed|paid|load)50|water54|stock44|pipe44)-(\d+)-(\d+)$/);
      if (a) {
        const topic = code.startsWith("pipe")
          ? a[3] + " pipe crafts"
          : code.startsWith("stock")
            ? a[3] + " gears"
            : a[3] + " packs";
        const task =
          code.startsWith("pipe") || code.startsWith("stock")
            ? "Oil"
            : code.startsWith("water")
              ? "Water"
              : "Lab feed";
        return task + " " + String.fromCharCode(65 + Number(a[2])) + " · " + topic;
      }
      return compact(code).replace(/^./, (s) => s.toUpperCase());
    }
    function why(r) {
      if (r.infrastructure)
        return (
          {
            "wall limit": "Run exceeded the computer time limit",
            "command time limit": "Controller time limit reached",
            "engine failed": "Engine exited without a result",
            "no new decision log": "No new input log before timeout",
          }[r.reason] || "Engine interrupted"
        );
      const [err, item, qty] = String(r.reason || "").split(":");
      if (err === "approach") return "Still walking to the next task";
      if (err === "transfer_blocked")
        return item ? compact(item).replace(/^./, s => s.toUpperCase()) + " transfer blocked" : "Transfer blocked";
      if (err === "cannot_craft") return "Can’t craft " + compact(item);
      if (err === "short")
        return (
          "Short on " +
          compact(item).replace("iron gear wheel", "gears") +
          (qty ? " · " + qty + " available" : "")
        );
      if (err === "no_entity")
        return "Couldn’t find the " + compact(item || "machine") + " at the planned spot";
      if (err === "no_path") return "No walking path to the next stop";
      if (err === "not_visible") return "Target outside visible area";
      if (err === "full")
        return (
          (r.action === "extract" ? "Inventory full · " : "Destination full · ") + compact(item).replace("iron gear wheel", "gears")
        );
      if (err === "source_empty")
        return r.action === "insert"
          ? "No " + compact(item) + " left to deliver"
          : "No " + compact(item) + " to collect";
      if (err === "cannot_build") return "Couldn’t place " + compact(item);
      if (err === "missing_item") return compact(item) + " unavailable";
      return compact(r.reason) || "Test stopped early";
    }
    function stage(r) {
      if (r.type === "Guest") return speedChapters.findLastIndex(([t]) => t <= r.tick);
      const s = r.stats || {};
      if (!r.tick && r.startTick > 751)
        return r.sites?.some((b) => b[2] === "oil-refinery")
          ? 4
          : r.sites?.some((b) => b[2] === "electric-mining-drill")
            ? 3
            : 0;
      if (s.BlueUsed || s.Blue || s.RedCircuits || s.Plastic || s.Sulfur) return 5;
      if (s.Green || s.GreenMade || s.Crude || s.Gas) return 4;
      if (s.Installed || s.Drills) return 3;
      if (s.Red || s.Steam) return 2;
      return s.Iron ? 1 : 0;
    }
    function pace(r) {
      if (r.type === "Guest") return "Human inputs · " + r.version;
      const a = sampleAt(r);
      if (a) return a.minute + "m · Iron made " + pair(a, "iron") + " · " + proof(r);
      return r.target
        ? (r.state === "running" ? "Testing to " : "Test goal · ") +
            clock(r.target * 60) +
            " game time"
        : "Measuring the first split";
    }
    // Only compare readings taken at the same absolute game tick. A split is
    // useful for analysis but its timing does not determine the overall lead.
    const nouns = {
      blueUsed: "blue packs used",
      blue: "blue packs made",
      greenUsed: "green packs used",
      iron: "iron plates made",
    };
    /* WATCH_SCORE */
    // Output samples stay in the log as supporting evidence. Never convert
    // a difference in output into an estimate of time to launch.
    function outputAt(a) {
      const k = ["blueUsed", "greenUsed", "iron"].find((key) => scaleData[a?.minute]?.[key] > 0);
      if (!k || !Number.isSafeInteger(a.us?.[k]) || a.us[k] < 0) return null;
      const us = a.us[k], ref = scaleData[a.minute][k];
      return { k, us, ref, diff: us - ref, what: nouns[k],
        detail: metricNames[k] + " at " + a.minute + " min · Ours " + amount(us) + " · JeHor " + amount(ref) };
    }
    function trend(r, a) {
      const p = outputAt(a);
      if (!p) return "";
      const prior = r.scale?.find((x) => x.minute === a.minute - 2);
      if (!prior || ![prior.us?.[p.k], scaleData[prior.minute]?.[p.k]].every(Number.isFinite)) return "";
      const ours = p.us - prior.us[p.k],
        theirs = p.ref - scaleData[prior.minute][p.k];
      if (ours < 0 || theirs < 0) return "";
      const start = prior.us[p.k] - scaleData[prior.minute][p.k],
        delta = Math.abs(p.diff) - Math.abs(start);
      const result =
        Math.sign(p.diff) !== Math.sign(start)
          ? ""
          : delta > 0
            ? " The gap grew by " + amount(delta) + "."
            : delta < 0
              ? " The gap narrowed by " + amount(-delta) + "."
              : " The gap held steady.";
      return (
        "Minutes " +
        prior.minute +
        "–" +
        a.minute +
        " · " +
        amount(ours) +
        " vs " +
        amount(theirs) +
        " " +
        p.what +
        "." +
        result
      );
    }
    function statusLine(r) {
      if (r.continuous && !r.research) return Number.isInteger(r.parts)
        ? amount(r.parts) + " of 100 rocket parts" : "Replaying the earlier win";
      const raw = r.research;
      if (!raw || raw === "-" || !Number.isFinite(r.progress))
        return (
          scienceLabel(r.stage).replace(/^./, (s) => s.toUpperCase()) || "Waiting for the factory"
        );
      const text =
        {
          "advanced-material-processing": "Steel furnaces",
          "advanced-material-processing-2": "Electric furnaces",
          "advanced-circuit": "Red circuits",
          "chemical-science-pack": "Blue science",
          "production-science-pack": "Purple science",
          "logistic-science-pack": "Green science",
          "advanced-oil-processing": "Advanced oil",
          "sulfur-processing": "Sulfur",
          "rocket-silo": "Rocket silo",
        }[raw] || compact(raw).replace(/^./, (s) => s.toUpperCase());
      return text + " research · " + researchPercent(r.progress);
    }
    const topic = (r) =>
      r.continuous && r.name === "launch-practice" ? "84h win replay · new ending" :
      r.strategyNote?.title ||
      (r.type === "Guest"
        ? "Zaspar’s recorded route"
        : r.group === "control-checks"
          ? r.name?.startsWith("equal-")
            ? "Ignore score differences"
            : r.name?.startsWith("withheld-")
              ? "Hide the first round’s scores"
              : "Repeat the same opening"
          : /^press1/.test(r.name)
            ? "Sustain late blue science"
            : /^bank29/.test(r.name)
              ? "Supply the expanded labs"
              : /-start$/.test(r.name)
                ? "Replay from the crash site"
                : r.target >= 90
                  ? "Keep late research moving"
                  : r.target >= 60
                    ? "Supply blue science"
                    : r.target >= 40
                      ? "Scale research and oil"
                      : r.target >= 25
                        ? "Expand early production"
                        : r.target
                          ? "Build the first factory"
                          : "Waiting for the next test");
    function pressure(r) {
      const l = r.labSnapshot,
        s = r.stats || {};
      if (r.infrastructure) return "Engine interrupted";
      if (l?.missing > 0 && l.missing === l.total) return "All " + l.total + " labs need packs";
      if (s.Installed > 0 && s.Powered < s.Installed)
        return amount(s.Installed - s.Powered) + " drills lack power";
      if (l?.missing > 0 && l.missing * 2 >= l.total)
        return l.missing + " of " + l.total + " labs need packs";
      if (s.Installed > 0 && s.Drills * 2 < s.Installed)
        return amount(s.Drills) + " of " + amount(s.Installed) + " drills mining";
      if (l?.total) return l.working + " of " + l.total + " labs working";
      if (s.Installed) return amount(s.Drills) + " of " + amount(s.Installed) + " drills mining";
      return r.stage || "Waiting for a sample";
    }
    function diagnosis(r) {
      const l = r.labSnapshot,
        s = r.stats || {},
        a = sampleAt(r);
      const prev = r.scale?.find((x) => x.minute === a?.minute - 2);
      if (r.type === "Guest")
        return "Compare the recorded route separately from autonomous attempts.";
      if (r.infrastructure)
        return "Retry the same plan. A computer interruption tells us nothing about the route.";
      if (r.state === "cut") {
        const reason = why(r);
        if (stopLabel(r) === "Game time limit")
          return "The plan was unfinished at minute " + r.target + ". Last recorded activity · " + reason + ".";
        if (r.reason?.startsWith("short:")) return reason + ". Split the pickup or wait for stock.";
        if (r.reason?.startsWith("full:"))
          return reason + ". Reduce the batch or clear space first.";
        return reason + ". Rework this step before replaying.";
      }
      if (s.Installed > 0 && s.Powered < s.Installed)
        return "Restore power to the drills before expanding the factory.";
      if (s.Installed > 0 && s.Drills * 4 < s.Installed && Number.isFinite(a?.us.ironPerMinute))
        return (
          amount(s.Drills) +
          " of " +
          amount(s.Installed) +
          " drills active. Check where the ore or plates back up before expanding."
        );
      if (l?.missing > 0 && l.missing * 2 >= l.total)
        return pressure(r) + ". Check delivery and production before building more labs.";
      if (prev && a.us.blue > 0 && prev.us.blue === a.us.blue)
        return "Blue output stayed flat for two minutes. Check engines, sulfur and red circuits.";
      if (s.Installed > 0 && s.Drills * 2 < s.Installed)
        return pressure(r) + ". Check for blocked output or depleted ore.";
      if (r.group === "control-checks")
        return "Compare the next round with and without feedback. One trial cannot settle it.";
      if (prev && Number.isFinite(a.us.iron) && a.us.iron === prev.us.iron)
        return "No new iron in two minutes. Check fuel and clear the furnace outputs.";
      if (!a) return "Wait for a matching game minute before judging the route.";
      return (
        trend(r, a) ||
        "Check whether the next research step finishes earlier before keeping this change."
      );
    }
    function assessment(r, review = false, a = sampleAt(r)) {
      if (review)
        return {
          kind: "Replay",
          body: trend(r, a) || "Only measurements available at this point are shown.",
        };
      if (stale)
        return {
          kind: "Offline",
          body: "Showing the last reading. The test status may have changed.",
        };
      if (r.infrastructure) return { kind: "Retry", body: diagnosis(r) };
      const n = r.strategyNote || {};
      if (r.type === "Guest") return { kind: "Reference", body: diagnosis(r) };
      if (r.state === "running") return { kind: "Testing", body: n.why || diagnosis(r) };
      const text = n.next || diagnosis(r);
      const kind =
        n.decision === "archive" || /^Drop\b/i.test(text)
          ? "Archive"
          : /^Retry\b/i.test(text)
            ? "Retry"
            : r.state === "cut" || /^(Change|Revise|Reduce|Split)\b/i.test(text)
              ? "Revise"
              : /^Replay\b/i.test(text) && !r.verifiedFromStart
                ? "Verify"
                : /^Keep\b/i.test(text) || n.decision === "keep"
                  ? "Keep"
                  : "Review";
      return { kind, body: text.replace(/^(Keep|Replay)\. /, "") };
    }
    function explain(box, r) {
      const a = sampleAt(r),
        gap = outputAt(a),
        n = r.strategyNote || {},
        advice = assessment(r);
      const panel = el(box, "section", "reviewPanel");
      el(panel, "h3", "", topic(r));
      if (n.why && r.state !== "running") el(panel, "p", "", n.why);
      if (gap) {
        el(panel, "b", "", "Output at the same game minute");
        el(panel, "p", "", gap.detail + ". " + trend(r, a));
      } else el(panel, "p", "", "No matched game minute yet.");
      const l = r.labSnapshot,
        s = r.stats || {};
      const facts = [];
      if (l?.total)
        facts.push(l.working + " of " + l.total + " labs working", l.missing + " missing packs");
      if (Number.isFinite(s.Drills) && s.Installed)
        facts.push(amount(s.Drills) + " of " + amount(s.Installed) + " drills mining");
      if (facts.length)
        el(
          panel,
          "p",
          "muted",
          "At " + clock((r.sample || r.tick) / 60) + " · " + facts.join(" · "),
        );
      if (r.comparisonRun) {
        const b = r.comparisonRun,
          v = b.values;
        el(panel, "b", "", "Change from " + b.name + " at " + b.minute + "m");
        el(
          panel,
          "p",
          "",
          Object.entries({
            ...metricNames,
            mining: "Drills mining",
            copper: "Copper",
            circuits: "Circuits",
          })
            .filter(([k]) => v[k])
            .map(([k, label]) => label + " " + v[k].map(amount).join(" → "))
            .join("   ·   "),
        );
        el(
          panel,
          "small",
          "",
          "Same starting save and time limit. Multiple changes may contribute.",
        );
      }
      const origin =
        r.infrastructure || stale
          ? "Watch"
          : r.state === "running"
            ? n.why
              ? "Agent"
              : "Watch"
            : n.next
              ? "Agent"
              : "Watch";
      el(
        panel,
        "h4",
        "",
        (origin === "Agent" ? teamName(r) + " agent" : origin) + " · " + advice.kind,
      );
      el(panel, "p", "", advice.body);
      if (origin === "Agent" && !r.infrastructure && r.state !== "cut")
        el(panel, "p", "muted", "Watch · " + diagnosis(r));
      if (r.state === "cut") el(panel, "p", "muted", "Stop reason · " + why(r));
      el(
        panel,
        "small",
        "",
        "Keep means reuse the idea. Archive means retire this version and keep its evidence. Neither verdict is a launch.",
      );
    }
    function teamName(r) {
      return raceOwner(r);
    }
    function signedDecisions(box) {
      const recent = snapshot.reviewHistory || [];
      if (!recent.length) return;
      const hero = el(box, "section", "latestReviews");
      el(hero, "h3", "", "Latest decisions by team");
      const groups = [...new Set(recent.map(teamName))];
      for (const group of groups) {
        const items = recent.filter((r) => teamName(r) === group);
        const latest = items[0];
        const show = (where, r) => {
          const g = outputAt(r.reading),
            n = r.strategyNote;
          const status = r.verifiedFromStart
            ? "Verified from start"
            : r.state === "cut"
              ? "Stopped"
              : "Test completed";
          el(where, "b", "", n.title);
          el(
            where,
            "p",
            "muted",
            status + " · " + r.name + (g ? " · " + g.detail : ""),
          );
          el(where, "p", "", n.next);
        };
        const line = el(hero, "section", "reviewPanel teamDecision");
        el(line, "h4", "", teamName(latest));
        show(line, latest);
        if (items.length > 1) {
          const more = el(line, "details");
          el(
            more,
            "summary",
            "",
            items.length - 1 + " earlier " + (items.length === 2 ? "decision" : "decisions"),
          );
          for (const r of items.slice(1)) show(el(more, "div", "olderDecision"), r);
        }
      }
    }

    function trialKey(r) {
      const id = r.trialId ? r.group + "/" + r.trialId : r.key;
      return id + "-" + r.started;
    }
    function convert(r) {
      const pts = r.points || [],
        tick = r.tick || 0,
        k = r.step ?? 0,
        [x, y] = r.coords || [];
      const frames = pts.filter((p) => p[0] < tick);
      frames.push([tick, x, y, k, r.phase || r.state]);
      const ops = Object.fromEntries(frames.map((f) => [f[3], [r.action || "observe", "", 0]]));
      const d = {
        id: trialKey(r),
        state: r.state === "running" ? "running" : r.state === "passed" ? "completed" : "blocked",
        liveRow: r,
        receivedAt: performance.now(),
        batch: true,
        name: "checkpoint." + r.name,
        frames,
        ops,
        flow: { r: r.research, progress: r.progress },
        afterTick: r.startTick || 0,
        after: r.afterStep ?? -1,
        last: r.lastStep ?? k,
        // Older feeds omit the build step and can only show a final layout.
        build: (r.sites || []).map(([x, y, kind, step = -1]) => [x, y, kind, step]),
        start: r.started,
        stamp: r.ended || snapshot.now,
      };
      return d;
    }
    /* WATCH_PACE */
    /* WATCH_CARD */
    const summary = raceBar;
    // The main poll keeps all score and history features, including the verified full game.
    syncEngines = function () {};
    fastStats = summary;
    chapterState = function (c, fast) {
      return fast && c.d?.liveRow ? stage(c.d.liveRow) : original.chapter(c, fast);
    };
    advanceTrial = function (c, now, delta, follow) {
      if (c.d.liveRow && !c.rate) {
        const a = c.d.frames,
          end = a.at(-1)[0];
        if (c.following !== c.d) {
          const same = c.following?.id === c.d.id;
          c.fromTick = same && c.t != null ? Math.min(end, Math.max(c.t, a[0][0])) : a[0][0];
          c.following = c.d;
        }
        const start = c.fromTick;
        if (c.d.liveRow.state !== "running" || end === start || !c.d.liveRow.points?.length)
          c.t = end;
        else {
          const elapsed = now - (c.d.receivedAt || now);
          c.t = Math.max(
            c.t ?? start,
            start,
            Math.min(end, start + ((end - start) * elapsed) / 620),
          );
        }
        return c.avg;
      }
      return original.advance(c, now, delta, follow);
    };
    trialCaption = function (c, follow, speed, t, x, y, k, op, meaning, state) {
      const r = c.d.liveRow;
      if (!r) return original.caption(c, follow, speed, t, x, y, k, op, meaning, state);
      const running = r.state === "running";
      c.ended = false;
      const displayTick = c.rate ? t : r.tick,
        e = split(r, displayTick),
        a = sampleAt(r, displayTick);
      if (!c.lane) {
        c.lane = document.createElement("span");
        c.lane.className = "slotLetter";
        c.lane.textContent = String.fromCharCode(65 + c.i);
        c.lane.setAttribute("aria-label", tag(c.i));
        c.name.parentNode.parentNode.prepend(c.lane);
      }
      if (c.captionRow !== r)
        c.name.title = tag(c.i) + " · " + title(r) + " · " + r.name + " · " + r.version;
      const end = c.endBadge || (c.endBadge = el(c.canvas.parentNode, "span", "endBadge"));
      if (end.hidden) end.hidden = false;
      const badgeState =
        stale || c.rate
          ? "review"
          : running
            ? "live"
            : r.infrastructure
              ? "review"
              : r.state === "cut"
                ? "stopped"
                : "reached";
      if (end.dataset.outcome !== badgeState) end.dataset.outcome = badgeState;
      if (c.captionRow !== r || stale)
        end.title = stale
          ? "Connection lost. Showing the last reading."
          : r.infrastructure
            ? "Computer interruption. Excluded from gameplay results."
            : running
              ? "Factorio is running"
              : r.state === "cut"
                ? "Stopped before the test goal"
                : proof(r) + " · Finished the assigned moves. Only a confirmed rocket wins.";
      label(c.timer, r.tick ? clock((c.rate ? t : r.tick) / 60) : "Starting");
      const reading = (c.rate ? "Replay time " : "Game time ") + c.timer.textContent;
      if (c.timer.getAttribute("aria-label") !== reading) c.timer.setAttribute("aria-label", reading);
      if (c.captionRow !== r)
        c.timer.title =
          r.continuous ? "Game time · the replay card shows real time and average speed below" : "Game clock · " + (r.target ? "Test limit " + clock(r.target * 60) : "No fixed limit");
      paceCard(c, r, a, displayTick, e);
      c.captionRow = r;
    };
    inspectEngine = function (c) {
      const r = c?.d?.liveRow;
      if (!r) return original.log(c);
      detail(topic(r) + " · " + timed(r));
      const box = el(m, "section", "engineDetails");
      el(
        box,
        "h3",
        "",
        stale
          ? "Last reading"
          : r.state === "running"
            ? "Live engine"
            : r.infrastructure
              ? stopLabel(r) + " · Unscored"
              : r.state === "cut"
                ? stopLabel(r) + " · " + why(r)
                : r.continuous && r.launches === 1
                  ? "Verified full win · rocket launch confirmed"
                : r.verifiedFromStart
                  ? "Verified from start · five logs matched"
                  : "Test ended · assigned moves completed",
      );
      explainPace(box, r, c.rate ? c.t : r.tick);
      explain(box, r);
      el(box, "p", "", r.name + " · " + r.version + " · " + pace(r));
      el(
        box,
        "p",
        "muted",
        r.type === "Guest"
          ? "Human replay with edited inputs. This is separate from the bot."
          : "The map shows recorded positions and earlier builds. The five phases are milestones. Each bar covers one step, regardless of duration.",
      );
      el(
        box,
        "p",
        "",
        moves(r) +
          " · " +
          Math.max(0, (r.ended || snapshot.now) - r.started).toFixed(1) +
          "s real · " +
          (r.startTick > 751 ? "From save " + clock(r.startTick / 60) : "From start"),
      );
      if (r.scale?.length) {
        el(box, "h3", "", "Output at the same game time · Us vs JeHor");
        el(
          box,
          "p",
          "",
          "Each pair shows our count first. Iron per minute covers the preceding two minutes. Science use is the recorded consumption counter. A dash means no matching reading.",
        );
        const t = el(box, "table", "batchTable"),
          h = el(t, "tr");
        for (const col of ["Minute", ...Object.values(metricNames)]) el(h, "th", "", col);
        for (const a of [...r.scale].reverse()) {
          if (c.rate && a.minute * 3600 > c.t) continue;
          const tr = el(t, "tr");
          el(tr, "td", "", a.minute + "m");
          for (const key of Object.keys(metricNames))
            el(
              tr,
              "td",
              "",
              Number.isFinite(a.us?.[key]) && Number.isFinite(scaleData[a.minute]?.[key])
                ? pair(a, key, (n) => n.toLocaleString("en-US")).replace(" vs ", " / ")
                : "—",
            );
        }
      }
      if (r.splits?.length) {
        el(box, "h3", "", "Milestones · game time");
        el(
          box,
          "p",
          "",
          "Cards follow drills, then green and blue research. This table includes every timed action. When players do tasks in a different order, the difference between two gaps need not be time lost.",
        );
        const t = el(box, "table", "batchTable"),
          header = el(t, "tr");
        for (const key of ["Step", "Us", "Zaspar", "Gap"]) el(header, "th", "", key);
        for (const e of [...r.splits].reverse()) {
          if (e.us > (c.rate ? c.t ?? r.tick : r.tick)) continue;
          const tr = el(t, "tr");
          for (const k of [subtitle(e), timing(e, "us"), timing(e, "ref"), gap(e)])
            el(tr, "td", "", k);
        }
      }
      const stats = r.stats || {};
      el(box, "h3", "", "Engine log");
      el(box, "p", "muted", "Latest action · " + (scienceLabel(r.move) || "Pending"));
      el(
        box,
        "p",
        "",
        Object.entries(stats)
          .map(
            ([k, v]) =>
              (({
                Red: "Red used",
                Drills: "Drills mining",
                Green: "Green used",
                Blue: "Blue made",
                Purple: "Purple made",
                PurpleMade: "Purple made",
              })[k] || k) +
              " " +
              amount(v),
          )
          .join(" · "),
      );
      const table = el(box, "table", "batchTable"),
        tr = el(table, "tr");
      for (const h of ["Game time", "Move", "Action", "Result"]) el(tr, "th", "", h);
      for (const e of r.logs || []) {
        const row = el(table, "tr");
        for (const t of [
          clock(e.tick / 60),
          count(e.step + 1),
          scienceLabel(e.move),
          e.event === "done" ? "Done" : compact(e.event),
        ])
          el(row, "td", "", t);
      }
      if (!r.logs?.length) el(box, "p", "", "No action receipts in this reading.");
    };
    function compare() {
      detail("Team review · JeHor Any% target");
      const box = el(m, "section", "engineDetails");
      const hour = snapshot.race?.hour || snapshot.lastHour;
      summarizeRace(box);
      verifiedCases(box);
      el(
        box,
        "p",
        "",
        "The live science bars and production counts use JeHor’s two-minute samples. The placement clocks and detailed action log use Zaspar’s route on this map. A fast split cannot predict a launch.",
      );
      if (hour)
        el(
          box,
          "p",
          "muted",
          amount(hour.total) +
            " tests in the past hour · " +
            amount(hour.passed) +
            " finished their orders · " +
            amount(hour.cut) +
            " stopped · " +
            amount(hour.infra || 0) +
            " computer interruptions excluded.",
        );
      el(
        box,
        "p",
        "muted",
        "Each game runs a fixed plan. The team can reuse a completed sequence of actions or change the order of waiting tests. The current game keeps its original actions.",
      );
      showHandoff(box);
      signedDecisions(box);
      const trials = currentTrials()
        .map((c) => ({ i: c.i, r: c.d.liveRow }))
        .filter((c) => c.r);
      for (const live of [true, false]) {
        const group = trials.filter((c) => (c.r.state === "running") === live);
        if (!group.length) continue;
        el(box, "h3", "", live ? "What the team is testing" : "What to keep or archive");
        for (const { r, i } of group) {
          const line = el(box, "section", "reviewPanel"),
            v = assessment(r),
            g = outputAt(sampleAt(r));
          el(line, "b", "", tag(i) + " · " + topic(r));
          el(
            line,
            "p",
            "muted",
            g ? g.detail : "Waiting for a shared measurement",
          );
          el(
            line,
            "p",
            "",
            (r.strategyNote?.[live ? "why" : "next"] && !r.infrastructure && !stale
              ? teamName(r) + " agent"
              : "Watch") +
              " · " +
              v.kind +
              " · " +
              v.body,
          );
          btn(line, "textbutton", "Read the evidence ↗", () => {
            dialog.close();
            inspectEngine({ d: { liveRow: r } });
          });
        }
      }
      for (const [name, id] of [
        ["How to launch", "how"],
        ["Replay last moves", "gridSwitch"],
        ["Past runs", "archived"],
      ]) {
        btn(box, "textbutton", name + " ↗", () => {
          dialog.close();
          $(id).click();
        });
      }
      btn(box, "textbutton", "Task comparisons ↗", () => {
        dialog.close();
        taskScores();
      });
      btn(box, "textbutton", "Full win and six endings ↗", () => link.click());
    }
    trialLog = compare;
    const sync = () => {
      const list = visibleRuns(snapshot.active, snapshot.recent, currentTrials());
      // Reuse the recorded map and frame arrays for a sealed trial. New
      // verification, grades and strategy notes still arrive in liveRow.
      const prior = new Map(entries.map((d) => [d.id, d]));
      entries = list.map((row) => {
        const old = prior.get(trialKey(row));
        if (row.ended && old?.liveRow.ended === row.ended && old.liveRow.tick === row.tick)
          return { ...old, liveRow: row };
        return convert(row);
      });
      if (!entries.length) {
        for (const c of engineCards)
          if (c?.d?.liveRow) {
            c.d = null;
            c.node.remove();
          }
      } else {
        const resize = currentTrials().length !== entries.length;
        const moved = alignCards(engineCards, entries);
        for (const c of currentTrials()) {
          const next = entries[c.i];
          if (next?.id === c.d.id && !c.held) c.d.liveRow = next.liveRow;
        }
        original.sync(entries);
        for (const c of currentTrials())
          if (c.d.liveRow) {
            // Five phases are repainted in trialCaption on each sampled frame.
            if (c.held && c.endBadge) {
              label(c.endBadge, "View paused");
              c.endBadge.dataset.outcome = "review";
            }
          }
        if ((resize || moved || !engineCards[0]?.node?.isConnected) && $("panels")) arrange($("panels"), []);
        drawEngines();
      }
      summary();
    };
    function offline() {
      stale = true;
      if (!snapshot) {
        label($("sync"), "Reconnecting");
        document.body.classList.add("feedUnavailable");
        document.body.hidden = false;
        return;
      }
      for (const c of currentTrials())
        if (c.endBadge) {
          label(c.endBadge, "Last reading");
          c.endBadge.dataset.outcome = "review";
          if (c.ours) {
            c.lastScoreStatus = null;
            clearScore(c, "Feed paused");
          }
        }
      summary();
    }
    setInterval(() => {
      if (!stale && snapshot && Date.now() / 1000 - snapshot.now > 5) offline();
    }, 1000);
    async function read() {
      try {
        const res = await fetch("/api/live-only", {
          cache: "no-store",
          signal: AbortSignal.timeout(6000),
        });
        if (!res.ok) throw Error("monitor " + res.status);
        const next = await res.json();
        if (!Array.isArray(next.active) || !Array.isArray(next.recent))
          throw Error("incomplete reading");
        if (!Number.isFinite(next.now) || Date.now() / 1000 - next.now > 5)
          throw Error("Old monitor reading");
        next.active = next.active.filter((r) => r.state === "running" && !r.ended);
        next.recent = next.recent.filter((r) => r.state !== "running" && r.ended);
        snapshot = next;
        stale = false;
        sync();
        document.body.classList.remove("feedUnavailable");
        document.body.hidden = false;
        window.dispatchEvent(new CustomEvent("factory-sample", { detail: next }));
      } catch (e) {
        offline();
        console.warn(e.message);
      }
      setTimeout(read, document.hidden ? 3200 : 780);
    }
    read();
  };
  main.onerror = () => {
    document.title = "Factory Watch · reconnecting";
    setTimeout(() => location.reload(), 4000);
  };
  document.head.append(main);
})();
