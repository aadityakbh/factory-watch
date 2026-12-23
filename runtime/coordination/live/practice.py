"""Configure the isolated practice workspace before requesting any game seats."""

import sys


def connect(sprint, root):
    if not __debug__:
        raise ValueError("Keep controller assertions enabled")
    sys.path.insert(0, str(sprint.resolve()))
    # Bind the read-only controller template paths before redirecting output.
    import resume_blue  # noqa: F401
    import save_probe
    import supply_run
    import team_frontier

    if (
        not (root / "supply_clock.lua").is_file()
        or not (root / "baseline.zip").is_file()
    ):
        raise ValueError("Expected a prepared practice workspace")
    supply_run.HERE = save_probe.HERE = root
    team_frontier.POOL = root / "shared-search"
    return supply_run
