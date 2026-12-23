"""A short-lived relay for compatible controlled branches on the same verified save."""

import json
import secrets
import socket
import threading
import time
from pathlib import Path


def atomic(path, value):
    tmp = path.with_suffix(".writing")
    tmp.write_text(json.dumps(value, indent=2) + "\n")
    tmp.replace(path)


def put_once(src, marker, replacement):
    if src.count(marker) != 1:
        raise ValueError(f"Unexpected controller at {marker!r}")
    return src.replace(marker, replacement)


class Follower:
    def __init__(self, coal, finish):
        self.coal = coal
        self.finish = finish
        self.ready = False
        self.accepted = set()
        self.done = set()


class Link:
    def __init__(self, path, source, receiver, plans, first, last):
        self.path = path
        self.source = source
        names = [receiver] if isinstance(receiver, str) else list(receiver)
        if not names or len(set([source, *names])) != 1 + len(names):
            raise ValueError("Expected unique scouts and recipients")
        self.first, self.last = first, last
        self.plans = plans
        self.followers = {}
        a = plans[source]
        for label in names:
            b = plans[label]
            if (
                not (0 < first <= last < len(b) - 1)
                or len(a) != last + 1
                or a != b[: last + 1]
                or any(
                    r["step"] != i or r.get("accepted") is not True
                    for i, r in enumerate(b)
                )
            ):
                raise ValueError("Plans do not have the declared common path")
            # Require the entire immediate fuel distribution to fit in the bag.
            # Any subsequent actions use the ordinary controller, one at a time.
            coal = 0
            for r in b[last + 1 :]:
                if r["action"] != "insert" or r["request"]["item"] != "coal":
                    break
                coal += r["request"]["count"]
            if not coal:
                raise ValueError("Expected an immediate fuel sequence")
            self.followers[label] = Follower(coal, len(b) - 1)
        self.secret = {name: secrets.token_hex(16) for name in (source, *names)}
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.2)
        self.peers = {}
        self.offers = {}
        self.folders = {}
        self.halt = threading.Event()
        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.errors = []
        self.origin = None

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.halt.set()
        self.thread.join(2)
        self.sock.close()

    def install(self, label, folder):
        if label not in self.secret:
            return []
        meta = json.loads((folder / "metadata.json").read_bytes())
        origin = tuple(meta[k] for k in ("checkpoint", "after_tick", "after_step"))
        if not origin[0] or (self.origin and self.origin != origin):
            raise ValueError("Unmatched save")
        self.origin = origin
        mod = folder / "mods/one-engineer_1.0.0"
        control = mod / "control.lua"
        route = json.loads(
            (mod / "route.lua").read_text().split("[=[", 1)[1].rsplit("]=]", 1)[0]
        )
        if route["moves"] != self.plans[label]:
            raise ValueError("Installed catalog differs from validated plan")
        hook = Path(__file__).with_name("exchange.lua").read_text()
        marker = 'local route=require("route")'
        src = put_once(control.read_text(), marker, marker + "\n" + hook)
        src = put_once(src, "local function run()", "local function run()\n  pump()")
        marker = "  helpers.write_file('route.jsonl'"
        src = put_once(src, marker, "  handoff(p,fields)\n" + marker)
        control.write_text(src)
        follower = self.followers.get(label)
        args = dict(
            session=self.secret[label],
            source=label == self.source,
            port=self.sock.getsockname()[1],
            peer=self.source,
            first=self.first,
            last=self.last,
            finish=follower.finish if follower else self.last,
            coal=follower.coal if follower else 0,
        )
        self.folders[label] = folder
        atomic(
            folder / "coordination.json",
            dict(
                source=self.source,
                phase="scouting" if args["source"] else "listening",
                accepted=0,
            ),
        )
        return [
            "--enable-lua-udp",
            "0",
            "--test-arg",
            json.dumps(args, separators=(",", ":")),
        ]

    def grant(self, label, n):
        dest = self.peers.get(label)
        if not dest or n not in self.offers or n in self.followers[label].accepted:
            return
        msg = dict(self.offers[n], phase="grant", session=self.secret[label])
        self.sock.sendto(json.dumps(msg, separators=(",", ":")).encode(), dest)

    def handle(self, m, addr):
        if addr[0] != "127.0.0.1" or not isinstance(m, dict):
            return
        label = next((k for k, v in self.secret.items() if m.get("session") == v), None)
        if label is None or self.peers.setdefault(label, addr) != addr:
            return
        phase, n = m.get("phase"), m.get("step")
        if type(n) is not int or not self.first <= n <= self.last + 1:
            return
        follower = self.followers.get(label)
        if label == self.source:
            if phase != "done" or not self.first <= n <= self.last or n in self.offers:
                return
            if (
                n != self.first + len(self.offers)
                or m.get("action") != self.plans[label][n]["action"]
            ):
                return
            if not isinstance(m.get("before"), str) or type(m.get("tick")) is not int:
                return
            try:
                before = json.loads(m["before"])
            except (ValueError, RecursionError):
                return
            if (
                not isinstance(before, dict)
                or before.get("step") != n - 1
                or before.get("event") != "done"
                or before.get("queue") != 0
                or type(before.get("raw_tick")) is not int
                or before["raw_tick"] >= m["tick"]
            ):
                return
            self.offers[n] = {k: m[k] for k in ("step", "before", "action", "tick")}
            for target in self.followers:
                self.grant(target, n)
        elif phase == "ready":
            for step in sorted(self.offers):
                if step >= n:
                    self.grant(label, step)
            if follower.ready:
                return
            follower.ready = True
        elif (
            phase == "accepted"
            and n in self.offers
            and n == self.first + len(follower.accepted)
        ):
            follower.accepted.add(n)
        elif (
            phase == "executed"
            and n in follower.accepted
            and n == self.first + len(follower.done)
        ):
            follower.done.add(n)
        elif phase == "chained":
            if n != self.last + 1 or len(follower.done) != (self.last - self.first + 1):
                return
        elif phase != "rejected":
            return
        row = {
            k: v
            for k, v in m.items()
            if k in ("step", "phase", "tick", "received", "reason", "action")
        }
        row.update(role=label, at=time.time())
        with (self.path / "exchange.jsonl").open("a") as f:
            print(json.dumps(row), file=f)
        if follower is not None and phase in ("executed", "chained", "rejected"):
            if (n - self.first) % 5 == 0 or phase != "executed":
                atomic(
                    self.folders[label] / "coordination.json",
                    dict(source=self.source, phase=phase, accepted=len(follower.done)),
                )

    def _listen(self):
        while not self.halt.is_set():
            try:
                raw, addr = self.sock.recvfrom(4096)
                try:
                    m = json.loads(raw)
                except (ValueError, RecursionError):
                    continue
                self.handle(m, addr)
            except TimeoutError:
                pass
            except (ValueError, KeyError, TypeError, OSError) as exc:
                if len(self.errors) < 3:
                    self.errors.append(str(exc))
