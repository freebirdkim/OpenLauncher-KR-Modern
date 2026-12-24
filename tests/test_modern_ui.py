"""Checks for the modern edition (no tkinter window needed: palette / profile / toggle / shortcut logic + static
source checks). The real Tk layout was exercised separately against a headless X server; on Windows the widgets
still need a look.

    python -m unittest tests.test_modern_ui -v
"""
import ast
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import config  # noqa: E402
import esys  # noqa: E402
import esys_profiles  # noqa: E402
import shortcuts  # noqa: E402
import ui_language  # noqa: E402
import ui_theme  # noqa: E402
import updater  # noqa: E402

# The Korean edition's translated E-Sys scripts and licence texts must survive the modern edition unchanged.
# (v2.1: cheatsheet.js gained the cheat-key XML copy buttons; its lock is the v2.1 file, checked in test_v21_cheat_storage.
#  v2.1.1: cheatsheet.js also strips the Storage Info tag from the FDL tree function name - hash updated.)
PRESERVED_SHA256 = {
    "esys/tools.js": "8c7bceea04d75df0acd150b179f0fd21811237482292b3214707d9d66a022eca",
    "esys/cheatsheet.js": "adfa4bd0fb3e47380a98dc9783e5491b137c323c144b33d83ddec12dff61f243",
    "esys/fahelper.js": "4bb2bc4b503471cff528863fdb901547b9fdb8ad0aca56a92db8e37b61ff6c2a",
    "esys/dtc.js": "a5d867b7346574f190cf1f8c49835f858b66b0b91612c2bfc44dc449800f6e56",
    "LICENSE": "e06a6dadb9bcd788d24d92f2e65b9a5055f1f54e76162cdd5b3607a4525816d5",
    "names/LICENSE": "03a08915429460f4f4af94ed73849e1adab9ebf94d2d56e7530c9d7ee0a0612d",
}


def _lum(hex_color):
    """Relative luminance (0 dark .. 1 light) of '#rrggbb'."""
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


