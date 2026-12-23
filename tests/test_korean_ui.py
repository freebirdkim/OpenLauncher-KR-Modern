"""Checks for the Korean edition (ko-KR): the translator, the strings passed to tr() in the two Tk windows, and the
E-Sys scripts (pure ASCII sources with \\uXXXX escapes, so every Windows code page reads them the same way).

    python -m unittest tests.test_korean_ui -v
"""
import ast
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import config  # noqa: E402
import ui_language  # noqa: E402

JS_FILES = ("esys/tools.js", "esys/cheatsheet.js", "esys/fahelper.js", "esys/dtc.js")

# Strings that are shown only in the git-clone-only dialogs blocked in the Korean edition, or that are identifiers /
# language names / numbers, so they stay as they are.
ALLOWED_ENGLISH = {
    "ISTA DiagDocDb", "1.25", "1.5", "2", "English", "German (Deutsch)", "BimmerCode",
}


def joinstr_sample(node):
    """A JoinedStr as it reads with every {value} replaced by X (None for anything else)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(str(v.value) if isinstance(v, ast.Constant) else "X" for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = joinstr_sample(node.left), joinstr_sample(node.right)
        return None if a is None or b is None else a + b
    if isinstance(node, ast.IfExp):
        return joinstr_sample(node.body) or joinstr_sample(node.orelse)
    return None


class KoreanTranslator(unittest.TestCase):
    def test_language_codes(self):
        self.assertIs(ui_language.translator("ko-KR"), ui_language.korean)
        self.assertIs(ui_language.translator("zh-CN"), ui_language.chinese)
        self.assertIs(ui_language.translator("en"), str)

    def test_static_and_dynamic_strings(self):
        ko = ui_language.korean
        self.assertEqual(ko("Settings"), "설정")
        self.assertEqual(ko("12 CAFDs"), "CAFD 12개")
        self.assertEqual(ko("Installed 2026.12.22.1\nAvailable 2026.12.23.1"), "설치됨 2026.12.22.1\n사용 가능 2026.12.23.1")
        self.assertEqual(ko("Launch E-Sys 26.04.02 or BimmerCode Backup Editor"), "E-Sys 26.04.02 또는 BimmerCode 백업 편집기 시작")
        self.assertEqual(ko("E-Sys 26.04.02\nmain series G020"), "E-Sys 26.04.02\n메인 시리즈 G020")
        self.assertNotEqual(ko("Clean boot"), "Clean boot")
        self.assertEqual(ko("E-Sys"), "E-Sys")              # identifiers pass through
        self.assertEqual(ko("wert_02 aktiv"), "wert_02 aktiv")

    def test_templates_keep_placeholders(self):
        ko = ui_language.korean
        self.assertEqual(ko("  ({diff} of {nbytes} bytes differ)").format(diff=1, nbytes=2), "  (2바이트 중 1바이트 다름)")
        self.assertEqual(ko("Installed launcher: {ver}").format(ver="v3.0.1.2"), "설치된 런처: v3.0.1.2")
        self.assertEqual(ko("{n} parameters").format(n=3), "파라미터 3개")
        self.assertEqual(ko("Option titles: None."), "옵션 제목: None.")

    def test_default_language_is_korean(self):
        self.assertEqual(config.DEFAULTS["ui_language"], "ko-KR")
        self.assertTrue(config.KOREAN_EDITION)

    def test_ista_status_strings_have_korean(self):
        for path in ("", "missing.sqlite"):
            text = config.ista_db_status(path)[1]
            self.assertNotEqual(ui_language.korean(text), text)


class WindowStrings(unittest.TestCase):
    def test_every_tr_literal_is_translated(self):
        missing = []
        for rel in ("openlauncher.py", "ocm/bc_gui.py"):
            tree = ast.parse(open(os.path.join(ROOT, rel), encoding="utf-8").read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "tr" \
                        and node.args:
                    text = joinstr_sample(node.args[0])
                    if text is None or text in ALLOWED_ENGLISH or text.startswith(("This moves the git clone",
                                                                                         "This switches the git clone")):
                        continue                                 # git-clone dialogs (blocked in the Korean edition)
                    # placeholders the JoinedStr sample made 'X': try the real kind of value too
                    variants = [text,
                                text.replace("Launch option: X X (", "Launch option: 이름 표시 on ("),
                                text.replace("You changed or added X file(s)", "You changed or added 2 file(s)"),
                                text.replace("X backups", "3 backups"),
                                text.replace("X staged change(s)", "2 staged change(s)")]
                    if all(ui_language.korean(v) == v for v in variants):
                        missing.append((rel, text[:80]))
        self.assertEqual(missing, [])

    def test_esys_scripts_get_korean_ui_property(self):
        src = open(os.path.join(ROOT, "ocm", "esys.py"), encoding="utf-8").read()
        self.assertIn('"ko-KR" if cfg.get("ui_language") == "ko-KR"', src)

    def test_languages_list_offers_korean(self):
        src = open(os.path.join(ROOT, "openlauncher.py"), encoding="utf-8").read()
        self.assertIn('"ko-KR": "한국어"', src)


class EsysScripts(unittest.TestCase):
    def test_ascii_only(self):
        for rel in JS_FILES:
            data = open(os.path.join(ROOT, rel), encoding="utf-8").read()
            self.assertTrue(all(ord(c) < 128 for c in data), rel + " has non-ASCII characters")

    def test_korean_strings_are_escaped(self):
        for rel in JS_FILES:
            data = open(os.path.join(ROOT, rel), encoding="utf-8").read()
            # tr(english, chinese, korean) with a Korean (Hangul syllable) escape in the third argument
            ko_calls = re.findall(r'tr\("(?:[^"\\]|\\.)*",\s*(?:null|"(?:[^"\\]|\\.)*")\s*,\s*"((?:[^"\\]|\\.)*)"\)', data)
            hangul = [s for s in ko_calls if re.search(r"\\u[ACD][0-9A-F]{3}", s)]
            self.assertTrue(hangul, rel + " has no escaped Korean tr() strings")
            # no two-argument tr(english, chinese) call left (it would fall back to English in Korean)
            two = re.findall(r'tr\("(?:[^"\\]|\\.)*"\s*,\s*"(?:[^"\\]|\\.)*"\s*\)', data)
            self.assertEqual(two, [], rel + " has tr() calls without a Korean argument")

    def test_korean_selects_the_korean_argument(self):
        data = open(os.path.join(ROOT, "esys/tools.js"), encoding="utf-8").read()
        self.assertIn('var korean = String(System.getProperty("ocm.ui")) === "ko-KR";', data)
        self.assertIn("if (korean) return ko !== undefined ? ko : english;", data)


if __name__ == "__main__":
    unittest.main()
