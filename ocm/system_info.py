"""This PC's hardware, the E-Sys ENET link and the E-Sys memory (-Xmx) helpers for the System page.

Windows reads its own data with built-in PowerShell / CIM (no extra program to install):
  - OS / CPU / memory: Get-CimInstance Win32_OperatingSystem, Win32_Processor, Win32_ComputerSystem
  - storage: Get-PhysicalDisk, Get-Partition, Get-Volume (model, NVMe/HDD, Healthy) - falls back to
    shutil.disk_usage per drive letter when the storage cmdlets are missing
  - network: Get-NetIPConfiguration (falls back to Win32_NetworkAdapterConfiguration)
On Linux / macOS the same functions read platform, /proc and sysfs, so the System page and its tests work
outside Windows too. Parsing is split from the PowerShell call, so every parser can be unit tested with sample
JSON on any OS.

ENET: an E-Sys ENET cable appears on Windows as an USB Ethernet adapter that has no DHCP server and so gives
itself an APIPA link-local address 169.254.x.x. `classify_ip` / `is_link_local` recognise that as the vehicle
link; any other routable IPv4 address counts as the internet / normal network.
"""
import ctypes
import datetime
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
IS_WINDOWS = os.name == "nt"
MIB = 1024 * 1024
GIB = 1024 * MIB
MIN_MEMORY_MB = 256             # the smallest useful -Xmx (and the left end of the memory scale)
DEFAULT_MEMORY_MB = 0           # 0 = the E-Sys default (whatever E-Sys.bat / E-Sys itself sets)

PS_OS = (
    "$OutputEncoding=[Text.Encoding]::UTF8; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
    "$o = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop; "
    "$a = if ($env:PROCESSOR_ARCHITECTURE) { $env:PROCESSOR_ARCHITECTURE } else { $env:PROCESSOR_ARCHITEW6432 }; "
    "[pscustomobject]@{ caption = $o.Caption; version = $o.Version; build = $o.BuildNumber; "
    "hostname = $env:COMPUTERNAME; architecture = $a } | ConvertTo-Json -Compress"
)

PS_CPU = (
    "$OutputEncoding=[Text.Encoding]::UTF8; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
    "$c = Get-CimInstance Win32_Processor -ErrorAction Stop | Select-Object -First 1; "
    "$b = Get-CimInstance Win32_BaseBoard -ErrorAction SilentlyContinue | Select-Object -First 1; "
    "[pscustomobject]@{ name = $c.Name; cores = $c.NumberOfCores; threads = $c.NumberOfLogicalProcessors; "
    "board = if ($b) { $b.Product } else { '' } } | ConvertTo-Json -Compress"
)

PS_MEMORY = (
    "$OutputEncoding=[Text.Encoding]::UTF8; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
    "$cs = Get-CimInstance Win32_ComputerSystem -ErrorAction Stop; "
    "$o = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop; "
    "[pscustomobject]@{ total = $cs.TotalPhysicalMemory; free_kb = $o.FreePhysicalMemory } | ConvertTo-Json -Compress"
)

PS_STORAGE = (
    "$OutputEncoding=[Text.Encoding]::UTF8; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
    "$out = [ordered]@{ disks = @(); partitions = @(); volumes = @() }; "
    "try { $out.disks = @(Get-PhysicalDisk -ErrorAction Stop | Select-Object FriendlyName, MediaType, BusType, Size, "
    "HealthStatus, DeviceId) } catch {}; "
    "try { $out.partitions = @(Get-Partition -ErrorAction Stop | Where-Object { $_.DriveLetter } | "
    "Select-Object DiskNumber, DriveLetter, Size) } catch {}; "
    "try { $out.volumes = @(Get-Volume -ErrorAction Stop | Where-Object { $_.DriveLetter } | "
    "Select-Object DriveLetter, FileSystemLabel, FileSystem, Size, SizeRemaining, DriveType) } catch {}; "
    "ConvertTo-Json -InputObject $out -Depth 5 -Compress"
)

