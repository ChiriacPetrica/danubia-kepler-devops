"""Is a promotion allowed at this moment? (guide step 4: "a release window between cycles")

Reads kepler_outputs/release_windows.csv. A promotion is allowed only inside a window
whose promotions_allowed is true; never during cutoff -> national delivery.

Run:  python scripts/window.py 2027-04-02T09:00Z     (exit 0 = allowed, 1 = refused)
"""
import sys
from datetime import datetime

from common import rows


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def in_release_window(now_utc: str) -> bool:
    t = datetime.strptime(now_utc, "%Y-%m-%dT%H:%MZ")
    now = t.hour * 60 + t.minute
    return any(
        w["promotions_allowed"] == "true"
        and _minutes(w["release_window_start_utc"]) <= now <= _minutes(w["release_window_end_utc"])
        for w in rows("release_windows")
    )


if __name__ == "__main__":
    ok = in_release_window(sys.argv[1])
    print(f"{sys.argv[1]}: {'inside a release window' if ok else 'outside a release window (refused)'}")
    raise SystemExit(0 if ok else 1)
