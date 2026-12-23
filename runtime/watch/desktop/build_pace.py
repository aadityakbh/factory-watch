"""Build the local Watch assets from readable modules and pinned measurements."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def insert(source, marker, body):
    if source.count(marker) != 1:
        raise ValueError(f"Expected one {marker} in Watch sources")
    return source.replace(marker, body)


def build():
    pace = read("pace.inc.js") + "\n" + read("team-view.inc.js") + "\n" + read("watch-chat.inc.js")
    for name, marker in (
        ("jehor-scale.json", "RECORD_DATA"),
        ("verified-studies.json", "PINNED_CASES"),
    ):
        records = json.loads(read(name))
        pace = insert(
            pace, marker, json.dumps(records, allow_nan=False, separators=(",", ":"))
        )
    script = insert(read("strategy-base.js"), "/* WATCH_PACE */", pace)
    script = insert(script, "/* WATCH_SCORE */", read("pace-score.js"))
    script = insert(script, "/* WATCH_CARD */", read("pace-card.inc.js"))
    styles = read("strategy-base.css") + "\n" + read("pace.css") + "\n" + read("watch-chat.css") + "\n" + read("team-view.css")
    (ROOT / "pace.next.js").write_text(script, encoding="utf-8")
    (ROOT / "pace.next.css").write_text(styles, encoding="utf-8")


if __name__ == "__main__":
    build()