PS_NETWORK = (
    "$OutputEncoding=[Text.Encoding]::UTF8; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
    "$list = @(); "
    "try { $list = @(Get-NetIPConfiguration -ErrorAction Stop | "
    "Where-Object { $_.NetAdapter.Status -eq 'Up' -and $_.IPv4Address } | ForEach-Object { "
    "[pscustomobject]@{ name = $_.InterfaceAlias; description = $_.InterfaceDescription; "
    "mac = $_.NetAdapter.MacAddress; "
    "ip = @($_.IPv4Address | ForEach-Object { $_.IPAddress }); "
    "gateway = @($_.IPv4DefaultGateway | ForEach-Object { $_.NextHop }) } }) } catch { $list = @() }; "
    "if ($list.Count -eq 0) { "
    "$list = @(Get-CimInstance Win32_NetworkAdapterConfiguration -ErrorAction SilentlyContinue | "
    "Where-Object { $_.IPEnabled -and $_.IPAddress } | ForEach-Object { "
    "[pscustomobject]@{ name = $_.Description; description = $_.Description; mac = $_.MACAddress; "
    "ip = @($_.IPAddress); gateway = @($_.DefaultIPGateway) } }) }; "
    "ConvertTo-Json -InputObject @($list) -Depth 4 -Compress"
)

# ---------------------------------------------------------------- ENET / network addresses
def classify_ip(ip):
    """'vehicle' for an APIPA link-local IPv4 address (169.254.0.0/16, what Windows gives an E-Sys ENET cable),
    'internet' for any other routable IPv4 address, None for loopback / unspecified / not an IPv4 address."""
    s = (ip or "").strip()
    parts = s.split(".")
    if len(parts) != 4:
        return None
    try:
        nums = [int(p, 10) for p in parts]
    except ValueError:
        return None
    if any(n < 0 or n > 255 for n in nums):
        return None
    if nums == [0, 0, 0, 0] or nums[0] == 127:
        return None
    if nums[0] == 169 and nums[1] == 254:
        return "vehicle"
    return "internet"


def is_link_local(ip):
    """True when ip is a 169.254.x.x link-local (APIPA) address - the E-Sys ENET vehicle link."""
    return classify_ip(ip) == "vehicle"


def is_vehicle_ip(ip):
    """Alias of is_link_local(): the E-Sys ENET cable's IP."""
    return is_link_local(ip)


def vehicle_link(adapters=None):
    """The connected adapter with a 169.254.x.x link-local IP (the E-Sys ENET cable), or None."""
    if adapters is None:
        adapters = network_info()
    for a in adapters or []:
        if a.get("kind") == "vehicle":
            return a
    return None


# ---------------------------------------------------------------- small value helpers
def _clean(value):
    if value is None:
        return ""
    return str(value).strip()


def _to_int(value):
    try:
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, (int, float)):
            return int(value)
        m = re.search(r"-?\d+", str(value))
        return int(m.group(0)) if m else 0
    except (TypeError, ValueError):
        return 0


