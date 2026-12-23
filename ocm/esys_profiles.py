"""E-Sys multi-version profiles, saved in config.json's "esys_profiles".

Each profile is {"name": "E-Sys 26.x", "dir": "C:\\EC-Apps\\ESG\\E-Sys"}. The active profile is always the one
config's "esys_dir" points at, so an older config.json that only has "esys_dir" keeps working: ensure() adds
it to the list (and later saves persist it). Nothing here needs tkinter.
"""
import os
import re


def _norm(d):
    return os.path.normcase(os.path.normpath(d)) if d else ""


def _base(directory):
    """Last path component, for Windows and POSIX paths alike (runs in tests on any OS)."""
    d = (directory or "").rstrip("\\/").replace("\\", "/").rstrip("/")
    return d.rsplit("/", 1)[-1] if d else ""


def folder_name(directory):
    """Fallback display name for an E-Sys folder whose version can't be read: 'E-Sys (E-Sys)'."""
    return f"E-Sys ({_base(directory) or directory or ''})"


def version_name(version, directory=""):
    """E-Sys version text -> profile name.

    '26.04.02' -> 'E-Sys 26.x' (BMW's 25.x/26.x line), '3.35.3' -> 'E-Sys 3.35.3'; '' -> 'E-Sys (<folder>)'.
    """
    v = (version or "").strip()
    m = re.match(r"^(\d+)\.", v)
    if m and int(m.group(1)) >= 10:
        return f"E-Sys {m.group(1)}.x"
    if v:
        return f"E-Sys {v}"
    return folder_name(directory)


def _default_detect(directory):
    """E-Sys version of a folder through esys.esys_version (esysGui.jar manifest / RELEASENOTES files)."""
    try:
        import esys as esys_mod
    except Exception:  # noqa: BLE001 - esys is optional for pure profile bookkeeping
        return ""
    try:
        return esys_mod.esys_version(directory) or ""
    except Exception:  # noqa: BLE001
        return ""


def detect_version(directory, detect=None):
    """Version of an E-Sys folder: the jar manifest first, then a version number in the folder name."""
    v = (detect or _default_detect)(directory) or ""
    if not v:
        m = re.search(r"(\d+\.\d+(?:\.\d+)*)", _base(directory))
        v = m.group(1) if m else ""
    return v


def detect_name(directory, detect=None):
    """Profile name for a folder, e.g. 'E-Sys 26.x' / 'E-Sys 3.35.3' / 'E-Sys (E-Sys)'."""
    return version_name(detect_version(directory, detect), directory)


def _clean_list(profiles, detect=None):
    out, seen = [], set()
    for p in profiles or []:
        if isinstance(p, str):
            p = {"dir": p}
        if not isinstance(p, dict):
            continue
        d = (p.get("dir") or "").strip()
        if not d or _norm(d) in seen:
            continue
        seen.add(_norm(d))
        out.append({"name": (p.get("name") or "").strip(), "dir": d})
    return out


def _unique_name(name, taken):
    if name not in taken:
        return name
    n = 2
    while f"{name} ({n})" in taken:
        n += 1
    return f"{name} ({n})"


def ensure(cfg, detect=None):
    """The profile list of cfg, in step with esys_dir (legacy config.json migration).

    - profiles without a name get one from the folder (E-Sys version detection)
    - a non-empty esys_dir that isn't listed yet is appended (old config.json only had esys_dir)
    Mutates cfg["esys_profiles"] and returns the fresh list.
    """
    out = _clean_list(cfg.get("esys_profiles"), detect)
    taken = {p["name"] for p in out if p["name"]}
    for p in out:
        if not p["name"]:
            p["name"] = _unique_name(detect_name(p["dir"], detect), taken)
            taken.add(p["name"])
    esys_dir = (cfg.get("esys_dir") or "").strip()
    if esys_dir and _norm(esys_dir) not in {_norm(p["dir"]) for p in out}:
        name = _unique_name(detect_name(esys_dir, detect), taken)
        out.append({"name": name, "dir": esys_dir})
    cfg["esys_profiles"] = out
    return out


def profiles(cfg, detect=None):
    """The profile list (migrated view of cfg, without mutating it)."""
    tmp = {"esys_profiles": (cfg.get("esys_profiles") or []), "esys_dir": cfg.get("esys_dir") or ""}
    return ensure(tmp, detect)


def active(cfg):
    """The profile esys_dir currently points at, or None."""
    want = _norm(cfg.get("esys_dir") or "")
    for p in profiles(cfg):
        if _norm(p["dir"]) == want:
            return p
    return None


def add(cfg, directory, name=None, detect=None):
    """Add an E-Sys folder as a profile. Returns (profile, created). Doesn't switch esys_dir."""
    d = os.path.normpath((directory or "").strip()) if directory else ""
    if not d:
        raise ValueError("empty E-Sys folder")
    profs = ensure(cfg, detect)
    for p in profs:
        if _norm(p["dir"]) == _norm(d):
            return p, False
    taken = {p["name"] for p in profs}
    label = (name or "").strip() or _unique_name(detect_name(d, detect), taken)
    prof = {"name": label, "dir": d}
    profs.append(prof)
    cfg["esys_profiles"] = profs
    return prof, True


def select(cfg, key):
    """Make the profile named/keyed 'key' (name or folder) the active E-Sys folder. Returns it or None."""
    k = (key or "").strip()
    if not k:
        return None
    for p in ensure(cfg):
        if p["name"] == k or _norm(p["dir"]) == _norm(k):
            cfg["esys_dir"] = p["dir"]
            return p
    return None


def remove(cfg, key):
    """Drop a profile; if it was active, switch esys_dir to the first remaining one (or '')."""
    profs = ensure(cfg)
    k = (key or "").strip()
    hit = next((p for p in profs if p["name"] == k or _norm(p["dir"]) == _norm(k)), None)
    if not hit:
        return False
    profs = [p for p in profs if p is not hit]
    cfg["esys_profiles"] = profs
    if _norm(cfg.get("esys_dir") or "") == _norm(hit["dir"]):
        cfg["esys_dir"] = profs[0]["dir"] if profs else ""
    return True
