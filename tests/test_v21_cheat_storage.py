"""Checks for the modern v2.1 edition: cheat-key Storage Info in FDL editor comments (agent.js + Settings toggle)
and the Cheat Sheet XML copy buttons (cheatsheet.js).

    python -m unittest tests.test_v21_cheat_storage -v

The JavaScript logic (Storage Info tag / duplicate guard / XML escape / XML fragment / clipboard copy) is
exercised by tests/v21_js_check.js under Node when a node binary is available.
"""
import ast
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import config  # noqa: E402
import ui_language  # noqa: E402

JS_FILE = os.path.join(HERE, "v21_js_check.js")


def _src(rel="openlauncher.py"):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def _method_source(name):
    src = _src()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(src, node)
    raise AssertionError(f"method {name} not found")


def _find_node():
    """node binary: OCM_NODE, PATH, or the nodejs-bin Python package (user / system site-packages)."""
    cands = [os.environ.get("OCM_NODE"), shutil.which("node"), shutil.which("nodejs")]
    for sp in list(sys.path) + [os.path.join(os.path.expanduser("~"), ".local", "lib")]:
        if not sp:
            continue
        for pat in ("nodejs/bin/node", "nodejs/bin/node.exe"):
            cands.append(os.path.join(sp, pat))
        cands.extend(sorted(glob.glob(os.path.join(sp, "python*", "site-packages", "nodejs", "bin", "node"))))
    for c in cands:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


class JavascriptChecks(unittest.TestCase):
    def test_node_checks_of_agent_and_cheatsheet(self):
        node = _find_node()
        if not node:
            self.skipTest("node binary not found (set OCM_NODE to run the JavaScript checks)")
        pr = subprocess.run([node, JS_FILE, ROOT], capture_output=True, text=True, timeout=120)
        out = (pr.stdout or "") + (pr.stderr or "")
        self.assertEqual(pr.returncode, 0, out)
        self.assertRegex(out, r"V21_JS_CHECKS passed=\d+ failed=0")
        n = int(out.split("passed=")[1].split()[0])
        self.assertGreaterEqual(n, 60, out)

    def test_agent_script_pieces(self):
        src = _src("esys/agent.js")
        self.assertIn('var SHOW_STORAGE_INFO = String(System.getProperty("ocm.showStorageInfo", "1")) !== "0";', src)
        self.assertIn("function storageInfoTag(addr, start, end, maskStr)", src)
        self.assertIn('return "[group=" + addr + ", start=" + start + ", end=" + end + ", mask=" + maskStr + "]";', src)
        self.assertIn("addStorageInfo(fn, addr, start, end, maskStr);", src)
        self.assertIn('fn.setComment(cur ? cur + " | " + tag : tag);', src)
        # duplicate guard: whitespace-insensitive search before appending
        self.assertIn('if (cur.replace(/\\s+/g, "").indexOf(tag.replace(/\\s+/g, "")) >= 0) return false;', src)
        # v2.1.1: Storage Info tag in the FDL editor tree function name (fn.setName)
        self.assertIn("function storageNameTag(addr, start, end, maskStr)", src)
        self.assertIn('return " [" + addr + " | " + start + "-" + end + " | " + maskStr + "]";', src)
        self.assertIn("function addStorageNameTag(fn, addr, start, end, maskStr)", src)
        self.assertIn("cleanFnName = addStorageNameTag(fn, addr, start, end, maskStr);", src)
        self.assertIn("fn.setName(clean ? clean + tag : tag.substring(1));", src)
        # the dump writes the name before the tag; fn.getName() comparisons all run before the tag is added
        self.assertIn("<Function name=\"' + xmlEscape(cleanFnName)", src)
        self.assertNotIn("xmlEscape(fn.getName())", src)
        self.assertLess(src.rindex("isPlaceholder(fn.getName())"),
                        src.index("cleanFnName = addStorageNameTag(fn, addr, start, end, maskStr);"))

    def test_cheatsheet_script_pieces(self):
        src = _src("esys/cheatsheet.js")
        for needle in ("function xmlEscape(s)", "function stripStorageTag(s)", "function xmlComment(name, comment)",
                       "function xmlValue(fn)", "function functionXml(info)", "function cheatXml(info, withGroup)",
                       "function selectedFunction(tree)", "function selectedStepInfo(state, row)",
                       "function copyToClipboard(text)", "function copyXml(withGroup)",
                       "bXml.addActionListener(function () { copyXml(false); });",
                       "bXmlGroup.addActionListener(function () { copyXml(true); });",
                       'Java.type("java.awt.datatransfer.StringSelection")',
                       "getSystemClipboard().setContents(new StringSelection(text), null)",
                       'tr("Copy XML", null, "XML \\uBCF5\\uC0AC")',
                       'tr("Copy with group", null, "\\uADF8\\uB8F9 \\uD3EC\\uD568 \\uBCF5\\uC0AC")',
                       "selectedFunction(tree) || selectedStepInfo(state, stepTable.getSelectedRow())"):
            self.assertIn(needle, src, needle)
        # group wrapper uses CRLF like the cheat sheet files
        self.assertIn("'<group id=\"' + xmlEscape(info.addr || \"\") + '\">\\r\\n  ' + functionXml(info) + \"\\r\\n</group>\"", src)

    def test_js_ascii_and_escaped_korean(self):
        for rel in ("esys/agent.js", "esys/cheatsheet.js"):
            data = _src(rel)
            self.assertTrue(all(ord(c) < 128 for c in data), rel + " must stay ASCII (\\uXXXX escapes)")
        cs = _src("esys/cheatsheet.js")
        self.assertIn('"FDL \\uD3B8\\uC9D1\\uAE30 \\uD2B8\\uB9AC\\uC5D0\\uC11C \\uC120\\uD0DD\\uD55C \\uD568\\uC218', cs)  # tooltip
        self.assertIn('"XML \\uBCF5\\uC0AC \\uC2E4\\uD328: {error}"', cs)                                   # failure message

    def test_js_utf8_roundtrip_of_escaped_labels(self):
        """The \\uXXXX labels in cheatsheet.js decode to the Korean button names the brief asks for."""
        import codecs
        self.assertEqual(codecs.decode("XML \\uBCF5\\uC0AC", "unicode_escape"), "XML 복사")
        self.assertEqual(codecs.decode("\\uADF8\\uB8F9 \\uD3EC\\uD568 \\uBCF5\\uC0AC", "unicode_escape"), "그룹 포함 복사")