def _as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _as_dict(value):
    """First dict of a JSON value (dict, list of dicts or JSON text); {} when there is none."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    if isinstance(value, list):
        for item in value:
            if isinstance(item, dict):
                return item
        return {}
    return value if isinstance(value, dict) else {}


def _loads(value):
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        return json.loads(text)
    return value


# ---------------------------------------------------------------- PowerShell runner
def _run_ps(script, timeout=25):
    """Run a PowerShell snippet and return its stdout ('' when PowerShell is missing or fails)."""
    if not IS_WINDOWS:
        return ""
    try:
        pr = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                            capture_output=True, text=True, encoding="utf-8", errors="replace",
                            creationflags=NO_WINDOW, stdin=subprocess.DEVNULL, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return ""
    if pr.returncode != 0:
        return ""
    return (pr.stdout or "").strip()


# ---------------------------------------------------------------- OS
def parse_os(data):
    """Windows Win32_OperatingSystem JSON -> {name: 'Windows 11 Pro x64', build: '26100', host, version}."""
    d = _as_dict(data)
    caption = _clean(d.get("caption") or d.get("Caption"))
    name = caption
    if name.lower().startswith("microsoft "):
        name = name[len("microsoft "):]
    arch = _clean(d.get("architecture") or d.get("OSArchitecture")).upper()
    if arch.startswith(("AMD64", "X64", "X86_64", "ARM64")) and "64" not in name.lower():
        name = name + (" ARM64" if arch.startswith("ARM64") else " x64")
    elif not arch and "64" in platform.machine().lower() and "64" not in name.lower():
        name = name + " x64"
    return {
        "name": name or "Windows",
        "build": _clean(d.get("build") or d.get("BuildNumber")),
        "host": _clean(d.get("hostname") or d.get("csname") or d.get("host")),
        "version": _clean(d.get("version") or d.get("Version")),
    }


def os_info():
    """Operating system name, build number, host name and read time ('HH:MM')."""
    now = datetime.datetime.now()
    if IS_WINDOWS:
        out = _run_ps(PS_OS)
        if out:
            try:
                info = parse_os(out)
                if info["name"]:
                    info["read_at"] = now.strftime("%H:%M")
                    return info
            except (ValueError, TypeError):
                pass
        machine = platform.machine().lower()
        arch = " x64" if "64" in machine and "arm" not in machine else (" ARM64" if "arm64" in machine or "aarch64" in machine else "")
        ver = platform.version() or ""
        return {"name": (platform.system() or "Windows") + " " + (platform.release() or "") + arch,
                "build": ver.split(".")[-1] if ver else "", "host": socket.gethostname(), "version": ver,
                "read_at": now.strftime("%H:%M")}
    machine = platform.machine().lower()
    arch = "x64" if machine in ("x86_64", "amd64") else ("ARM64" if machine in ("aarch64", "arm64") else machine)
    return {
        "name": f"{platform.system() or 'PC'} {arch}".strip(),
        "build": platform.release() or "",
        "host": socket.gethostname(),
        "version": platform.version() or "",
        "read_at": now.strftime("%H:%M"),
    }


# ---------------------------------------------------------------- CPU
def parse_cpu(data):
    """Win32_Processor (+ base board) JSON -> {name, cores, threads, board}."""
    d = _as_dict(data)
    return {
        "name": _clean(d.get("name") or d.get("Name")),
        "cores": _to_int(d.get("cores") if d.get("cores") is not None else d.get("NumberOfCores")),
        "threads": _to_int(d.get("threads") if d.get("threads") is not None else d.get("NumberOfLogicalProcessors")),
        "board": _clean(d.get("board") or d.get("Product")),
    }


def _cpu_posix():
    name, cores, threads = "", 0, 0
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        for line in text.splitlines():
            low = line.lower()
            if not name and low.startswith("model name"):
                name = line.split(":", 1)[1].strip()
            elif not cores and low.startswith("cpu cores"):
                cores = _to_int(line.split(":", 1)[1])
            elif not threads and low.startswith("siblings"):
                threads = _to_int(line.split(":", 1)[1])
        count = sum(1 for line in text.splitlines() if line.lower().startswith("processor"))
        threads = threads or count or (os.cpu_count() or 0)
        cores = cores or threads
        if threads:
            cores = min(cores, threads)       # containers can report host cores above the visible threads
    except OSError:
        pass
    if not name:
        name = platform.processor() or platform.machine() or "CPU"
    if not threads:
        threads = os.cpu_count() or 0
    return {"name": name, "cores": cores, "threads": threads, "board": ""}


def cpu_info():
    """Processor name, physical cores and logical threads."""
    if IS_WINDOWS:
        out = _run_ps(PS_CPU)
        if out:
            try:
                info = parse_cpu(out)
                if info["name"]:
                    if not info["threads"]:
                        info["threads"] = os.cpu_count() or 0
                    if not info["cores"]:
                        info["cores"] = info["threads"]
                    return info
            except (ValueError, TypeError):
                pass
        count = os.cpu_count() or 0
        return {"name": platform.processor() or "CPU", "cores": count, "threads": count, "board": ""}
    return _cpu_posix()


# ---------------------------------------------------------------- memory
def memory_from_bytes(total, available):
    """{total, available, used, percent} from byte counts (percent = share of memory in use, rounded)."""
    total = max(0, int(total or 0))
    available = max(0, min(int(available or 0), total))
    used = total - available
    percent = int(round(used * 100.0 / total)) if total else 0
    return {"total": total, "available": available, "used": used, "percent": percent}


def parse_memory(data):
    """Win32_ComputerSystem.TotalPhysicalMemory + Win32_OperatingSystem.FreePhysicalMemory JSON -> memory dict."""
    d = _as_dict(data)
    if d.get("total_kb") is not None:
        total = _to_int(d.get("total_kb")) * 1024
    else:
        total = _to_int(d.get("total") if d.get("total") is not None else d.get("TotalPhysicalMemory"))
    if d.get("free_kb") is not None:
        available = _to_int(d.get("free_kb")) * 1024
    elif d.get("available") is not None:
        available = _to_int(d.get("available"))
    else:
        available = _to_int(d.get("free"))
    return memory_from_bytes(total, available)


def _memory_posix():
    total = available = 0
    mem = {}
    try:
        with open("/proc/meminfo", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                key, _, rest = line.partition(":")
                num = rest.strip().split(" ")[0] if rest.strip() else "0"
                mem[key.strip()] = _to_int(num) * 1024
        total = mem.get("MemTotal", 0)
        available = mem.get("MemAvailable") or (mem.get("MemFree", 0) + mem.get("Buffers", 0) + mem.get("Cached", 0))
    except OSError:
        pass
    return memory_from_bytes(total, available)


def memory_info():
    """Total / available / used memory in bytes and the share in use (%)."""
    if IS_WINDOWS:
        out = _run_ps(PS_MEMORY)
        if out:
            try:
                info = parse_memory(out)
                if info["total"]:
                    return info
            except (ValueError, TypeError):
                pass
        return memory_from_bytes(0, 0)
    return _memory_posix()


# ---------------------------------------------------------------- storage
_MEDIA_SSD, _MEDIA_HDD = 4, 3
_BUS_USB, _BUS_NVME = 7, 17


def _media_code(value):
    if isinstance(value, (int, float)):
        return int(value)
    text = _clean(value).lower()
    if text.isdigit():
        return int(text)
    if "ssd" in text:
        return _MEDIA_SSD
    if "hdd" in text:
        return _MEDIA_HDD
    return 0


def _bus_code(value):
    if isinstance(value, (int, float)):
        return int(value)
    text = _clean(value).lower()
    if text.isdigit():
        return int(text)
    if "nvme" in text:
        return _BUS_NVME
    if "usb" in text:
        return _BUS_USB
    return 0


def _health_code(value):
    if isinstance(value, (int, float)):
        code = int(value)
        return {0: "healthy", 1: "warning", 2: "unhealthy"}.get(code, "unknown")
    text = _clean(value).lower()
    if text.isdigit():
        return {0: "healthy", 1: "warning", 2: "unhealthy"}.get(int(text), "unknown")
    if "healthy" in text and "unhealthy" not in text:
        return "healthy"
    if "unhealthy" in text:
        return "unhealthy"
    if "warning" in text:
        return "warning"
    return "unknown"


def storage_kind(media=None, bus=None, drive_type=None, model=""):
    """Display kind code: 'usb', 'nvme', 'ssd', 'hdd' or 'disk'."""
    if _bus_code(bus) == _BUS_USB or _to_int(drive_type) == 2:
        return "usb"
    if _bus_code(bus) == _BUS_NVME or "nvme" in (model or "").lower():
        return "nvme"
    m = _media_code(media)
    if m == _MEDIA_SSD:
        return "ssd"
    if m == _MEDIA_HDD:
        return "hdd"
    return "disk"


def _norm_letter(value):
    """'c' / 'C' / 'C:' / 'C:\\' -> 'C:'; '' when there is no drive letter."""
    text = _clean(value).rstrip("\\/")
    if not text:
        return ""
    text = text[:-1] if text.endswith(":") else text
    text = text[:1].upper()
    return f"{text}:" if text.isalpha() else ""


def parse_storage(data):
    """PowerShell storage JSON (disks + partitions + volumes) -> {'disks': [...], 'source': 'powershell'}.

    Each disk: {model, kind, size, healthy, index, volumes: [{letter, label, size, free, used, percent, system,
    removable, fs}]}. Disks are linked to their volumes through Get-Partition's DiskNumber (Get-PhysicalDisk's
    DeviceId); volumes that can't be linked still show up under a synthetic disk entry.
    """
    root = _as_dict(data)
    raw_disks = _as_list(root.get("disks"))
    raw_parts = _as_list(root.get("partitions"))
    raw_vols = _as_list(root.get("volumes"))
    system_drive = (os.environ.get("SystemDrive") or "C:").upper()

    volumes = []
    for rv in raw_vols:
        if not isinstance(rv, dict):
            continue
        letter = _norm_letter(rv.get("DriveLetter") if rv.get("DriveLetter") is not None else rv.get("letter"))
        if not letter:
            continue
        size = _to_int(rv.get("Size") if rv.get("Size") is not None else rv.get("size"))
        if size <= 0:
            continue
        free = _to_int(rv.get("SizeRemaining") if rv.get("SizeRemaining") is not None else rv.get("free"))
        free = max(0, min(free, size))
        used = size - free
        volumes.append({
            "letter": letter,
            "label": _clean(rv.get("FileSystemLabel") or rv.get("label")),
            "size": size, "free": free, "used": used,
            "percent": int(round(used * 100.0 / size)),
            "system": letter.upper() == system_drive,
            "removable": _to_int(rv.get("DriveType") if rv.get("DriveType") is not None else rv.get("drive_type")) == 2,
            "fs": _clean(rv.get("FileSystem") or rv.get("fs")),
        })

    letters_by_disk = {}
    for rp in raw_parts:
        if not isinstance(rp, dict):
            continue
        dn = _to_int(rp.get("DiskNumber") if rp.get("DiskNumber") is not None else rp.get("disk"))
        letter = _norm_letter(rp.get("DriveLetter") if rp.get("DriveLetter") is not None else rp.get("letter"))
        if letter:
            letters_by_disk.setdefault(dn, []).append(letter)

    disks, used_letters = [], set()
    for i, rd in enumerate(raw_disks):
        if not isinstance(rd, dict):
            continue
        model = _clean(rd.get("FriendlyName") or rd.get("model") or rd.get("Model"))
        media = rd.get("MediaType") if rd.get("MediaType") is not None else rd.get("media")
        bus = rd.get("BusType") if rd.get("BusType") is not None else rd.get("bus")
        health = rd.get("HealthStatus") if rd.get("HealthStatus") is not None else rd.get("health")
        size = _to_int(rd.get("Size") if rd.get("Size") is not None else rd.get("size"))
        dev = rd.get("DeviceId") if rd.get("DeviceId") is not None else rd.get("index", i)
        dn = _to_int(dev)
        letters = letters_by_disk.get(dn, [])
        vols = [v for v in volumes if v["letter"] in letters and v["letter"] not in used_letters]
        used_letters.update(v["letter"] for v in vols)
        disks.append({
            "model": model or "Disk",
            "kind": storage_kind(media, bus, None, model),
            "size": size or sum(v["size"] for v in vols),
            "healthy": _health_code(health),
            "index": dn,
            "volumes": vols,
        })

    leftover = [v for v in volumes if v["letter"] not in used_letters]
    if leftover:
        if len(disks) == 1 and not disks[0]["volumes"]:
            disks[0]["volumes"] = leftover
            disks[0]["size"] = disks[0]["size"] or sum(v["size"] for v in leftover)
        else:
            for v in leftover:
                kind = "usb" if v["removable"] else "disk"
                disks.append({"model": v["letter"], "kind": kind, "size": v["size"], "healthy": "unknown",
                              "index": len(disks), "volumes": [v]})
    return {"disks": disks, "source": "powershell"}


def _logical_drives_windows():
    """Drive roots present on Windows ('C:\\\\', 'D:\\\\', ...)."""
    try:
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        return [f"{chr(65 + i)}:\\" for i in range(26) if mask & (1 << i)]
    except Exception:  # noqa: BLE001
        return [f"{c}:\\" for c in "CDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.exists(f"{c}:\\")]


def _volume_label_windows(root):
    try:
        buf = ctypes.create_unicode_buffer(261)
        ok = ctypes.windll.kernel32.GetVolumeInformationW(ctypes.c_wchar_p(root), buf, 261, None, None, None, None, 0)
        return buf.value if ok else ""
    except Exception:  # noqa: BLE001
        return ""


def _storage_fallback_windows():
    """shutil.disk_usage per drive letter: model / health unknown but capacity, free space and % always work."""
    disks = []
    for root in _logical_drives_windows():
        try:
            usage = shutil.disk_usage(root)
        except OSError:
            continue
        if not usage.total:
            continue
        letter = root[:2].upper()
        size, free = int(usage.total), int(usage.free)
        used = size - free
        vol = {"letter": letter, "label": _volume_label_windows(root), "size": size, "free": free, "used": used,
               "percent": int(round(used * 100.0 / size)), "system": letter == (os.environ.get("SystemDrive") or "C:").upper(),
               "removable": False, "fs": ""}
        disks.append({"model": f"{letter} drive", "kind": "disk", "size": size, "healthy": "unknown",
                      "index": len(disks), "volumes": [vol]})
    return disks


_POSIX_REAL_FS = ("ext2", "ext3", "ext4", "xfs", "btrfs", "vfat", "exfat", "ntfs", "ntfs3", "fuseblk", "zfs",
                  "f2fs", "jfs", "reiserfs", "overlay", "nfs", "nfs4", "cifs")


def _storage_posix():
    seen, disks = set(), []
    try:
        with open("/proc/mounts", encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []
    for line in lines:
        parts = line.split()
        if len(parts) < 3:
            continue
        dev, mnt, fstype = parts[0], parts[1].replace("\\040", " "), parts[2]
        if fstype not in _POSIX_REAL_FS:
            continue
        if mnt != "/" and mnt.startswith(("/proc", "/sys", "/dev", "/run", "/snap", "/boot/efi")):
            continue
        if dev in seen or mnt in seen:
            continue
        try:
            usage = shutil.disk_usage(mnt)
        except OSError:
            continue
        size, free = int(usage.total), int(usage.free)
        if size <= 0:
            continue
        seen.add(dev)
        seen.add(mnt)
        used = size - free
        vol = {"letter": mnt, "label": os.path.basename(mnt).rstrip("/"), "size": size, "free": free, "used": used,
               "percent": int(round(used * 100.0 / size)), "system": mnt == "/", "removable": False, "fs": fstype}
        kind = "ssd" if fstype in ("ext4", "xfs", "btrfs", "overlay", "zfs") else "disk"
        model = f"{dev} ({fstype})" if not dev.startswith("/") else f"{os.path.basename(dev)} ({fstype})"
        disks.append({"model": model, "kind": kind, "size": size, "healthy": "healthy", "index": len(disks),
                      "volumes": [vol]})
    if not disks:
        try:
            usage = shutil.disk_usage("/")
            size, free = int(usage.total), int(usage.free)
            used = size - free
            vol = {"letter": "/", "label": "", "size": size, "free": free, "used": used,
                   "percent": int(round(used * 100.0 / size)) if size else 0, "system": True, "removable": False,
                   "fs": ""}
            disks.append({"model": f"{platform.system()} {platform.release()}".strip(), "kind": "disk",
                          "size": size, "healthy": "healthy", "index": 0, "volumes": [vol]})
        except OSError:
            pass
    return {"disks": disks, "source": "posix"}


def storage_info():
    """Storage drives and their volumes. Windows: PowerShell storage cmdlets, then shutil.disk_usage fallback."""
    if IS_WINDOWS:
        out = _run_ps(PS_STORAGE)
        if out:
            try:
                info = parse_storage(out)
                if any(d["volumes"] for d in info["disks"]):
                    return info
            except (ValueError, TypeError):
                pass
        return {"disks": _storage_fallback_windows(), "source": "shutil"}
    return _storage_posix()


# ---------------------------------------------------------------- network
def parse_network(data):
    """Windows network adapter JSON (list or single dict, JSON text or decoded) -> connected adapters.

    Each adapter: {name, description, mac, ip, ips, gateway, kind} with kind 'vehicle' (169.254.x.x) or 'internet'.
    Loopback / unspecified / adapters without a usable IPv4 address are dropped (not connected = hidden).
    """
    raw = _as_list(_loads(data))
    out = []
    for a in raw:
        if not isinstance(a, dict):
            continue
        name = _clean(a.get("name") or a.get("InterfaceAlias") or a.get("Description") or a.get("description"))
        desc = _clean(a.get("description") or a.get("InterfaceDescription"))
        mac = _clean(a.get("mac") or a.get("MacAddress") or a.get("MACAddress")).upper().replace("-", ":")
        ips_raw = a.get("ip") if a.get("ip") is not None else (a.get("IPAddress") if a.get("IPAddress") is not None
                                                               else a.get("IPv4Address"))
        ips = []
        for item in _as_list(ips_raw):
            text = _clean(item.get("IPAddress") if isinstance(item, dict) else item)
            if text and re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", text):
                ips.append(text)
        ips = [x for x in ips if x != "0.0.0.0"]
        gw_raw = a.get("gateway") if a.get("gateway") is not None else (
            a.get("DefaultIPGateway") if a.get("DefaultIPGateway") is not None else a.get("IPv4DefaultGateway"))
        gateways = []
        for item in _as_list(gw_raw):
            text = _clean(item.get("NextHop") if isinstance(item, dict) else item)
            if text and re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", text):
                gateways.append(text)
        kind, ip = None, ""
        for cand in ips:
            k = classify_ip(cand)
            if k == "vehicle":
                kind, ip = k, cand
                break
            if k == "internet" and kind is None:
                kind, ip = k, cand
        if not kind:
            continue
        out.append({
            "name": name or desc or mac or "adapter",
            "description": desc,
            "mac": mac or "-",
            "ip": ip,
            "ips": ips,
            "gateway": gateways[0] if gateways else "-",
            "kind": kind,
        })
    return out


def _network_posix():
    """Connected adapters on Linux from /sys/class/net, /proc/net/route and SIOCGIFADDR (no external tools)."""
    import fcntl
    import struct

    gateways = {}
    try:
        with open("/proc/net/route", encoding="utf-8", errors="replace") as fh:
            for line in fh.read().splitlines()[1:]:
                f = line.split()
                if len(f) >= 3 and f[1] == "00000000" and f[2] != "00000000":
                    try:
                        gateways[f[0]] = socket.inet_ntoa(struct.pack("<L", int(f[2], 16)))
                    except (OSError, ValueError, struct.error):
                        pass
    except OSError:
        pass

    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    except OSError:
        pass
    out = []
    base = "/sys/class/net"
    try:
        names = sorted(os.listdir(base))
    except OSError:
        names = []
    for name in names:
        if name == "lo":
            continue
        folder = os.path.join(base, name)
        try:
            state = open(os.path.join(folder, "operstate"), encoding="utf-8").read().strip()
        except OSError:
            state = ""
        if state != "up":
            continue
        try:
            mac = open(os.path.join(folder, "address"), encoding="utf-8").read().strip().upper()
        except OSError:
            mac = ""
        ip = ""
        if sock is not None:
            try:
                ifreq = struct.pack("256s", name[:15].encode("utf-8"))
                res = fcntl.ioctl(sock.fileno(), 0x8915, ifreq)     # SIOCGIFADDR
                ip = socket.inet_ntoa(res[20:24])
            except OSError:
                ip = ""
        kind = classify_ip(ip)
        if not kind:
            continue
        out.append({"name": name, "description": name, "mac": mac or "-", "ip": ip, "ips": [ip],
                    "gateway": gateways.get(name, "-"), "kind": kind})
    if sock is not None:
        sock.close()
    return out


def network_info():
    """Connected network adapters (vehicle link 169.254.x.x first, then the internet ones)."""
    if IS_WINDOWS:
        out = _run_ps(PS_NETWORK)
        if out:
            try:
                return parse_network(out)
            except (ValueError, TypeError):
                return []
        return []
    return _network_posix()


# ---------------------------------------------------------------- one snapshot for the System page
def snapshot():
    """Everything the System page shows, read once. Each part falls back safely on its own."""
    def safe(fn, default):
        try:
            return fn()
        except Exception:  # noqa: BLE001
            return default

    now = datetime.datetime.now()
    os_d = safe(os_info, {"name": platform.system() or "PC", "build": "", "host": socket.gethostname(),
                          "version": "", "read_at": now.strftime("%H:%M")})
    cpu_d = safe(cpu_info, {"name": "", "cores": 0, "threads": 0, "board": ""})
    mem_d = safe(memory_info, memory_from_bytes(0, 0))
    stor_d = safe(storage_info, {"disks": [], "source": ""})
    net_d = safe(network_info, [])
    veh = next((a for a in net_d if a.get("kind") == "vehicle"), None)
    return {"os": os_d, "cpu": cpu_d, "memory": mem_d, "storage": stor_d, "network": net_d,
            "vehicle": veh, "read_at": now.strftime("%H:%M"), "total_bytes": mem_d.get("total") or 0}


# ---------------------------------------------------------------- E-Sys memory (-Xmx) helpers
def max_memory_mb(total_bytes):
    """At most half of this PC's RAM (Windows and the rest of the PC need the other half). 0 if RAM is unknown."""
    if not total_bytes or total_bytes <= 0:
        return 0
    return int(int(total_bytes) // (2 * MIB))


def recommend_memory_mb(total_bytes):
    """Recommended -Xmx for E-Sys: a slice of this PC's RAM (1 GB per 8 GB, between 1 GB and 8 GB), capped at
    half of the RAM. On a 32 GB PC: 4 GB recommended, 16 GB the most."""
    if not total_bytes or total_bytes <= 0:
        return 0
    gb = int(total_bytes) // GIB
    rec = max(1, min(8, gb // 8)) * 1024
    cap = max_memory_mb(total_bytes)
    return min(rec, cap) if cap else rec


def memory_label(mb):
    """'E-Sys default' for 0, '4 GB' for 4096, '1536 MB' for 1536 (translate the default label at the caller)."""
    mb = _to_int(mb)
    if mb <= 0:
        return "E-Sys default"
    if mb % 1024 == 0:
        return f"{mb // 1024} GB"
    if mb >= 1024:
        return f"{mb / 1024:.1f} GB"
    return f"{mb} MB"


def parse_memory_value(text, unit="MB"):
    """Custom memory box: '4' + GB -> 4096, '1536' + MB -> 1536, anything else -> None."""
    t = _clean(text).replace(",", "")
    if not re.fullmatch(r"\d+(\.\d+)?", t):
        return None
    value = float(t)
    mb = int(round(value * 1024)) if _clean(unit).upper() == "GB" else int(round(value))
    return mb if mb > 0 else None


def validate_memory_mb(mb, total_bytes=None):
    """(ok, reason) for a requested -Xmx. mb=0 is E-Sys's own default. Reason is an English message the window
    translates (with .format(gb=...) when it contains {gb})."""
    if mb is None:
        return False, "Enter a number (for example 1536)"
    try:
        mb = int(mb)
    except (TypeError, ValueError):
        return False, "Enter a number (for example 1536)"
    if mb == 0:
        return True, ""
    if mb < MIN_MEMORY_MB:
        return False, "Use at least 256 MB"
    cap = max_memory_mb(total_bytes)
    if cap and mb > cap:
        return False, "At most {gb} (half of this PC's memory)"
    return True, ""


def gb_text(nbytes, digits=1):
    """Bytes -> '32.00 GB' style text."""
    try:
        value = float(nbytes) / GIB
    except (TypeError, ValueError):
        value = 0.0
    return f"{value:.{digits}f} GB"
