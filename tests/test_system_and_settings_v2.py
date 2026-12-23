"""Checks for the modern v2 edition (System tab + redesigned Settings tab), without a Tk window:
ENET 169.254.x.x classification, Windows storage / network JSON parsing, E-Sys memory (-Xmx) validation and
its esys.py wiring, close_on_launch / auto_update_defs, the point colour swatch palette and auto-save.

    python -m unittest tests.test_system_and_settings_v2 -v
"""
import ast
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import config  # noqa: E402
import esys  # noqa: E402
import esys_targets  # noqa: E402
import system_info  # noqa: E402
import ui_language  # noqa: E402
import ui_theme  # noqa: E402
import updater  # noqa: E402

GIB = 1024 ** 3
HEX_RE = re.compile(r"^#[0-9a-f]{6}$")


def _src(rel="openlauncher.py"):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def _method_source(name):
    src = _src()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(src, node)
    raise AssertionError(f"method {name} not found")


NETWORK_SAMPLE = [
    {"name": "Ethernet 4", "description": "Realtek USB GbE Family Controller", "mac": "00-11-22-33-44-55",
     "ip": ["169.254.10.20"], "gateway": []},
    {"name": "Wi-Fi", "description": "Intel(R) Wi-Fi 6E AX211 160MHz", "mac": "00:11:22:33:44:66",
     "ip": ["192.168.0.10", "fe80::1"], "gateway": ["192.168.0.1"]},
    {"name": "Loopback", "description": "Loopback Pseudo-Interface 1", "mac": "", "ip": ["127.0.0.1"], "gateway": []},
]

STORAGE_SAMPLE = {
    "disks": [
        {"FriendlyName": "Samsung SSD 990 PRO 1TB", "MediaType": 4, "BusType": 17, "Size": 1000204886016,
         "HealthStatus": 0, "DeviceId": "0"},
        {"FriendlyName": "WDC WD20EZAZ-00GGJB0", "MediaType": 3, "BusType": 11, "Size": 2000398934016,
         "HealthStatus": 0, "DeviceId": "1"},
        {"FriendlyName": "SanDisk Ultra USB", "MediaType": 0, "BusType": 7, "Size": 128_000_000_000,
         "HealthStatus": 0, "DeviceId": "2"},
    ],
    "partitions": [
        {"DiskNumber": 0, "DriveLetter": "C", "Size": 600_000_000_000},
        {"DiskNumber": 0, "DriveLetter": "D", "Size": 400_000_000_000},
        {"DiskNumber": 1, "DriveLetter": "E", "Size": 2_000_000_000_000},
        {"DiskNumber": 2, "DriveLetter": "F", "Size": 128_000_000_000},
    ],
    "volumes": [
        {"DriveLetter": "C", "FileSystemLabel": "", "FileSystem": "NTFS", "Size": 600_000_000_000,
         "SizeRemaining": 288_700_000_000, "DriveType": 3},
        {"DriveLetter": "D", "FileSystemLabel": "Data", "FileSystem": "NTFS", "Size": 400_000_000_000,
         "SizeRemaining": 232_800_000_000, "DriveType": 3},
        {"DriveLetter": "E", "FileSystemLabel": "psdzdata", "FileSystem": "NTFS", "Size": 2_000_000_000_000,
         "SizeRemaining": 763_700_000_000, "DriveType": 3},
        {"DriveLetter": "F", "FileSystemLabel": "BACKUP", "FileSystem": "exFAT", "Size": 128_000_000_000,
         "SizeRemaining": 89_400_000_000, "DriveType": 2},
    ],
}


