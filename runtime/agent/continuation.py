"""Continue the same session only on a clean, productive end of a planning turn."""

import json
import re
import subprocess
import sys

NEXT = (
    "Continue the current running practice game on the same clock. Inspect inventory, state and pending jobs, "
    "then resume from your last verified work and keep playing to the first confirmed rocket launch. "
    "Do not restart, repeat an opening, double-submit an action or use any other API. "
    "Return STOP_RUN if you cannot continue safely, or if the engine confirms the win."
)


class Turn:
    def __init__(self, sid=None):
        self.sid = sid
        self.failed = self.done = self.progress = False
        self.last = ""

    def see(self, j):
        kind = j.get("type")
        if kind == "thread.started":
            sid = j.get("thread_id", "")
            if not re.fullmatch("[a-f0-9-]{36}", sid) or self.sid not in (None, sid):
                self.failed = True
            else:
                self.sid = sid
        if kind in ("turn.failed", "error"):
            self.failed = True
        if kind == "turn.completed":
            self.done = True
        if kind == "item.completed":
            item = j.get("item", {})
            if item.get("type") == "agent_message":
                self.last = item.get("text", "")
            if item.get("type") == "command_execution" and item.get("exit_code") == 0:
                self.progress = True

    def more(self):
        stop = r"\b(stop_run|quota|usage limit|operator stop|unauthorized|access denied|launch verified|verified launch|victory confirmed|rocket launched|launch confirmed|won the game)\b"
        return bool(
            self.sid
            and self.last.strip()
            and self.done
            and self.progress
            and not self.failed
            and not re.search(stop, self.last, re.I)
        )


def play(cli, args):
    sid = None
    for n in range(72):
        cmd = args if n == 0 else [*args[:-1], "resume", sid, NEXT]
        turn = Turn(sid)
        with subprocess.Popen(
            [cli, *cmd], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE
        ) as child:
            for line in child.stdout:
                sys.stdout.buffer.write(line)
                sys.stdout.buffer.flush()
                try:
                    turn.see(json.loads(line))
                except ValueError:
                    continue
            code = child.wait()
        if code or not turn.more():
            return code
        sid = turn.sid
        print(
            "Continuing same player after planning turn",
            n + 1,
            file=sys.stderr,
            flush=True,
        )
    return 0