class ThemePalettes(unittest.TestCase):
    def tearDown(self):
        ui_theme.set_theme(ui_theme.DEFAULT_THEME)

    def test_three_themes_default_navy(self):
        self.assertEqual(ui_theme.DEFAULT_THEME, "navy")
        self.assertEqual(ui_theme.THEME_KEYS, ("navy", "charcoal", "light"))
        self.assertEqual(ui_theme.theme_label("navy"), "Dark Navy")
        self.assertEqual(ui_theme.theme_label("charcoal"), "Dark Charcoal (classic)")
        self.assertEqual(ui_theme.theme_label("light"), "Light")
        self.assertEqual(ui_theme.normalize_theme("nonsense"), "navy")
        self.assertEqual(ui_theme.normalize_theme(""), "navy")
        self.assertEqual(ui_theme.normalize_theme("Light"), "light")

    def test_palettes_share_keys(self):
        keys = set(ui_theme.PALETTES["navy"])
        for name in ui_theme.THEME_KEYS:
            self.assertEqual(set(ui_theme.PALETTES[name]), keys, name)
        for k in ("bg", "side", "card", "card2", "border", "text", "muted", "accent", "accent_hi", "accent_lo",
                  "ok", "warn", "bad", "log", "log_text", "nav_on", "nav_hover", "toggle_off", "toggle_knob",
                  "on_accent"):
            self.assertIn(k, keys)

    def test_navy_is_dark_navy_with_blue_accent(self):
        p = ui_theme.PALETTES["navy"]
        bg = p["bg"]
        r, g, b = int(bg[1:3], 16), int(bg[3:5], 16), int(bg[5:7], 16)
        self.assertGreater(b, r, "navy background must be blue-tinted")
        self.assertLess(_lum(bg), 0.1, "navy background must be dark")
        acc = p["accent"]
        self.assertGreater(int(acc[5:7], 16), int(acc[1:3], 16), "navy accent must be blue")
        self.assertLess(_lum(p["text"]), 1.0)
        self.assertGreater(_lum(p["text"]), _lum(bg))

    def test_charcoal_is_the_classic_dark_palette(self):
        p = ui_theme.PALETTES["charcoal"]
        self.assertEqual(p["bg"], "#121214")
        self.assertEqual(p["accent"], "#e1323f")      # the classic red accent stays red

    def test_light_theme_is_light_with_dark_text(self):
        p = ui_theme.PALETTES["light"]
        self.assertGreater(_lum(p["bg"]), 0.8)
        self.assertLess(_lum(p["text"]), 0.2)
        self.assertGreater(_lum(p["text"]), 0)       # still readable

    def test_set_theme_updates_C_in_place(self):
        c_ref = ui_theme.C
        self.assertEqual(ui_theme.set_theme("light"), "light")
        self.assertIs(ui_theme.C, c_ref)
        self.assertEqual(ui_theme.C["bg"], ui_theme.PALETTES["light"]["bg"])
        self.assertEqual(ui_theme.current_theme(), "light")
        ui_theme.set_theme("what")
        self.assertEqual(ui_theme.current_theme(), "navy")
        self.assertEqual(ui_theme.C["accent"], "#3b82f6")     # v2 default point colour: blue #3b82f6
        self.assertEqual(ui_theme.palette("charcoal")["accent"], "#e1323f")

    def test_next_theme_cycles(self):
        self.assertEqual(ui_theme.next_theme("navy"), "charcoal")
        self.assertEqual(ui_theme.next_theme("charcoal"), "light")
        self.assertEqual(ui_theme.next_theme("light"), "navy")
        self.assertEqual(ui_theme.next_theme("bogus"), "charcoal")

    def test_toggle_colours_follow_theme_and_state(self):
        ui_theme.set_theme("navy")
        on, knob = ui_theme.toggle_colors(True)
        self.assertEqual(on, ui_theme.C["accent"])
        self.assertEqual(knob, "#ffffff")
        off, _ = ui_theme.toggle_colors(False)
        self.assertEqual(off, ui_theme.C["toggle_off"])
        dis_on, dis_knob = ui_theme.toggle_colors(True, enabled=False)
        self.assertNotEqual(dis_on, on)
        self.assertNotEqual(dis_knob, knob)

    def test_toggle_knob_positions(self):
        x0_off = ui_theme.toggle_knob_box(False)
        x0_on = ui_theme.toggle_knob_box(True)
        self.assertGreater(x0_on[0], x0_off[0])
        self.assertEqual(x0_on[2] - x0_on[0], x0_on[3] - x0_on[1])     # a round knob
        self.assertLessEqual(x0_on[2], ui_theme.TOGGLE_W)
        self.assertGreaterEqual(x0_off[0], 0)
        self.assertIn("ToggleSwitch", dir(ui_theme))

    def test_korean_theme_labels(self):
        ko = ui_language.korean
        self.assertEqual(ko("Dark Navy"), "다크 네이비")
        self.assertEqual(ko("Dark Charcoal (classic)"), "다크 차콜(기존)")
        self.assertEqual(ko("Light"), "라이트")
        self.assertEqual(ko("Theme"), "테마")


class ConfigProfiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_file = config.CONFIG_FILE
        config.CONFIG_FILE = os.path.join(self.tmp.name, "config.json")

    def tearDown(self):
        config.CONFIG_FILE = self.old_file
        self.tmp.cleanup()

    def write_cfg(self, data):
        with open(config.CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def test_defaults_have_modern_fields(self):
        self.assertEqual(config.DEFAULTS["ui_theme"], "navy")
        self.assertEqual(config.DEFAULTS["esys_profiles"], [])
        self.assertEqual(config.DEFAULTS["ui_language"], "ko-KR")
        self.assertTrue(config.KOREAN_EDITION)

    def test_old_config_with_only_esys_dir_is_migrated(self):
        esys_dir = os.path.join(self.tmp.name, "E-Sys")
        os.makedirs(esys_dir, exist_ok=True)
        self.write_cfg({"ui_language": "ko-KR", "esys_dir": esys_dir, "series": "G030"})
        cfg = config.load()
        self.assertEqual(cfg["ui_theme"], "navy")
        self.assertEqual(cfg["esys_dir"], esys_dir)
        self.assertEqual([p["dir"] for p in cfg["esys_profiles"]], [esys_dir])
        self.assertTrue(cfg["esys_profiles"][0]["name"])
        self.assertEqual(esys_profiles.active(cfg)["dir"], esys_dir)

    def test_save_roundtrip_keeps_profiles_and_theme(self):
        esys_dir = os.path.join(self.tmp.name, "E-Sys 26")
        os.makedirs(esys_dir, exist_ok=True)
        cfg = config.load()                      # no file: defaults
        cfg["esys_profiles"] = [{"name": "E-Sys 26.x", "dir": esys_dir}]
        cfg["esys_dir"] = esys_dir
        cfg["ui_theme"] = "light"
        config.save(cfg)
        with open(config.CONFIG_FILE, encoding="utf-8") as f:
            raw = json.load(f)
        self.assertEqual(raw["ui_theme"], "light")
        self.assertEqual(raw["esys_profiles"], [{"name": "E-Sys 26.x", "dir": esys_dir}])
        cfg2 = config.load()
        self.assertEqual(cfg2["ui_theme"], "light")
        self.assertEqual(cfg2["esys_profiles"], [{"name": "E-Sys 26.x", "dir": esys_dir}])
        self.assertEqual(cfg2["esys_dir"], esys_dir)

    def test_two_profiles_load_without_duplicates(self):
        d1 = os.path.join(self.tmp.name, "E-Sys-26")
        d2 = os.path.join(self.tmp.name, "E-Sys-335")
        os.makedirs(d1, exist_ok=True)
        os.makedirs(d2, exist_ok=True)
        self.write_cfg({"esys_dir": d2, "esys_profiles": [
            {"name": "E-Sys 26.x", "dir": d1}, {"name": "E-Sys 3.35.3", "dir": d2}]})
        cfg = config.load()
        self.assertEqual(len(cfg["esys_profiles"]), 2)
        self.assertEqual(cfg["esys_dir"], d2)
        act = esys_profiles.active(cfg)
        self.assertEqual((act["name"], act["dir"]), ("E-Sys 3.35.3", d2))


class Profiles(unittest.TestCase):
    def test_version_names(self):
        self.assertEqual(esys_profiles.version_name("26.04.02"), "E-Sys 26.x")
        self.assertEqual(esys_profiles.version_name("25.10.03"), "E-Sys 25.x")
        self.assertEqual(esys_profiles.version_name("3.35.3"), "E-Sys 3.35.3")
        self.assertEqual(esys_profiles.version_name("", r"C:\EC-Apps\ESG\E-Sys"), "E-Sys (E-Sys)")
        self.assertEqual(esys_profiles.version_name("", "C:\\Apps\\E-Sys_26"), "E-Sys (E-Sys_26)")

    def test_folder_name_fallback_detection(self):
        self.assertEqual(esys_profiles.detect_version("/x/E-Sys_3.35.3", detect=lambda d: ""), "3.35.3")
        self.assertEqual(esys_profiles.detect_name("/x/E-Sys_3.35.3", detect=lambda d: ""), "E-Sys 3.35.3")
        self.assertEqual(esys_profiles.detect_name("/x/E-Sys", detect=lambda d: ""), "E-Sys (E-Sys)")

    def test_add_select_remove(self):
        cfg = {"esys_dir": "", "esys_profiles": []}
        detect = lambda d: "26.04.02" if "26" in d else "3.35.3"        # noqa: E731
        p, created = esys_profiles.add(cfg, "/apps/E-Sys-26", detect=detect)
        self.assertTrue(created)
        self.assertEqual(p["name"], "E-Sys 26.x")
        p2, created2 = esys_profiles.add(cfg, "/apps/E-Sys-26/", detect=detect)   # same folder again
        self.assertFalse(created2)
        self.assertEqual(p2["dir"], p["dir"])
        self.assertEqual(len(cfg["esys_profiles"]), 1)
        p3, _ = esys_profiles.add(cfg, "/apps/E-Sys-335", detect=detect)
        self.assertEqual(p3["name"], "E-Sys 3.35.3")
        # selecting switches esys_dir
        self.assertEqual(esys_profiles.select(cfg, "E-Sys 3.35.3")["dir"], "/apps/E-Sys-335")
        self.assertEqual(cfg["esys_dir"], "/apps/E-Sys-335")
        self.assertIsNone(esys_profiles.select(cfg, "E-Sys 99"))
        self.assertEqual(cfg["esys_dir"], "/apps/E-Sys-335")
        # another folder with the same version gets a unique name
        p4, _ = esys_profiles.add(cfg, "/other/E-Sys-26b", name=None, detect=lambda d: "26.04.02")
        self.assertEqual(p4["name"], "E-Sys 26.x (2)")
        # removing the active profile falls back to the first one left
        self.assertTrue(esys_profiles.remove(cfg, "E-Sys 3.35.3"))
        self.assertEqual(cfg["esys_dir"], "/apps/E-Sys-26")
        self.assertNotIn("E-Sys 3.35.3", [x["name"] for x in cfg["esys_profiles"]])

    def test_ensure_migrates_and_dedups(self):
        cfg = {"esys_dir": "/apps/E-Sys-26", "esys_profiles": []}
        profs = esys_profiles.ensure(cfg, detect=lambda d: "")
        self.assertEqual(profs, [{"name": "E-Sys (E-Sys-26)", "dir": "/apps/E-Sys-26"}])
        cfg2 = {"esys_dir": "/apps/E-Sys-26", "esys_profiles": [{"dir": "/apps/E-Sys-26"}]}
        profs2 = esys_profiles.ensure(cfg2, detect=lambda d: "")
        self.assertEqual(len(profs2), 1)
        self.assertEqual(profs2[0]["name"], "E-Sys (E-Sys-26)")

    def test_ensure_does_not_mutate_defaults_list(self):
        before = list(config.DEFAULTS["esys_profiles"])
        cfg = config.load() if not os.path.exists(config.CONFIG_FILE) else dict(config.DEFAULTS)
        esys_profiles.ensure(cfg, detect=lambda d: "")
        self.assertEqual(config.DEFAULTS["esys_profiles"], before)


class HomeToggles(unittest.TestCase):
    def test_five_toggles_are_the_launch_option_keys(self):
        self.assertEqual(esys.HOME_TOGGLES,
                         ("launch_labels", "launch_on_demand", "launch_tools", "launch_backup", "launch_clean"))
        for k in esys.HOME_TOGGLES:
            self.assertIn(k, esys.OPTION_LABELS)
            self.assertIn(k, config.DEFAULTS)

    def test_korean_toggle_labels_match_the_brief(self):
        ko = ui_language.korean
        self.assertEqual(ko(esys.OPTION_LABELS["launch_labels"]), "이름 표시")
        self.assertEqual(ko(esys.OPTION_LABELS["launch_on_demand"]), "열 때 이름 생성")
        self.assertEqual(ko(esys.OPTION_LABELS["launch_tools"]), "추가 유틸리티")
        self.assertEqual(ko(esys.OPTION_LABELS["launch_backup"]), "FA / SVT 자동 백업")
        self.assertEqual(ko(esys.OPTION_LABELS["launch_clean"]), "클린 부팅")

    def test_toggle_states_mirror_options(self):
        cfg = dict(config.DEFAULTS)
        self.assertEqual(esys.toggle_states(cfg), {k: True for k in esys.HOME_TOGGLES if k != "launch_clean"}
                         | {"launch_clean": False})
        cfg_after_click = dict(cfg, launch_tools=False)
        st = esys.toggle_states(cfg_after_click)
        self.assertFalse(st["launch_tools"])
        self.assertTrue(esys.option(cfg_after_click, "launch_tools") is False)
        self.assertIn("Additional Utilities", esys.options_off(cfg_after_click))
        self.assertIn("추가 유틸리티", [ui_language.korean(x) for x in esys.options_off(cfg_after_click)])

    def test_clean_boot_and_labels_off_grey_the_right_switches(self):
        st = esys.toggle_states(dict(config.DEFAULTS))
        self.assertEqual(esys.toggle_disabled(st), {k: False for k in esys.HOME_TOGGLES})
        clean = dict(st, launch_clean=True)
        dis = esys.toggle_disabled(clean)
        self.assertFalse(dis["launch_clean"])               # clean boot itself stays clickable
        for k in ("launch_labels", "launch_on_demand", "launch_tools", "launch_backup"):
            self.assertTrue(dis[k], k)
        no_labels = dict(st, launch_labels=False)
        dis2 = esys.toggle_disabled(no_labels)
        self.assertTrue(dis2["launch_on_demand"])
        self.assertFalse(dis2["launch_tools"])
        self.assertFalse(dis2["launch_clean"])
        # every off feature is reported in the summary (with its Korean label)
        ko_off = [ui_language.korean(x) for x in esys.options_off(dict(config.DEFAULTS, launch_labels=False))]
        self.assertIn("열 때 이름 생성", ko_off)
        self.assertIn("이름 표시", ko_off)

    def test_openlauncher_wires_toggles_to_the_option_keys(self):
        src = open(os.path.join(ROOT, "openlauncher.py"), encoding="utf-8").read()
        self.assertIn("for i, key in enumerate(esys.HOME_TOGGLES):", src)
        self.assertIn("ui.ToggleSwitch(cell, self.opt_vars[key]", src)
        self.assertIn("self.cfg[key] = bool(self.opt_vars[key].get())", src)
        self.assertIn("esys.option_disabled(state, key)", src)
        self.assertIn('self.opt_vars = {k: tk.BooleanVar(value=esys.option(self.cfg, k)) for k in esys.HOME_TOGGLES}',
                      src)
        self.assertNotIn("opt_menu", src)                   # the old popup menu is gone: the toggles replace it


class Shortcuts(unittest.TestCase):
    def test_ps_script_uses_wscript_shell(self):
        ps = shortcuts.PS_SCRIPT
        self.assertIn("WScript.Shell", ps)
        self.assertIn("CreateShortcut", ps)
        self.assertIn("TargetPath", ps)
        self.assertIn("WorkingDirectory", ps)
        self.assertIn("[Environment]::GetFolderPath('Programs')", ps)   # Start menu > Programs
        self.assertIn("[Environment]::GetFolderPath('Desktop')", ps)
        cmd = shortcuts.command()
        self.assertEqual(cmd[0], "powershell")
        self.assertIn("-NoProfile", cmd)

    def test_env_points_at_openlauncher_bat(self):
        env = shortcuts.bat_env("Desktop", ROOT, icon=os.path.join(ROOT, "assets", "openlauncher.ico"))
        self.assertEqual(env["OCM_FOLDER"], "Desktop")
        self.assertEqual(env["OCM_NAME"], "OpenLauncher.lnk")
        self.assertEqual(os.path.basename(env["OCM_T"]), "OpenLauncher.bat")
        self.assertEqual(os.path.dirname(env["OCM_T"]), ROOT)
        self.assertEqual(env["OCM_W"], ROOT)
        self.assertTrue(env["OCM_I"].endswith("openlauncher.ico"))
        env2 = shortcuts.bat_env("Programs", ROOT)
        self.assertEqual(env2["OCM_FOLDER"], "Programs")
        self.assertEqual(os.path.basename(env2["OCM_T"]), "OpenLauncher.bat")
        with self.assertRaises(ValueError):
            shortcuts.build_env("Elsewhere", "x", ROOT)

    def test_openlauncher_has_both_shortcut_buttons(self):
        src = open(os.path.join(ROOT, "openlauncher.py"), encoding="utf-8").read()
        self.assertIn("def make_desktop_shortcut(self):", src)
        self.assertIn("def make_start_menu_shortcut(self):", src)
        self.assertIn('self._bat_shortcut("Desktop", "Desktop shortcut")', src)
        self.assertIn('self._bat_shortcut("Programs", "Start menu shortcut")', src)
        ko = ui_language.korean
        self.assertEqual(ko("Create desktop shortcut"), "바탕 화면 바로가기 만들기")
        self.assertEqual(ko("Create Start menu shortcut"), "시작 메뉴 바로가기 만들기")


class LauncherBat(unittest.TestCase):
    def test_ascii_and_crlf(self):
        raw = open(os.path.join(ROOT, "OpenLauncher.bat"), "rb").read()
        self.assertTrue(raw.startswith(b"@echo off\r\n"))
        self.assertTrue(all(b < 128 for b in raw), "OpenLauncher.bat must stay pure ASCII")
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"), "every line must end with CRLF")
        self.assertNotIn(b"\r\r", raw)

    def test_skips_windowsapps_store_stub_and_looks_for_real_python(self):
        src = open(os.path.join(ROOT, "OpenLauncher.bat"), encoding="ascii").read()
        self.assertIn("WindowsApps", src)                       # the store stub is filtered out
        self.assertIn("where pyw", src)
        self.assertIn("where py", src)
        self.assertIn(r"%LOCALAPPDATA%\Programs\Python\Python*", src)
        self.assertIn(r"C:\Python*", src)
        self.assertIn('start "" pyw -3 "%SCRIPT%"', src)
        self.assertIn('start "" py -3 "%SCRIPT%"', src)
        # the old unconditional "where pythonw && start pythonw" line (hits the store stub) is gone
        self.assertNotIn('where pythonw >NUL 2>&1 && (start "" pythonw', src)


class ModernSource(unittest.TestCase):
    def test_openlauncher_has_modern_pieces(self):
        src = open(os.path.join(ROOT, "openlauncher.py"), encoding="utf-8").read()
        for needle in ("import esys_profiles", "import shortcuts", "ui.ToggleSwitch",
                       "esys_profiles.ensure(", "esys_profiles.select(", "esys_profiles.add(",
                       "self.switch_profile(", "self.add_esys_profile", "self.cycle_theme",
                       "self.make_desktop_shortcut", "self.make_start_menu_shortcut",
                       "self.refresh_clicked", "self.open_usage", '"Banner.TLabel"', '"Run.TButton"',
                       '"SlimNav.TButton"', "self.profile_box", "self.defs_ver", "self.launcher_ver"):
            self.assertIn(needle, src, needle)

    def test_home_has_six_status_cards(self):
        src = open(os.path.join(ROOT, "openlauncher.py"), encoding="utf-8").read()
        tree = ast.parse(src)
        home = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_build_home")
        body = ast.get_source_segment(src, home)
        # 3 x 2 grid: row 0 = PSDZDATA / E-Sys names / Backup editor, row 1 = BimmerCode / Definitions / Launcher
        for needle in ('"PSDZDATA"', '"E-Sys names"', '"Backup editor"', '"BimmerCode"',
                       'self.tr("Definitions")', 'self.tr("Launcher update")',
                       "row=1, column=0", "row=1, column=1", "row=1, column=2"):
            self.assertIn(needle, body, needle)
        self.assertIn("Open backup editor", body)

    def test_header_icon_bar_and_theme_setting(self):
        src = open(os.path.join(ROOT, "openlauncher.py"), encoding="utf-8").read()
        for needle in ('("⇩  Check updates", self.update_clicked)', '("↻  Refresh", self.refresh_clicked)',
                       '("▦  Workspace"', '("?  Help", self.open_usage)', "self.theme_var", "ui.THEME_KEYS",
                       'ui.dark_titlebar(self, dark='):
            self.assertIn(needle, src, needle)

    def test_korean_edition_blocks_english_launcher_overwrite(self):
        cfg = config.load()
        why = updater.launcher_blocker(cfg)
        self.assertIsNotNone(why)
        self.assertEqual(ui_language.korean(why),
                         "이 한글판은 런처 자체를 자동 업데이트하지 않습니다. 새 버전이 나오면 새 한글판 패키지를 받아 "
                         "설치하세요")
        ko = ui_language.korean
        self.assertEqual(ko("Launcher updates off"), "런처 업데이트 꺼짐")

    def test_config_example_has_modern_fields(self):
        with open(os.path.join(ROOT, "config.example.json"), encoding="utf-8") as f:
            ex = json.load(f)
        self.assertEqual(ex["ui_language"], "ko-KR")
        self.assertEqual(ex["ui_theme"], "navy")
        self.assertIsInstance(ex["esys_profiles"], list)
        self.assertEqual({p["name"] for p in ex["esys_profiles"]}, {"E-Sys 26.x", "E-Sys 3.35.3"})
        for p in ex["esys_profiles"]:
            self.assertIn("dir", p)

    def test_preserved_files_unchanged(self):
        for rel, want in PRESERVED_SHA256.items():
            got = hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()
            self.assertEqual(got, want, rel)

    def test_modern_korean_strings(self):
        ko = ui_language.korean
        self.assertEqual(ko("▶  Start"), "▶  실행")
        self.assertEqual(ko("▶  Start (clean boot)"), "▶  실행 (클린 부팅)")
        self.assertEqual(ko("+ Add E-Sys"), "+ E-Sys 추가")
        self.assertEqual(ko("E-Sys version"), "E-Sys 버전")
        self.assertEqual(ko("Launch options"), "시작 옵션")
        self.assertEqual(ko("E-Sys folder switched: E-Sys 26.x (C:\\E)"),
                         "E-Sys 폴더 전환: E-Sys 26.x (C:\\E)")
        self.assertEqual(ko("Main series: G030"), "메인 시리즈: G030")
        self.assertEqual(ko("Launcher update"), "런처 업데이트")
        self.assertEqual(ko("E-Sys names"), "E-Sys 이름")
        self.assertEqual(ko("Backup editor"), "백업 편집기")
        self.assertEqual(ko("Open backup editor"), "백업 편집기 열기")
        self.assertEqual(ko("◐\nTheme"), "◐\n테마")
        self.assertEqual(ko("⌂\nHome"), "⌂\n홈")
        self.assertEqual(ko("⚙\nSettings"), "⚙\n설정")
        self.assertEqual(ko("≡\nActivity"), "≡\n활동")
        self.assertIn("모던 에디션", ko("OpenLauncher v3.0.1.2 - Open CAFD Map"))


if __name__ == "__main__":
    unittest.main()