class EnetClassification(unittest.TestCase):
    def test_link_local_169_254_is_the_vehicle_link(self):
        self.assertTrue(system_info.is_link_local("169.254.10.20"))
        self.assertTrue(system_info.is_link_local("169.254.0.1"))
        self.assertTrue(system_info.is_vehicle_ip("169.254.255.254"))
        self.assertEqual(system_info.classify_ip("169.254.10.20"), "vehicle")
        self.assertFalse(system_info.is_link_local("192.168.0.10"))
        self.assertFalse(system_info.is_link_local("169.253.10.20"))
        self.assertFalse(system_info.is_link_local("10.0.0.1"))
        self.assertEqual(system_info.classify_ip("192.168.0.10"), "internet")
        self.assertEqual(system_info.classify_ip("8.8.8.8"), "internet")
        for bad in ("", "127.0.0.1", "0.0.0.0", "999.1.1.1", "169.254.1", "not-an-ip", None):
            self.assertIsNone(system_info.classify_ip(bad), bad)
            self.assertFalse(system_info.is_link_local(bad), bad)

    def test_vehicle_link_picks_the_169_adapter(self):
        adapters = system_info.parse_network(NETWORK_SAMPLE)
        veh = system_info.vehicle_link(adapters)
        self.assertIsNotNone(veh)
        self.assertEqual(veh["ip"], "169.254.10.20")
        self.assertEqual(veh["kind"], "vehicle")
        self.assertIsNone(system_info.vehicle_link([a for a in adapters if a["kind"] != "vehicle"]))
        self.assertIsNone(system_info.vehicle_link([]))


class NetworkParsing(unittest.TestCase):
    def test_parse_vehicle_and_internet_adapters(self):
        ads = system_info.parse_network(NETWORK_SAMPLE)
        self.assertEqual(len(ads), 2)                               # loopback 127.0.0.1 is hidden
        veh, net = ads
        self.assertEqual(veh["name"], "Ethernet 4")
        self.assertEqual(veh["description"], "Realtek USB GbE Family Controller")
        self.assertEqual(veh["mac"], "00:11:22:33:44:55")          # '-' normalised to ':'
        self.assertEqual(veh["ip"], "169.254.10.20")
        self.assertEqual(veh["gateway"], "-")
        self.assertEqual(veh["kind"], "vehicle")
        self.assertEqual(net["ip"], "192.168.0.10")                # IPv4 preferred over fe80::1
        self.assertEqual(net["gateway"], "192.168.0.1")
        self.assertEqual(net["kind"], "internet")

    def test_single_object_and_json_text_and_ps_shapes(self):
        one = system_info.parse_network(json.dumps(NETWORK_SAMPLE[0]))   # Windows returns one object, not a list
        self.assertEqual(len(one), 1)
        self.assertEqual(one[0]["kind"], "vehicle")
        shaped = system_info.parse_network([{
            "InterfaceAlias": "ENET",
            "InterfaceDescription": "ASIX USB Ethernet",
            "MacAddress": "AA-BB-CC-DD-EE-FF",
            "IPv4Address": [{"IPAddress": "169.254.5.6"}],
            "IPv4DefaultGateway": [],
        }])
        self.assertEqual(shaped[0]["name"], "ENET")
        self.assertEqual(shaped[0]["mac"], "AA:BB:CC:DD:EE:FF")
        self.assertEqual(shaped[0]["ip"], "169.254.5.6")
        self.assertEqual(shaped[0]["kind"], "vehicle")
        self.assertEqual(system_info.parse_network("[]"), [])
        self.assertEqual(system_info.parse_network([]), [])
        v6_only = system_info.parse_network([{"name": "x", "ip": ["fe80::1"], "gateway": []}])
        self.assertEqual(v6_only, [])

    def test_live_network_info_runs_here(self):
        self.assertIsInstance(system_info.network_info(), list)