class StorageInfoConfig(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_file = config.CONFIG_FILE
        config.CONFIG_FILE = os.path.join(self.tmp.name, "config.json")

    def tearDown(self):
        config.CONFIG_FILE = self.old_file
        self.tmp.cleanup()

    def test_default_on_and_helper(self):
        self.assertIs(config.DEFAULTS["show_storage_info"], True)
        self.assertTrue(config.show_storage_info({}))
        self.assertTrue(config.show_storage_info({"show_storage_info": True}))
        self.assertFalse(config.show_storage_info({"show_storage_info": False}))
        self.assertTrue(config.show_storage_info({"show_storage_info": "1"}))
        self.assertFalse(config.show_storage_info({"show_storage_info": "0"}))
        self.assertFalse(config.show_storage_info({"show_storage_info": "false"}))

    def test_old_config_loads_with_default_and_roundtrips(self):
        old = {"ui_language": "ko-KR", "ui_theme": "navy", "esys_dir": "/apps/E-Sys", "series": "G030"}
        with open(config.CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(old, f)
        cfg = config.load()
        self.assertTrue(cfg["show_storage_info"])
        cfg["show_storage_info"] = False
        config.save(cfg)
        raw = json.load(open(config.CONFIG_FILE, encoding="utf-8"))
        self.assertIs(raw["show_storage_info"], False)
        self.assertFalse(config.load()["show_storage_info"])
        self.assertFalse(config.show_storage_info(config.load()))

    def test_config_example_has_the_toggle(self):
        ex = json.load(open(os.path.join(ROOT, "config.example.json"), encoding="utf-8"))
        self.assertIs(ex["show_storage_info"], True)
        self.assertEqual(ex["ui_language"], "ko-KR")
        self.assertEqual(ex["ui_theme"], "navy")

    def test_esys_launch_command_passes_the_property(self):
        src = _src("ocm/esys.py")
        self.assertIn('f"-Docm.showStorageInfo={\'1\' if config.show_storage_info(cfg) else \'0\'}"', src)
        # the property is listed in launch_command's props (next to -Docm.tryUntested)
        cmd = src[src.index("def launch_command("):src.index("def esys_log(")]
        self.assertIn("-Docm.tryUntested", cmd)
        self.assertIn("-Docm.showStorageInfo", cmd)
        self.assertLess(cmd.index("-Docm.tryUntested"), cmd.index("-Docm.showStorageInfo"))
        self.assertLess(cmd.index("-Docm.showStorageInfo"), cmd.index("nashorn_options(d)"))


class SettingsUi(unittest.TestCase):
    def test_settings_tab_has_cheat_keys_card_with_toggle(self):
        body = _method_source("_build_settings")
        for needle in ('"CHEAT KEYS"', 'self.tr("Cheat key storage info (start / end / mask)")',
                       "config.show_storage_info(self.cfg)", "self.storage_info_var",
                       'self.adv_vars["show_storage_info"] = self.storage_info_var',
                       'ui.ToggleSwitch(ck_right, self.storage_info_var',
                       'self._advanced_toggled("show_storage_info")',
                       'self.adv_toggles["show_storage_info"] = ck_toggle',
                       "Show [3503 | 2-2 | 00000010b] in FDL editor tree function names."):
            self.assertIn(needle, body, needle)
        src = _src()
        self.assertIn('self.cfg["show_storage_info"] = self.storage_info_var.get()', _method_source("save"))
        # the toggle handler writes the config immediately (same auto-save as the Advanced toggles)
        tog = _method_source("_advanced_toggled")
        self.assertIn("self.cfg[key] = bool(self.adv_vars[key].get())", tog)
        self.assertIn("config.save(self.cfg)", tog)
        self.assertIn('self.tr("Modern v2.1.1")', src)
        self.assertNotIn('self.tr("Modern v2.1")', src)

    def test_korean_strings(self):
        ko = ui_language.korean
        self.assertEqual(ko("Modern v2.1.1"), "모던 v2.1.1")
        self.assertEqual(ko("Cheat key storage info (start / end / mask)"),
                         "치트키용 Storage Info 표시 (start / end / mask)")
        self.assertEqual(ko("Show [3503 | 2-2 | 00000010b] in FDL editor tree function names. "
                            "Applies after E-Sys restarts."),
                         "FDL 에디터 트리 함수 이름에 [3503 | 2-2 | 00000010b] 형태로 표시합니다. "
                         "E-Sys를 다시 시작하면 적용됩니다.")
        self.assertEqual(ko("OpenLauncher v3.0.1.2 - Open CAFD Map"),
                         "OpenLauncher v3.0.1.2 - Open CAFD Map (한글판 모던 에디션 v2.1.1)")

    def test_windows_launcher_bat_stays_ascii_crlf(self):
        raw = open(os.path.join(ROOT, "OpenLauncher.bat"), "rb").read()
        self.assertTrue(all(b < 128 for b in raw))
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))

    def test_guide_mentions_v21(self):
        guide = open(os.path.join(ROOT, "사용법_읽어주세요.txt"), encoding="utf-8").read()
        for needle in ("모던 에디션 v2.1.1", "show_storage_info", "치트키 Storage Info", "XML 복사", "그룹 포함 복사",
                       "v2.1에서 추가/수정한 파일", "v2.1.1에서 추가/수정한 파일",
                       "[3503 | 2-2 | 00000010b]", "[300B | 8-9 | 11111111b]", "E-Sys 25.10.03"):
            self.assertIn(needle, guide, needle)
        raw = open(os.path.join(ROOT, "사용법_읽어주세요.txt"), "rb").read()
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))


if __name__ == "__main__":
    unittest.main()
