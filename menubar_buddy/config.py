"""Shared settings for Menubar Buddy, persisted as JSON so the choice survives a
relaunch. The menu writes it; the running app keeps the same dict in memory."""
import os
import json

APP_DIR = os.path.expanduser("~/Library/Application Support/Menubar Buddy")
CFG_PATH = os.path.join(APP_DIR, "settings.json")

# enabled: show/hide. The rest are 0..N multipliers on how often things happen.
CFG_DEFAULTS = {"enabled": True, "fart": 1.0, "trick": 1.0, "vehicle": 1.0, "speed": 1.0}


def load_cfg():
    try:
        with open(CFG_PATH) as fh:
            d = json.load(fh)
        out = dict(CFG_DEFAULTS)
        for k in CFG_DEFAULTS:
            if k in d:
                out[k] = d[k]
        return out
    except Exception:
        return dict(CFG_DEFAULTS)


def save_cfg(cfg):
    os.makedirs(APP_DIR, exist_ok=True)
    tmp = CFG_PATH + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(cfg, fh, indent=2)
    os.replace(tmp, CFG_PATH)            # atomic; no partial-read races