class StorageParsing(unittest.TestCase):
    def test_kind_mapping(self):
        self.assertEqual(system_info.storage_kind(4, 17, None, ""), "nvme")
        self.assertEqual(system_info.storage_kind(4, 11, None, ""), "ssd")
        self.assertEqual(system_info.storage_kind(3, 11, None, ""), "hdd")
        self.assertEqual(system_info.storage_kind(0, 7, None, ""), "usb")
        self.assertEqual(system_info.storage_kind(0, 0, 2, ""), "usb")
        self.assertEqual(system_info.storage_kind(0, 0, 3, "Samsung"), "disk")
        self.assertEqual(system_info.storage_kind("SSD", "NVMe", None, ""), "nvme")

    def test_parse_disks_volumes_and_health(self):
        st = system_info.parse_storage(STORAGE_SAMPLE)
        self.assertEqual(st["source"], "powershell")
        disks = st["disks"]
        self.assertEqual(len(disks), 3)
        nvme, hdd, usb = disks
        self.assertEqual(nvme["model"], "Samsung SSD 990 PRO 1TB")
        self.assertEqual(nvme["kind"], "nvme")
        self.assertEqual(nvme["healthy"], "healthy")
        self.assertEqual([v["letter"] for v in nvme["volumes"]], ["C:", "D:"])
        c_vol, d_vol = nvme["volumes"]
        self.assertTrue(c_vol["system"])
        self.assertFalse(d_vol["system"])
        self.assertEqual(d_vol["label"], "Data")
        self.assertEqual(c_vol["free"], 288_700_000_000)
        self.assertEqual(c_vol["percent"], 52)                      # (600.0 - 288.7) / 600.0
        self.assertEqual(hdd["kind"], "hdd")
        self.assertEqual([v["letter"] for v in hdd["volumes"]], ["E:"])
        self.assertEqual(hdd["volumes"][0]["label"], "psdzdata")
        self.assertEqual(usb["kind"], "usb")
        self.assertEqual(usb["volumes"][0]["letter"], "F:")
        self.assertTrue(usb["volumes"][0]["removable"])
        self.assertEqual(usb["volumes"][0]["percent"], 30)          # (128.0 - 89.4) / 128.0

    def test_health_and_unlinked_volumes(self):
        self.assertEqual(system_info._health_code(0), "healthy")
        self.assertEqual(system_info._health_code(1), "warning")
        self.assertEqual(system_info._health_code(2), "unhealthy")
        self.assertEqual(system_info._health_code("Healthy"), "healthy")
        self.assertEqual(system_info._health_code("Unhealthy"), "unhealthy")
        self.assertEqual(system_info._health_code(5), "unknown")
        data = {"disks": [], "partitions": [],
                "volumes": [{"DriveLetter": "G", "Size": 1000, "SizeRemaining": 250, "DriveType": 3}]}
        st = system_info.parse_storage(json.dumps(data))
        self.assertEqual(st["disks"][0]["volumes"][0]["letter"], "G:")
        self.assertEqual(st["disks"][0]["volumes"][0]["percent"], 75)

    def test_live_storage_info_runs_here(self):
        st = system_info.storage_info()
        self.assertTrue(st["disks"])
        self.assertTrue(any(d["volumes"] for d in st["disks"]))


class OsCpuMemoryParsing(unittest.TestCase):
    def test_parse_os_cpu_memory(self):
        o = system_info.parse_os({"caption": "Microsoft Windows 11 Pro", "build": "26100",
                                  "hostname": "WS-01", "architecture": "AMD64"})
        self.assertEqual(o["name"], "Windows 11 Pro x64")
        self.assertEqual(o["build"], "26100")
        self.assertEqual(o["host"], "WS-01")
        c = system_info.parse_cpu({"name": "Intel(R) Core(TM) i7-1365U", "cores": 10, "threads": 12,
                                   "board": "B660M"})
        self.assertEqual((c["name"], c["cores"], c["threads"], c["board"]),
                         ("Intel(R) Core(TM) i7-1365U", 10, 12, "B660M"))
        m = system_info.parse_memory({"total": 32 * GIB, "free_kb": 20 * 1024 * 1024})
        self.assertEqual(m["total"], 32 * GIB)
        self.assertEqual(m["available"], 20 * GIB)
        self.assertEqual(m["percent"], 38)                          # 12 / 32 = 37.5 -> 38

    def test_live_snapshot_here(self):
        snap = system_info.snapshot()
        for key in ("os", "cpu", "memory", "storage", "network", "vehicle", "read_at", "total_bytes"):
            self.assertIn(key, snap)
        self.assertTrue(snap["os"]["name"])
        self.assertGreater(snap["cpu"]["threads"], 0)
        self.assertGreater(snap["memory"]["total"], 0)


class MemoryHelpers(unittest.TestCase):
    def test_recommended_and_max_follow_the_pc_ram(self):
        self.assertEqual(system_info.recommend_memory_mb(32 * GIB), 4096)
        self.assertEqual(system_info.max_memory_mb(32 * GIB), 16384)        # half of 32 GB
        self.assertEqual(system_info.recommend_memory_mb(16 * GIB), 2048)
        self.assertEqual(system_info.max_memory_mb(16 * GIB), 8192)
        self.assertEqual(system_info.recommend_memory_mb(8 * GIB), 1024)
        self.assertEqual(system_info.recommend_memory_mb(64 * GIB), 8192)
        self.assertEqual(system_info.max_memory_mb(0), 0)
        self.assertEqual(system_info.recommend_memory_mb(0), 0)

    def test_validation_bounds(self):
        self.assertEqual(system_info.validate_memory_mb(0, 32 * GIB), (True, ""))
        self.assertEqual(system_info.validate_memory_mb(256, 32 * GIB), (True, ""))
        self.assertEqual(system_info.validate_memory_mb(16384, 32 * GIB), (True, ""))
        ok, why = system_info.validate_memory_mb(255, 32 * GIB)
        self.assertFalse(ok)
        self.assertIn("256 MB", why)
        ok, why = system_info.validate_memory_mb(16385, 32 * GIB)
        self.assertFalse(ok)
        self.assertIn("{gb}", why)
        self.assertFalse(system_info.validate_memory_mb(-1, 32 * GIB)[0])
        self.assertFalse(system_info.validate_memory_mb(None, 32 * GIB)[0])
        self.assertTrue(system_info.validate_memory_mb(8192, 0)[0])       # RAM unknown: no cap

    def test_parse_and_label(self):
        self.assertEqual(system_info.parse_memory_value("4", "GB"), 4096)
        self.assertEqual(system_info.parse_memory_value("1.5", "GB"), 1536)
        self.assertEqual(system_info.parse_memory_value("1536", "MB"), 1536)
        self.assertEqual(system_info.parse_memory_value("1,536", "MB"), 1536)
        self.assertIsNone(system_info.parse_memory_value("abc", "MB"))
        self.assertIsNone(system_info.parse_memory_value("", "MB"))
        self.assertEqual(system_info.memory_label(0), "E-Sys default")
        self.assertEqual(system_info.memory_label(4096), "4 GB")
        self.assertEqual(system_info.memory_label(2048), "2 GB")
        self.assertEqual(system_info.memory_label(1536), "1.5 GB")      # 1536 MB shown in GB when >= 1024
        self.assertEqual(system_info.gb_text(32 * GIB, 2), "32.00 GB")


class EsysMemory(unittest.TestCase):
    SPEC = {"vm_options": ["-Xmx1024m", "-XX:+UseG1GC", "-Dsun.java2d.uiScale=auto", "-Dfoo=bar"]}

    def test_xmx_option_is_replaced_not_duplicated(self):
        cfg = dict(config.DEFAULTS, esys_memory_mb=4096)
        opts = esys.vm_options(cfg, self.SPEC)
        xmx = [o for o in opts if o.lower().startswith("-xmx")]
        self.assertEqual(xmx, ["-Xmx4096m"])
        self.assertIn("-XX:+UseG1GC", opts)
        self.assertIn("-Dfoo=bar", opts)

    def test_zero_or_invalid_keeps_e_sys_own_xmx(self):
        for value in (0, None, "", -5, "junk"):
            cfg = dict(config.DEFAULTS, esys_memory_mb=value)
            opts = esys.vm_options(cfg, self.SPEC)
            self.assertEqual([o for o in opts if o.lower().startswith("-xmx")], ["-Xmx1024m"], value)
            self.assertEqual(config.esys_memory_mb(cfg), 0, value)

    def test_builtin_spec_and_launch_command_wiring(self):
        cfg = dict(config.DEFAULTS, esys_memory_mb=3072)
        spec = esys.builtin_spec("")
        self.assertIn("-Xmx1024m", spec["vm_options"])
        opts = esys.vm_options(cfg, spec)
        self.assertIn("-Xmx3072m", opts)
        self.assertNotIn("-Xmx1024m", opts)
        self.assertEqual(esys.default_xmx_mb(""), 1024)
        src = _src("ocm/esys.py")
        self.assertIn("mb = config.esys_memory_mb(cfg)", src)
        self.assertIn('f"-Xmx{mb}m"', src)
        self.assertIn("vm_options(cfg, spec)", src)
        self.assertIn("config.esys_memory_mb(cfg) > 0", src)
        self.assertEqual(config.esys_memory_mb({"esys_memory_mb": "2048"}), 2048)


class CloseOnLaunchAndAutoUpdate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_file = config.CONFIG_FILE
        config.CONFIG_FILE = os.path.join(self.tmp.name, "config.json")

    def tearDown(self):
        config.CONFIG_FILE = self.old_file
        self.tmp.cleanup()

    def test_defaults_off(self):
        self.assertIs(config.DEFAULTS["close_on_launch"], False)
        self.assertIs(config.DEFAULTS["auto_update_defs"], False)
        self.assertIs(config.DEFAULTS["esys_memory_mb"], 0)
        self.assertEqual(config.DEFAULTS["ui_accent"], "blue")
        self.assertFalse(config.close_on_launch({}))
        self.assertTrue(config.close_on_launch({"close_on_launch": True}))
        self.assertFalse(config.auto_update_defs({}))
        self.assertTrue(config.auto_update_defs({"auto_update_defs": True}))

    def test_old_config_loads_and_new_fields_roundtrip(self):
        old = {"ui_language": "ko-KR", "ui_theme": "navy", "esys_dir": "/apps/E-Sys", "series": "G030"}
        with open(config.CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(old, f)
        cfg = config.load()
        self.assertEqual(cfg["esys_memory_mb"], 0)
        self.assertIs(cfg["close_on_launch"], False)
        self.assertIs(cfg["auto_update_defs"], False)
        self.assertEqual(cfg["ui_accent"], "blue")
        cfg.update(esys_memory_mb=4096, close_on_launch=True, auto_update_defs=True, ui_accent="orange")
        config.save(cfg)
        raw = json.load(open(config.CONFIG_FILE, encoding="utf-8"))
        self.assertEqual(raw["esys_memory_mb"], 4096)
        self.assertIs(raw["close_on_launch"], True)
        self.assertIs(raw["auto_update_defs"], True)
        self.assertEqual(raw["ui_accent"], "orange")
        again = config.load()
        self.assertEqual(again["esys_memory_mb"], 4096)
        self.assertTrue(again["close_on_launch"])
        self.assertTrue(again["auto_update_defs"])
        self.assertEqual(again["ui_accent"], "orange")

    def test_close_on_launch_runs_only_after_a_successful_launch(self):
        close_src = _method_source("_close_after_launch")
        self.assertIn("if not config.close_on_launch(self.cfg):", close_src)
        self.assertIn("self.after(400, self.destroy)", close_src)
        start_src = _method_source("start_esys")
        # normal launch: queued right after esys.launch(cfg) succeeded, before the startup watch loop
        self.assertIn("self.q.put(lambda: self._close_after_launch())", start_src)
        self.assertLess(start_src.index("pr = esys.launch(cfg)"),
                        start_src.index("self.q.put(lambda: self._close_after_launch())"))
        # clean boot: also closes after launch_clean returned a process
        self.assertIn("self._close_after_launch()\n            return", start_src)
        self.assertLess(start_src.index("pr = esys.launch_clean(cfg)"),
                        start_src.index("self._close_after_launch()\n            return"))
        # the failure branches (SystemExit / FAILED) never reach _close_after_launch
        self.assertNotIn("_close_after_launch", start_src.split("except SystemExit as e:")[1].split("return")[0])

    def test_auto_update_is_definitions_only_and_launcher_stays_blocked(self):
        auto_src = _method_source("_auto_update_defs")
        self.assertIn("self.do_update()", auto_src)
        self.assertNotIn("launcher_update", auto_src)
        self.assertNotIn("do_launcher_update", auto_src)
        self.assertIn("config.auto_update_defs(self.cfg)", _method_source("check_updates"))
        # the Korean edition still refuses to overwrite itself with an English launcher
        cfg = dict(config.DEFAULTS, auto_update_defs=True)
        self.assertIsNotNone(updater.launcher_blocker(cfg))

    def test_settings_auto_save_source(self):
        src = _src()
        for needle in ("def _auto_save", "def _mark_autosave", 'self.tr("Saved automatically to config.json")',
                       "self.autosave_var", "self.autosave_time", "def _advanced_toggled",
                       "self.cfg[\"auto_update_defs\"] = self.auto_update_var.get()",
                       "self.cfg[\"close_on_launch\"] = self.close_on_launch_var.get()",
                       "def _field_commit", "def browse", "self._field_commit(key)"):
            self.assertIn(needle, src, needle)
        # bindings that trigger the auto-save
        self.assertIn('w.bind("<<ComboboxSelected>>", lambda _e: self._auto_save())', src)
        self.assertIn('entry.bind("<FocusOut>", lambda _e, k=key: self._field_commit(k), add="+")', src)


class AccentPalette(unittest.TestCase):
    def tearDown(self):
        ui_theme.set_theme(ui_theme.DEFAULT_THEME, ui_theme.DEFAULT_ACCENT)

    def test_twelve_swatches_with_blue_default(self):
        self.assertGreaterEqual(len(ui_theme.ACCENTS), 8)
        self.assertEqual(len(ui_theme.ACCENTS), 12)
        keys = [k for k, _, _ in ui_theme.ACCENTS]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(ui_theme.DEFAULT_ACCENT, "blue")
        self.assertEqual(ui_theme.ACCENT_KEYS[0], "blue")
        self.assertEqual(ui_theme.ACCENT_KEYS, tuple(keys))
        for key, label, hexv in ui_theme.ACCENTS:
            self.assertTrue(HEX_RE.match(hexv), hexv)
            self.assertTrue(label)
            self.assertIn(key, ui_theme.ACCENT_KEYS)
        expected = {"blue": "#3b82f6", "orange": "#f97316", "red": "#ef4444", "gold": "#f59e0b",
                    "cyan": "#06b6d4", "emerald": "#10b981", "purple": "#8b5cf6", "pink": "#ec4899",
                    "charcoal": "#64748b", "lightblue": "#60a5fa", "lightgreen": "#4ade80", "teal": "#14b8a6"}
        self.assertEqual({k: h for k, _, h in ui_theme.ACCENTS}, expected)

    def test_normalize_and_colors(self):
        self.assertEqual(ui_theme.normalize_accent("orange"), "orange")
        self.assertEqual(ui_theme.normalize_accent("Orange"), "orange")
        self.assertEqual(ui_theme.normalize_accent("#f97316"), "orange")
        self.assertEqual(ui_theme.normalize_accent("nonsense"), "blue")
        self.assertEqual(ui_theme.normalize_accent(""), "blue")
        self.assertEqual(ui_theme.accent_hex("blue"), "#3b82f6")
        self.assertEqual(ui_theme.accent_label("orange"), "Orange")
        base, hi, lo, on = ui_theme.accent_colors("#3b82f6")
        self.assertEqual(base, "#3b82f6")
        self.assertNotEqual(hi, base)
        self.assertNotEqual(lo, base)
        self.assertEqual(on, "#ffffff")
        # light colours get dark text on top of the accent
        self.assertEqual(ui_theme.accent_colors("#f59e0b")[3], "#0a1322")
        self.assertEqual(ui_theme.accent_colors("#4ade80")[3], "#0a1322")
        for _key, _label, hexv in ui_theme.ACCENTS:
            for value in ui_theme.accent_colors(hexv):
                self.assertTrue(HEX_RE.match(value), value)

    def test_set_theme_applies_the_accent(self):
        self.assertEqual(ui_theme.set_theme("navy", "orange"), "navy")
        self.assertEqual(ui_theme.current_accent(), "orange")
        self.assertEqual(ui_theme.C["accent"], "#f97316")
        self.assertEqual(ui_theme.C["accent"], ui_theme.accent_hex("orange"))
        ui_theme.set_theme("light", "purple")
        self.assertEqual(ui_theme.current_theme(), "light")
        self.assertEqual(ui_theme.C["accent"], "#8b5cf6")
        self.assertEqual(ui_theme.current_accent(), "purple")
        ui_theme.set_theme("navy", "blue")
        self.assertEqual(ui_theme.C["accent"], "#3b82f6")

    def test_korean_accent_labels(self):
        ko = ui_language.korean
        self.assertEqual(ko("Blue"), "블루")
        self.assertEqual(ko("Orange"), "오렌지")
        self.assertEqual(ko("Light Blue"), "라이트 블루")
        self.assertEqual(ko("Light Green"), "라이트 그린")


class SettingsAndSystemLayout(unittest.TestCase):
    def test_pages_include_system_with_monitor_icon(self):
        tree = ast.parse(_src())
        pages = None
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PAGES" for t in node.targets):
                pages = ast.literal_eval(node.value)
        self.assertIsNotNone(pages)
        self.assertEqual(list(pages), ["home", "settings", "system", "activity"])
        self.assertIn("🖥", pages["system"][0])
        self.assertEqual(pages["system"][1:], ("System", "This PC and E-Sys memory"))
        self.assertEqual(pages["settings"][2], "Paths and options")

    def test_all_v1_path_fields_are_still_reachable(self):
        tree = ast.parse(_src())
        fields = None
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FIELDS" for t in node.targets):
                fields = ast.literal_eval(node.value)
        self.assertIsNotNone(fields)
        keys = {row[0] for row in fields}
        for key in ("ui_language", "esys_dir", "psdzdata_dir", "series", "context", "esys_ui_scale",
                    "esys_language", "workspace", "bimmercode_backups_dir", "cheat_sheets_dir", "ista_db"):
            self.assertIn(key, keys)
        src = _src()
        for needle in ('self._path_box(cell, "esys_dir", "dir")',
                       'self._path_box(cell, "psdzdata_dir", "dir")',
                       'self.vars["series"]', 'self.vars["context"]', 'self.vars["esys_ui_scale"]',
                       'self.vars["esys_language"]', 'self.vars["ui_language"]',
                       '"E-Sys folder"', '"psdzdata folder"', '"Main series"', '"Reference vehicle"',
                       '"Window scale"', '"E-Sys language"', '"UI language"'):
            self.assertIn(needle, src, needle)

    def test_settings_sections_and_folder_cards(self):
        body = _method_source("_build_settings")
        for needle in ("E-SYS", "E-Sys language", "Window scale", "folder_cards", "workspace",
                       "bimmercode_backups_dir", "cheat_sheets_dir", "ista_db", "ui.Swatch", "ui.ACCENTS",
                       "APPEARANCE", "CHASSIS LOOKUP", "chassis_var", "chassis_target_var", "chassis_series_var",
                       "ADVANCED", "adv_vars", "auto_update_defs", "close_on_launch", "SHORTCUTS",
                       "Create desktop shortcut", "Create Start menu shortcut"):
            self.assertIn(needle, body, needle)
        refresh = _method_source("_refresh_folder_cards")
        self.assertIn('self.tr("Change")', refresh)
        self.assertIn('self.tr("Choose")', refresh)
        self.assertIn('"Not set"', _src())
        self.assertIn('"Not set: the shipped option titles are used"', _src())

    def test_chassis_lookup_matches_the_brief_example(self):
        self.assertEqual(esys_targets.CHASSIS_TARGET.get("G30"), "S15A")
        self.assertEqual(esys_targets.CHASSIS_SERIES.get("G30"), "G030")
        self.assertIsNone(esys_targets.CHASSIS_TARGET.get("NOPE"))
        src = _method_source("_chassis_lookup")
        self.assertIn("CHASSIS_TARGET.get(ch", src)
        self.assertIn("CHASSIS_SERIES.get(ch", src)

    def test_system_tab_reads_in_a_background_thread(self):
        body = _method_source("_build_system")
        for needle in ("WINDOWS", "sys_os_name", "sys_read_note", "Refresh", "sys_cards", "Memory",
                       "Vehicle link (ENET)", "sys_mem_bar", "STORAGE", "storage_list", "NETWORK",
                       "network_table", "E-SYS MEMORY", "mem_chips", "MEMORY_CHIPS", "mem_bar",
                       "apply_memory_setting"):
            self.assertIn(needle, body, needle)
        refresh = _method_source("refresh_system_info")
        self.assertIn("system_info.snapshot()", refresh)
        self.assertIn("threading.Thread(target=work, daemon=True).start()", refresh)
        self.assertIn("self.q.put(lambda: self._apply_system_snapshot(snap))", refresh)
        fill = _method_source("_fill_storage")
        self.assertIn("ui.GaugeBar(", fill)
        self.assertIn("{pct}%", _src())

    def test_memory_apply_saves_esys_memory_mb(self):
        body = _method_source("apply_memory_setting")
        self.assertIn('self.cfg["esys_memory_mb"] = mb', body)
        self.assertIn("config.save(self.cfg)", body)
        self.assertIn("system_info.validate_memory_mb(mb, total)", body)
        self.assertIn("system_info.parse_memory_value(self.mem_entry_var.get(), self.mem_unit_var.get())", body)
        self.assertIn("self._refresh_memory_labels()", body)
        labels = _method_source("_refresh_memory_labels")
        self.assertIn("system_info.recommend_memory_mb(total)", labels)
        self.assertIn("system_info.max_memory_mb(total)", labels)
        self.assertIn("config.esys_memory_mb(self.cfg)", labels)

    def test_new_korean_strings(self):
        ko = ui_language.korean
        self.assertEqual(ko("Saved automatically to config.json"), "config.json에 자동 저장됨")
        self.assertEqual(ko("Close when E-Sys starts"), "E-Sys 실행 시 런처 자동 닫기")
        self.assertEqual(ko("Update automatically (definitions · names data only)"), "자동 업데이트 (정의·이름 데이터만)")
        self.assertEqual(ko("Export every CAFD version"), "모든 CAFD 버전 내보내기")
        self.assertEqual(ko("Try anyway (untested E-Sys)"), "그대로 시도 (미검증 E-Sys)")
        self.assertEqual(ko("System"), "시스템")
        self.assertEqual(ko("🖥\nSystem"), "🖥\n시스템")
        self.assertEqual(ko("This PC and E-Sys memory"), "이 PC와 E-Sys 메모리")
        self.assertEqual(ko("Paths and options"), "경로와 옵션")
        self.assertEqual(ko("Appearance"), "외관")
        self.assertEqual(ko("Chassis lookup"), "차대 조회")
        self.assertEqual(ko("Advanced"), "고급")
        self.assertEqual(ko("Storage"), "저장 장치")
        self.assertEqual(ko("Network"), "네트워크")
        self.assertEqual(ko("E-Sys memory"), "E-Sys 메모리")
        self.assertEqual(ko("Change"), "변경")
        self.assertEqual(ko("Choose"), "선택")
        self.assertEqual(ko("Vehicle link"), "차량 연결")
        self.assertEqual(ko("Internet"), "인터넷")
        self.assertEqual(ko("Not connected"), "연결 안 됨")
        self.assertEqual(ko("Cable connected"), "케이블 연결됨")
        self.assertEqual(ko("Vehicle link (ENET)"), "차량 연결 (ENET)")
        self.assertEqual(ko("Recommended for this PC: 4 GB"), "이 PC 권장: 4 GB")
        self.assertEqual(ko("At most 16 GB (half of this PC's memory)"), "최대 16 GB (이 PC 메모리의 절반)")
        self.assertEqual(ko("Now: E-Sys default (1 GB)"), "지금: E-Sys 기본값 (1 GB)")
        self.assertEqual(ko("Now: 4 GB (-Xmx4096m)"), "지금: 4 GB (-Xmx4096m)")
        self.assertEqual(ko("E-Sys memory set to 4 GB (-Xmx4096m) — applies from the next E-Sys start"),
                         "E-Sys 메모리를 4 GB로 설정했습니다 (-Xmx4096m) — 다음 E-Sys 시작부터 적용")
        self.assertEqual(ko("free 288.7 GB of 558.8 GB · 48%"), "여유 288.7 GB / 558.8 GB · 48%")
        self.assertEqual(ko("Found automatically · 3"), "자동 감지 · 3")
        self.assertEqual(ko("Build 26100"), "빌드 26100")
        self.assertEqual(ko("Read at 09:24"), "확인 시각 09:24")
        self.assertEqual(ko("Cores: 10 · Threads: 12"), "코어 10개 · 스레드 12개")
        self.assertEqual(ko("38% in use"), "38% 사용 중")
        self.assertEqual(ko("↻ Refresh"), "↻ 새로고침")
        self.assertEqual(ko("E-Sys started: closing OpenLauncher"), "E-Sys를 시작했습니다: OpenLauncher를 닫습니다")
        self.assertEqual(ko("Auto-update: definitions and names data"), "자동 업데이트: 정의·이름 데이터")
        self.assertEqual(ko("Point color: Orange"), "포인트 컬러: 오렌지")


if __name__ == "__main__":
    unittest.main()
