"""Display strings for the OpenLauncher and Backup Editor windows."""
import re

ZH_CN = {
    "OpenLauncher - Open CAFD Map": "OpenLauncher 中文版 - Open CAFD Map",
    "BimmerCode Backup Editor - Open CAFD Map": "BimmerCode 备份编辑器 - Open CAFD Map",
    "source checkout": "源码版本",
    "⌂   Home": "⌂   首页",
    "Home": "首页",
    "Start E-Sys, build definitions, stay up to date": "启动 E-Sys、生成定义并保持更新",
    "⚙   Settings": "⚙   设置",
    "Settings": "设置",
    "Paths and options, saved to config.json": "路径和选项，保存到 config.json",
    "≡   Activity": "≡   活动",
    "Activity": "活动",
    "Everything OpenLauncher did this session": "本次会话中 OpenLauncher 做过的事",
    "OpenLauncher": "OpenLauncher",
    "Part of the Open CAFD Map project": "Open CAFD Map 项目的一部分",
    "Top up my gas tank on Ko-fi?": "请作者喝杯咖啡（Ko-fi）？",
    "OpenLauncher is free. If you paid for it, ask for a refund and download the verified release from GitHub.": "OpenLauncher 是免费的。如果有人向你收费，请要求退款，并从 GitHub 下载经过校验的版本。",
    "Launch": "启动",
    "Launch E-Sys or BimmerCode Backup Editor": "启动 E-Sys 或 BimmerCode 备份编辑器",
    "▶  Start E-Sys": "▶  启动 E-Sys",
    "▶  Start E-Sys (clean boot)": "▶  启动 E-Sys（干净启动）",
    "BimmerCode Backup Editor": "BimmerCode 备份编辑器",
    "⚙  Launch options  ▾": "⚙  启动选项  ▾",
    "E-SYS": "E-SYS",
    "PSDZDATA": "PSDZDATA",
    "E-SYS LABELS": "E-SYS 名称",
    "BACKUP EDITOR": "备份编辑器",
    "Definitions": "定义",
    "Build definitions": "生成定义",
    "Not needed: E-Sys and the BC Backup Editor build on demand": "通常不需要：E-Sys 和备份编辑器会按需生成",
    "Apply names": "应用名称",
    "After editing names": "改完名称后使用",
    "Check contributions": "检查贡献",
    "Before you contribute": "提交贡献之前使用",
    "Updates": "更新",
    "DEFINITIONS (NAMES)": "定义（名称）",
    "LAUNCHER": "启动器",
    "Check for updates": "检查更新",
    "Update now": "立即更新",
    "Definitions up to date": "定义已是最新",
    "Working...": "正在处理...",
    "Check for launcher update": "检查启动器更新",
    "Update launcher": "更新启动器",
    "Launcher up to date": "启动器已是最新",
    "Launcher updates off": "启动器更新已关闭",
    "Force update": "强制更新",
    "Back to stable": "回到稳定版",
    "You're on the v3 preview": "当前是 v3 预览版",
    "Try the preview": "试用预览版",
    "Test the next v3 version early; Back to stable returns any time": "可以提前试用下一版 v3，随时回到稳定版",
    "Workspace": "工作区",
    "Names": "名称库",
    "Logs": "日志",
    "Desktop shortcut": "桌面快捷方式",
    "Ready.": "就绪。",
    "All features on": "全部功能已开启",
    "Turn all features on": "打开全部功能",
    "Clean boot (troubleshooting)    –  start your E-Sys.bat as it is, no OpenLauncher features": "干净启动（排查问题）    –  原样启动 E-Sys.bat，不加载 OpenLauncher 功能",
    "Clean boot: E-Sys.bat as it is, no OpenLauncher features": "干净启动：原样运行 E-Sys.bat，不加载 OpenLauncher 功能",
    "Paths": "路径",
    "E-Sys folder": "E-Sys 文件夹",
    "contains E-Sys.bat, jre\\ and lib\\": "其中应有 E-Sys.bat、jre\\ 和 lib\\",
    "psdzdata folder": "psdzdata 文件夹",
    "empty = the one E-Sys is set up with": "留空则使用 E-Sys 已配置的那一份",
    "Main series": "主系列",
    "Pick your car's main series, or type another code": "选择车辆主系列，或手工输入其他代码",
    "Reference vehicle": "参考车型",
    "shortens value labels to what matters for this vehicle class": "按这个车型缩短取值说明",
    "E-Sys UI scale": "E-Sys 界面缩放",
    "try 1 if E-Sys's window gets drawn over itself on a scaled display": "高缩放屏幕上如果窗口叠在一起，试 1",
    "E-Sys language": "E-Sys 语言",
    "E-Sys's menus and messages, for E-Sys started by OpenLauncher": "仅作用于 OpenLauncher 启动的 E-Sys 菜单和提示",
    "DB, decrypted cache, definitions, logs (never committed)": "数据库、解密缓存、定义和日志（不会提交）",
    "BimmerCode backups": "BimmerCode 备份",
    "optional: folder with your .cod (iOS) or .dat (Android) backups": "可选：存放 .cod（iOS）或 .dat（Android）备份的文件夹",
    "Cheat sheets": "速查表",
    "optional: FDL cheat-sheet XMLs (imported locally only)": "可选：本地导入的 FDL 速查表 XML",
    "ISTA DiagDocDb": "ISTA DiagDocDb",
    "optional: decrypted DiagDocDb .sqlite (option-code titles)": "可选：已解密的 DiagDocDb .sqlite（配置码标题）",
    "Browse": "浏览",
    "Options": "选项",
    "Export every CAFD version (bigger; otherwise the newest 3 plus the versions in your BimmerCode backups)": "导出每个 CAFD 版本（体积更大；否则只保留最新 3 个，外加备份里的版本）",
    "Try anyway: allow Cheat Sheet Apply on E-Sys versions OpenLauncher wasn't tested with (tested: 25.x and 26.x)": "仍然尝试：允许在未经测试的 E-Sys 版本上应用速查表（已测试：25.x 和 26.x）",
    "Save settings": "保存设置",
    "Open logs folder": "打开日志文件夹",
    "Clear": "清空",
    "Found": "已找到",
    "Not found": "未找到",
    "Set the E-Sys folder in Settings": "请在设置里指定 E-Sys 文件夹",
    "Ready": "就绪",
    "Check the psdzdata folder": "请检查 psdzdata 文件夹",
    "Others built on demand": "其余按需生成",
    "On demand": "按需生成",
    "Built as you open CAFDs": "打开 CAFD 时生成",
    "Built when you open it": "打开编辑器时生成",
    "Definitions built": "定义已生成",
    "E-Sys default (its own UI.Scale)": "沿用 E-Sys 自身缩放",
    "1 - no scaling": "1 - 不缩放",
    "E-Sys default (its own language setting)": "沿用 E-Sys 自身语言",
    "English": "英语",
    "German (Deutsch)": "德语",
    "Name Injection": "注入名称",
    "Names and value labels in the CAF / FDL trees and the vehicle profile": "在 CAF / FDL 树和车辆配置里显示名称和取值说明",
    "Build labels on demand": "按需生成名称",
    "New CAFD versions are labelled in the background": "新的 CAFD 版本在后台补上名称",
    "Additional Utilities": "附加工具",
    "Compare NCD, Cheat Sheet, FA Helper and DTC in E-Sys's navigation bar": "在 E-Sys 导航栏加入比较 NCD、速查表、FA 助手和故障码",
    "FA / SVT auto-backup": "自动备份 FA / SVT",
    "Copies every FA / SVT read from the car to FA\\FABak and SVT\\SVTBak": "把从车上读到的 FA / SVT 复制到 FA\\FABak 和 SVT\\SVTBak",
    "Clean boot": "干净启动",
    "Settings saved to config.json": "设置已保存到 config.json",
    "Optional: not set, the shipped option titles are used": "可选：未设置，使用自带的配置标题",
    "✓ Decrypted DiagDocDb: option titles come from ISTA": "✓ 已解密的 DiagDocDb：配置标题来自 ISTA",
    "✗ Encrypted (ISTA's own file) or not a database: the shipped option titles are used": "✗ 仍是加密文件或不是数据库：改用自带的配置标题",
    "✗ File not found: the shipped option titles are used": "✗ 找不到文件：改用自带的配置标题",
    "✗ Not ISTA's DiagDocDb: the shipped option titles are used": "✗ 不是 ISTA 的 DiagDocDb：改用自带的配置标题",
    "✗ Can't be read: the shipped option titles are used": "✗ 无法读取：改用自带的配置标题",
    "file not found": "找不到文件",
    "not a plain SQLite database: ISTA's own DiagDocDb is encrypted, and only a decrypted copy works": "不是明文 SQLite 数据库：ISTA 自带的 DiagDocDb 是加密的，只有解密后的副本才能用",
    "doesn't have ISTA's option table (XEP_SALAPAS): not a DiagDocDb": "没有 ISTA 的配置表（XEP_SALAPAS）：不是 DiagDocDb",
    "Wait for the current task to finish first.": "请先等当前任务完成。",
    "Close E-Sys first: it runs Open CAFD Map's files from this install, and the update replaces them.": "请先关闭 E-Sys。它正在使用本安装目录里的文件，更新会替换这些文件。",
    "Set the E-Sys folder first (it is used to decrypt your psdzdata).": "请先设置 E-Sys 文件夹（解密 psdzdata 需要它）。",
    "You don't need a full build anymore.": "现在不需要再做全量生成。",
    "The Backup Editor doesn't need a full build anymore.": "备份编辑器现在不需要全量生成。",
    "• E-Sys: OpenLauncher names each CAFD the first time you open it.": "• E-Sys：第一次打开某个 CAFD 时，OpenLauncher 会给它补上名称。",
    "• E-Sys: Build labels on demand is off in Launch options, so E-Sys only shows names for CAFDs a full build has built. Turn it on and you don't need this.": "• E-Sys：启动选项里的“按需生成名称”已关闭，所以只有全量生成过的 CAFD 才有名称。打开该选项后就不必做全量生成。",
    "• BimmerCode Backup Editor: when you open it or import backups, it builds definitions for only the CAFDs in your backups, usually in under a minute.": "• BimmerCode 备份编辑器：打开或导入备份时，只为备份里的 CAFD 生成定义，通常不到一分钟。",
    "A full build reads every CAFD in your psdzdata for one main series and can take half an hour or more. It's only needed for the command-line search tools.": "全量生成会读取该主系列在 psdzdata 里的每个 CAFD，可能要半小时或更久。只有命令行搜索工具才需要。",
    "Run a full build anyway?": "仍然做全量生成吗？",
    "E-Sys": "E-Sys",
    "E-Sys is already running": "E-Sys 已在运行",
    "An E-Sys window is already open. Two E-Sys instances can conflict (PsdZ). Start another one anyway?": "已经有一个 E-Sys 窗口。同时开两个可能冲突（PsdZ）。仍然再启动一个吗？",
    "Start E-Sys": "启动 E-Sys",
    "Start E-Sys (clean boot)": "启动 E-Sys（干净启动）",
    "BimmerCode Backup Editor started.": "已启动 BimmerCode 备份编辑器。",
    "Refresh": "刷新",
    "Diff 2 selected backups": "对比选中的两个备份",
    "Check originals": "检查原始备份",
    "Open out folder": "打开输出文件夹",
    "Import new backups from source folder": "从源文件夹导入新备份",
    "Select a backup on the left.": "请在左侧选择一个备份。",
    "Backups (ctrl-click two for Diff)": "备份（按住 Ctrl 点两个可对比）",
    "Search": "搜索",
    "Group": "分组",
    "named only": "仅已命名",
    "staged only": "仅已暂存",
    "Apply filter": "应用筛选",
    "Values (* = current, double-click to stage)": "取值（* 为当前值，双击即可暂存）",
    "Stage selected value": "暂存所选取值",
    "Custom value (hex, e.g. 01000B5A... or 01, 00, 0B, 5A, ...)": "自定义值（十六进制，例如 01000B5A... 或 01, 00, 0B, 5A, ...）",
    "allow values outside the CAFD's list": "允许 CAFD 列表以外的值",
    "Stage custom": "暂存自定义值",
    "Staged changes (for the loaded backup)": "已暂存的修改（针对当前打开的备份）",
    "Remove": "移除",
    "Clear all": "全部清除",
    "Note (saved in the .txt log next to the new backup)": "备注（会写到新备份旁边的 .txt 日志）",
    "Write new backup": "写出新备份",
    "New backups keep the source backup's signature block. Restore one low-risk change first (see docs/BC_EDITOR.md). Originals are never modified.": "新备份会保留源备份的签名块。请先恢复一项低风险修改（见 docs/BC_EDITOR.md）。原始备份不会被改动。",
    "Preparing definitions for your backups ...": "正在为备份准备定义...",
    "Discard staged changes?": "放弃已暂存的修改？",
    "The definitions for your backups aren't ready yet.": "备份所需的定义还没准备好。",
    "Not in definition DB": "定义库里没有",
    "Nothing to write": "没有可写出的内容",
    "Load a backup and stage at least one change.": "请先加载备份，并至少暂存一项修改。",
    "Write new backup?": "写出新备份？",
    "A NEW backup is written to out\\ (the source is not changed). Continue?": "新备份会写到 out\\（源文件不会改动）。继续吗？",
    "Write failed": "写出失败",
    "New backup written": "已写出新备份",
    "Diff": "对比",
    "Ctrl-click exactly two backups (same ECU / CAFD version).": "请按住 Ctrl，正好选择两个备份（同一 ECU / CAFD 版本）。",
    "Not editable": "不能编辑",
    "SYSTEM (signature) datagroups can't be edited.": "SYSTEM（签名）数据组不能编辑。",
    "Invalid value": "无效的值",
    "Select a parameter first.": "请先选择一个参数。",
    "Type or paste a value into the custom value box first.": "请先在自定义值框里输入或粘贴一个值。",
    "src": "来源",
    "diag": "地址",
    "ecu": "ECU",
    "cafd": "CAFD",
    "date": "日期",
    "grp": "组",
    "name": "名称",
    "value": "值",
    "label": "说明",
    "staged": "已暂存",
    "hex": "十六进制",
    "param": "参数",
    "old": "原值",
    "new": "新值",
    "X3, X4 (G01/G02), X3 M, X4 M": "X3、X4（G01/G02）、X3 M、X4 M",
    "X5, X6 (G05/G06), X5 M, X6 M": "X5、X6（G05/G06）、X5 M、X6 M",
    "X7 (G07)": "X7（G07）",
    "iX3 (G08)": "iX3（G08）",
    "7 Series (G11/G12)": "7系（G11/G12）",
    "8 Series (G14/G15/G16), M8": "8系（G14/G15/G16）、M8",
    "3/4 Series, i4, M3/M4 (G20/G21/G22/G23/G26/G28/G8x)": "3/4系、i4、M3/M4（G20/G21/G22/G23/G26/G28/G8x）",
    "Z4 (G29)": "Z4（G29）",
    "5/6 Series (G30/G31/G32), M5": "5/6系（G30/G31/G32）、M5",
    "5 Series long (G38)": "长轴5系（G38）",
    "2 Series Coupé, M2 (G42/G87)": "2系双门、M2（G42/G87）",
    "5 Series (G60)": "5系（G60）",
    "7 Series (G70)": "7系（G70）",
    "Supra (J29)": "Supra（J29）",
    "2 Series Active Tourer (U06)": "2系 Active Tourer（U06）",
    "7 Series (F01/F02)": "7系（F01/F02）",
    "5/6 Series (F10-F13, F06), M5/M6": "5/6系（F10-F13、F06）、M5/M6",
    "X5/X6 (F15/F16), X5 M/X6 M": "X5/X6（F15/F16）、X5 M/X6 M",
    "1/2 Series (F20-F23), M2": "1/2系（F20-F23）、M2",
    "X3/X4 (F25/F26)": "X3/X4（F25/F26）",
    "3/4 Series (F30-F36), M3/M4": "3/4系（F30-F36）、M3/M4",
    "1 Series (F40), 2 Gran Coupé (F44)": "1系（F40）、2系 Gran Coupé（F44）",
    "2 Active/Gran Tourer (F45/F46)": "2系 Active/Gran Tourer（F45/F46）",
    "MINI (F54-F60)": "MINI（F54-F60）",
    "i3 (I01)": "i3（I01）",
    "iX (I20)": "iX（I20）",
    "Contains E-Sys.bat, jre\\ and lib\\": "其中应有 E-Sys.bat、jre\\ 和 lib\\",
    "Empty = the one E-Sys is set up with": "留空则使用 E-Sys 已配置的那一份",
    "Shortens value labels to what matters for this vehicle class": "按这个车型缩短取值说明",
    "Try 1 if E-Sys's window gets drawn over itself on a scaled display": "高缩放屏幕上如果窗口叠在一起，试 1",
    "Optional: folder with your .cod (iOS) or .dat (Android) backups": "可选：存放 .cod（iOS）或 .dat（Android）备份的文件夹",
    "Optional: FDL cheat-sheet XMLs (imported locally only)": "可选：本地导入的 FDL 速查表 XML",
    "OpenLauncher language": "OpenLauncher 界面语言",
    "Save settings and restart OpenLauncher to switch languages": "保存设置并重新启动 OpenLauncher 后生效",
    "Off: ": "已关闭：",
}

PATTERNS = (
    (re.compile(r"^Launch E-Sys (.+) or BimmerCode Backup Editor$"), r"启动 E-Sys \1 或 BimmerCode 备份编辑器"),
    (re.compile(r"^E-Sys (.+)\nmain series (.+)$"), r"E-Sys \1\n主系列 \2"),
    (re.compile(r"^Installed (.+)\nAvailable (.+)$"), r"已安装 \1\n可用 \2"),
    (re.compile(r"^Installed (\d[\d.]*)$"), r"已安装 \1"),
    (re.compile(r"^([\d,]+) CAFDs$"), r"\1 个 CAFD"),
    (re.compile(r"^([\d,]+) CAFD versions from your backups$"), r"来自备份的 \1 个 CAFD 版本"),
    (re.compile(r"^(\d+) backups$"), r"\1 个备份"),
    (re.compile(r"^Off: (.+)$"), r"已关闭：\1"),
    (re.compile(r"^(\d+) staged change\(s\) belong to the loaded backup\. Discard them\?$"), r"当前备份有 \1 项已暂存修改。放弃它们吗？"),
)


def chinese(text):
    if text in ZH_CN:
        return ZH_CN[text]
    for pattern, replacement in PATTERNS:
        if pattern.fullmatch(text):
            return pattern.sub(replacement, text)
    return "\n".join(ZH_CN.get(line, line) for line in text.split("\n"))


# ---------------------------------------------------------------------------------------------- Korean (ko-KR)
# Korean edition: every visible string of the OpenLauncher and Backup Editor windows, keyed by the English text the
# window passes to tr(). Dynamic messages are matched by PATTERNS_KO (template or function).
KO = {
    "source checkout": "소스 체크아웃",
    "OpenLauncher": "OpenLauncher",
    "Part of the Open CAFD Map project": "Open CAFD Map 프로젝트의 일부",
    "Top up my gas tank on Ko-fi?": "Ko-fi로 개발자에게 커피 한 잔 후원하기?",
    "OpenLauncher is free. If you paid for it, ask for a refund and download the verified release from GitHub.":
        "OpenLauncher는 무료입니다. 돈을 냈다면 환불을 요청하고 GitHub에서 검증된 배포판을 받으세요.",
    "⌂   Home": "⌂   홈",
    "Home": "홈",
    "Start E-Sys, build definitions, stay up to date": "E-Sys 시작, 정의 생성, 최신 상태 유지",
    "⚙   Settings": "⚙   설정",
    "Settings": "설정",
    "Paths and options, saved to config.json": "경로와 옵션, config.json에 저장",
    "≡   Activity": "≡   활동",
    "Activity": "활동",
    "Everything OpenLauncher did this session": "이번 세션에서 OpenLauncher가 한 모든 작업",
    "Launch": "시작",
    "Launch E-Sys or BimmerCode Backup Editor": "E-Sys 또는 BimmerCode 백업 편집기 시작",
    "▶  Start E-Sys": "▶  E-Sys 시작",
    "▶  Start E-Sys (clean boot)": "▶  E-Sys 시작(클린 부팅)",
    "BimmerCode Backup Editor": "BimmerCode 백업 편집기",
    "⚙  Launch options  ▾": "⚙  시작 옵션  ▾",
    "E-SYS": "E-SYS",
    "PSDZDATA": "PSDZDATA",
    "E-SYS LABELS": "E-SYS 라벨",
    "BACKUP EDITOR": "백업 편집기",
    "Definitions": "정의",
    "Build definitions": "정의 생성",
    "Not needed: E-Sys and the BC Backup Editor build on demand":
        "보통 필요 없음: E-Sys와 백업 편집기는 열 때 자동으로 생성",
    "Apply names": "이름 적용",
    "After editing names": "이름을 수정한 뒤 실행",
    "Check contributions": "기여 점검",
    "Before you contribute": "기여하기 전에",
    "Updates": "업데이트",
    "DEFINITIONS (NAMES)": "정의(이름)",
    "Check for updates": "업데이트 확인",
    "Update now": "지금 업데이트",
    "Definitions up to date": "정의가 최신입니다",
    "Working...": "작업 중...",
    "LAUNCHER": "런처",
    "Check for launcher update": "런처 업데이트 확인",
    "Update launcher": "런처 업데이트",
    "Launcher up to date": "런처가 최신입니다",
    "Launcher updates off": "런처 업데이트 꺼짐",
    "Force update": "강제 업데이트",
    "Back to stable": "정식판으로 돌아가기",
    "You're on the v3 preview": "v3 미리보기 버전을 쓰고 있습니다",
    "Try the preview": "미리보기 체험",
    "Test the next v3 version early; Back to stable returns any time":
        "다음 v3 버전을 미리 시험해 보세요; 언제든 정식판으로 돌아갈 수 있습니다",
    "Workspace": "워크스페이스",
    "Names": "이름 폴더",
    "Logs": "로그",
    "Desktop shortcut": "바탕 화면 바로가기",
    "Ready.": "준비됨.",
    "All features on": "모든 기능 켜짐",
    "Turn all features on": "모든 기능 켜기",
    "Clean boot (troubleshooting)    –  start your E-Sys.bat as it is, no OpenLauncher features":
        "클린 부팅(문제 해결)    –  E-Sys.bat을 그대로 실행, OpenLauncher 기능 없음",
    "Clean boot: E-Sys.bat as it is, no OpenLauncher features":
        "클린 부팅: E-Sys.bat 그대로 실행, OpenLauncher 기능 없음",
    "Paths": "경로",
    "OpenLauncher language": "OpenLauncher 언어",
    "save settings and restart OpenLauncher to switch languages":
        "언어를 바꾸려면 설정을 저장하고 OpenLauncher를 다시 시작하세요",
    "E-Sys folder": "E-Sys 폴더",
    "contains E-Sys.bat, jre\\ and lib\\": "E-Sys.bat, jre\\, lib\\ 가 들어 있는 폴더",
    "psdzdata folder": "psdzdata 폴더",
    "empty = the one E-Sys is set up with": "비워 두면 E-Sys에 설정된 폴더를 사용",
    "Main series": "메인 시리즈",
    "Your car's main series (F030 for an F82). Value labels and their option codes are worked out for it; names don't "
    "depend on it. Not the E-Sys target: see the lookup below":
        "내 차의 메인 시리즈(F82라면 F030). 값 라벨과 옵션 코드가 이 값 기준으로 계산됩니다. 이름에는 영향이 없습니다. "
        "E-Sys 연결 대상이 아니니 아래 조회표를 보세요",
    "Reference vehicle": "참조 차량",
    "shortens value labels to what matters for this vehicle class":
        "이 차량 등급에 맞는 내용만 남기도록 값 라벨을 줄임",
    "E-Sys UI scale": "E-Sys UI 배율",
    "try 1 if E-Sys's window gets drawn over itself on a scaled display":
        "배율이 높은 화면에서 E-Sys 창이 겹쳐 그려지면 1을 시도하세요",
    "E-Sys language": "E-Sys 언어",
    "E-Sys's menus and messages, for E-Sys started by OpenLauncher":
        "OpenLauncher로 시작한 E-Sys의 메뉴와 메시지 언어",
    "DB, decrypted cache, definitions, logs (never committed)":
        "DB, 복호화 캐시, 정의, 로그 (커밋되지 않음)",
    "BimmerCode backups": "BimmerCode 백업 폴더",
    "optional: folder with your .cod (iOS) or .dat (Android) backups":
        "선택: .cod(iOS) 또는 .dat(Android) 백업이 있는 폴더",
    "Cheat sheets": "치트시트 폴더",
    "optional: FDL cheat-sheet XMLs (imported locally only)":
        "선택: FDL 치트시트 XML (로컬에만 가져옴)",
    "ISTA DiagDocDb": "ISTA DiagDocDb",
    "optional: decrypted DiagDocDb .sqlite (option-code titles)":
        "선택: 복호화된 DiagDocDb .sqlite (옵션 코드 제목)",
    "Browse": "찾아보기",
    "Options": "옵션",
    "Export every CAFD version (bigger; otherwise the newest 3 plus the versions in your BimmerCode backups)":
        "모든 CAFD 버전 내보내기(용량이 큼; 끄면 최신 3개와 BimmerCode 백업에 있는 버전만)",
    "Try anyway: allow Cheat Sheet Apply on E-Sys versions OpenLauncher wasn't tested with (tested: 25.x and 26.x)":
        "그래도 시도: OpenLauncher가 테스트하지 않은 E-Sys 버전에서도 치트시트 적용 허용 (테스트됨: 25.x, 26.x)",
    "Save settings": "설정 저장",
    "Open logs folder": "로그 폴더 열기",
    "Clear": "지우기",
    "Found": "찾음",
    "Not found": "없음",
    "Set the E-Sys folder in Settings": "설정에서 E-Sys 폴더를 지정하세요",
    "Ready": "준비됨",
    "Check the psdzdata folder": "psdzdata 폴더를 확인하세요",
    "Others built on demand": "나머지는 열 때 생성",
    "On demand": "열 때 생성",
    "Built as you open CAFDs": "CAFD를 열 때 생성",
    "Built when you open it": "편집기를 열 때 생성",
    "Definitions built": "정의 생성됨",
    "E-Sys default (its own UI.Scale)": "E-Sys 기본값(E-Sys 자체 UI.Scale)",
    "1 - no scaling": "1 - 배율 없음",
    "E-Sys default (its own language setting)": "E-Sys 기본값(E-Sys 자체 언어 설정)",
    "Name Injection": "이름 표시",
    "Names and value labels in the CAF / FDL trees and the vehicle profile":
        "CAF / FDL 트리와 차량 프로파일에 이름과 값 라벨 표시",
    "Build labels on demand": "열 때 이름 생성",
    "New CAFD versions are labelled in the background": "새 CAFD 버전은 백그라운드에서 이름이 붙음",
    "Additional Utilities": "추가 유틸리티",
    "Compare NCD, Cheat Sheet, FA Helper and DTC in E-Sys's navigation bar":
        "E-Sys 탐색 바에 NCD 비교, 치트시트, FA 도우미, DTC 추가",
    "FA / SVT auto-backup": "FA / SVT 자동 백업",
    "Copies every FA / SVT read from the car to FA\\FABak and SVT\\SVTBak":
        "차에서 읽은 모든 FA / SVT를 FA\\FABak과 SVT\\SVTBak에 복사",
    "Clean boot": "클린 부팅",
    "Settings saved to config.json": "설정이 config.json에 저장되었습니다",
    "Optional: not set, the shipped option titles are used": "선택 사항: 설정하지 않음, 기본 포함된 옵션 제목을 사용",
    "✓ Decrypted DiagDocDb: option titles come from ISTA": "✓ 복호화된 DiagDocDb: 옵션 제목을 ISTA에서 가져옴",
    "✗ Encrypted (ISTA's own file) or not a database: the shipped option titles are used":
        "✗ 암호화됨(ISTA 원본 파일) 또는 데이터베이스 아님: 기본 포함된 옵션 제목을 사용",
    "✗ File not found: the shipped option titles are used": "✗ 파일을 찾을 수 없음: 기본 포함된 옵션 제목을 사용",
    "✗ Not ISTA's DiagDocDb: the shipped option titles are used":
        "✗ ISTA DiagDocDb가 아님: 기본 포함된 옵션 제목을 사용",
    "✗ Can't be read: the shipped option titles are used": "✗ 읽을 수 없음: 기본 포함된 옵션 제목을 사용",
    "file not found": "파일을 찾을 수 없습니다",
    "not a plain SQLite database: ISTA's own DiagDocDb is encrypted, and only a decrypted copy works":
        "일반 SQLite 데이터베이스가 아닙니다: ISTA 원본 DiagDocDb는 암호화되어 있어 복호화한 사본만 사용할 수 있습니다",
    "doesn't have ISTA's option table (XEP_SALAPAS): not a DiagDocDb":
        "ISTA 옵션 테이블(XEP_SALAPAS)이 없습니다: DiagDocDb가 아닙니다",
    "Chassis lookup: main series and E-Sys connection target": "섀시 조회: 메인 시리즈와 E-Sys 연결 대상",
    "BMW gives every chassis two codes that often look alike. The main series (setting above) is what OpenLauncher "
    "works out value labels for. The E-Sys connection target is what you select when connecting in E-Sys, the start "
    "of the car's I-step.":
        "BMW는 섀시마다 비슷해 보이는 두 가지 코드를 씁니다. 메인 시리즈(위 설정)는 OpenLauncher가 값 라벨을 계산하는 "
        "기준이고, E-Sys 연결 대상은 E-Sys에서 연결할 때 고르는 값으로 차량 I-step의 앞부분입니다.",
    "Choose your chassis code": "섀시 코드를 고르세요",
    "No chassis list yet: Check for updates brings data\\fa": "섀시 목록이 아직 없습니다: 업데이트 확인으로 data\\fa를 받으세요",
    "Not in psdzdata's tables": "psdzdata 표에 없음",
    "Wait for the current task to finish first.": "먼저 진행 중인 작업이 끝날 때까지 기다려 주세요.",
    "Close E-Sys first: it runs Open CAFD Map's files from this install, and the update replaces them.":
        "E-Sys를 먼저 닫아 주세요: 이 설치 폴더의 Open CAFD Map 파일을 실행 중이고, 업데이트가 그 파일들을 바꿉니다.",
    "Set the E-Sys folder first (it is used to decrypt your psdzdata).":
        "먼저 E-Sys 폴더를 설정하세요 (psdzdata 복호화에 필요합니다).",
    "E-Sys is already running": "E-Sys가 이미 실행 중입니다",
    "An E-Sys window is already open. Two E-Sys instances can conflict (PsdZ). Start another one anyway?":
        "E-Sys 창이 이미 열려 있습니다. 두 인스턴스가 충돌할 수 있습니다(PsdZ). 그래도 하나 더 시작할까요?",
    "Start E-Sys": "E-Sys 시작",
    "Start E-Sys (clean boot)": "E-Sys 시작(클린 부팅)",
    "BimmerCode Backup Editor started.": "BimmerCode 백업 편집기를 시작했습니다.",
    "Update definitions": "정의 업데이트",
    "There's no preview newer than this version right now. Check again later.":
        "지금은 이 버전보다 새로운 미리보기가 없습니다. 나중에 다시 확인하세요.",
    "No stable release was found. Check again later.": "정식 배포판을 찾지 못했습니다. 나중에 다시 확인하세요.",
    "Install the preview now?": "지금 미리보기를 설치할까요?",
    "Go back to stable now?": "지금 정식판으로 돌아갈까요?",
    "Update now?": "지금 업데이트할까요?",
    "You don't need a full build anymore.": "이제 전체 생성을 할 필요가 없습니다.",
    "The Backup Editor doesn't need a full build anymore.": "백업 편집기에는 이제 전체 생성이 필요 없습니다.",
    "• E-Sys: OpenLauncher names each CAFD the first time you open it.":
        "• E-Sys: 처음 여는 CAFD는 OpenLauncher가 열 때 이름을 붙입니다.",
    "• E-Sys: Build labels on demand is off in Launch options, so E-Sys only shows names for CAFDs a full build "
    "has built. Turn it on and you don't need this.":
        "• E-Sys: 시작 옵션의 '열 때 이름 생성'이 꺼져 있어 전체 생성한 CAFD에만 이름이 보입니다. 그 옵션을 켜면 전체 "
        "생성이 필요 없습니다.",
    "• BimmerCode Backup Editor: when you open it or import backups, it builds definitions for only the CAFDs in "
    "your backups, usually in under a minute.":
        "• BimmerCode 백업 편집기: 열거나 백업을 가져올 때 내 백업에 있는 CAFD만 정의를 생성하며 보통 1분 안에 끝납니다.",
    "A full build reads every CAFD in your psdzdata for one main series and can take half an hour or more. It's "
    "only needed for the command-line search tools.":
        "전체 생성은 psdzdata에서 해당 메인 시리즈의 모든 CAFD를 읽으며 30분 이상 걸릴 수 있습니다. 명령줄 검색 "
        "도구에만 필요합니다.",
    "Run a full build anyway?": "그래도 전체 생성을 할까요?",
    "E-Sys closed.": "E-Sys가 닫혔습니다.",
    "could not create the shortcut": "바로가기를 만들지 못했습니다",
    "Launch options: all features on (from the next E-Sys start)":
        "시작 옵션: 모든 기능 켜짐 (다음 E-Sys 시작부터 적용)",
    "Off: ": "꺼짐: ",
    "Installed launcher: git clone": "설치된 런처: git 클론",
    "Installed launcher: {ver}": "설치된 런처: {ver}",
    "Available: v{ver}": "사용 가능: v{ver}",
    " ({n} new commit(s))": " (새 커밋 {n}개)",
    "this Korean edition keeps its files: install a newer Korean package instead of updating the launcher":
        "이 한글판은 런처 자체를 자동 업데이트하지 않습니다. 새 버전이 나오면 새 한글판 패키지를 받아 설치하세요",
    "source checkout without a VERSION file: install a release to get launcher updates":
        "VERSION 파일이 없는 소스 체크아웃: 런처 업데이트를 하려면 배포판을 설치하세요",
    "this is a git clone, but git isn't on PATH": "git 클론이지만 PATH에 git이 없습니다",
    "All": "모든 파일",
    # BimmerCode Backup Editor
    "BimmerCode Backup Editor - Open CAFD Map": "BimmerCode 백업 편집기 - Open CAFD Map",
    "Refresh": "새로 고침",
    "Diff 2 selected backups": "선택한 백업 2개 비교",
    "Check originals": "원본 점검",
    "Open out folder": "출력 폴더 열기",
    "Import new backups from source folder": "원본 폴더에서 새 백업 가져오기",
    "Select a backup on the left.": "왼쪽에서 백업을 선택하세요.",
    "Backups (ctrl-click two for Diff)": "백업 (Ctrl+클릭으로 두 개 선택 → 비교)",
    "Search": "검색",
    "Group": "그룹",
    "named only": "이름 있는 것만",
    "staged only": "임시 저장만",
    "Apply filter": "필터 적용",
    "Values (* = current, double-click to stage)": "값 (* = 현재 값, 더블클릭하면 임시 저장)",
    "Stage selected value": "선택한 값 임시 저장",
    "Custom value (hex, e.g. 01000B5A... or 01, 00, 0B, 5A, ...)":
        "사용자 지정 값 (HEX, 예: 01000B5A... 또는 01, 00, 0B, 5A, ...)",
    "allow values outside the CAFD's list": "CAFD 목록 밖의 값 허용",
    "Stage custom": "사용자 지정 값 임시 저장",
    "Staged changes (for the loaded backup)": "임시 저장한 변경 (현재 불러온 백업)",
    "Remove": "제거",
    "Clear all": "모두 지우기",
    "Note (saved in the .txt log next to the new backup)": "메모 (새 백업 옆의 .txt 로그에 저장)",
    "Write new backup": "새 백업 쓰기",
    "New backups keep the source backup's signature block. Restore one low-risk change first (see docs/BC_EDITOR.md). "
    "Originals are never modified.":
        "새 백업은 원본의 서명 블록을 그대로 유지합니다. 먼저 위험도가 낮은 변경 하나로 복원을 시험해 보세요"
        "(docs/BC_EDITOR.md 참고). 원본은 절대 수정되지 않습니다.",
    "Preparing definitions for your backups ...": "백업에 필요한 정의를 준비하는 중 ...",
    "Discard staged changes?": "임시 저장한 변경을 버릴까요?",
    "The definitions for your backups aren't ready yet.": "백업에 필요한 정의가 아직 준비되지 않았습니다.",
    "Not in definition DB": "정의 DB에 없음",
    "Nothing to write": "쓸 내용 없음",
    "Load a backup and stage at least one change.": "백업을 불러오고 변경을 하나 이상 임시 저장하세요.",
    "Write new backup?": "새 백업을 쓸까요?",
    "Write failed": "쓰기 실패",
    "New backup written": "새 백업을 썼습니다",
    "Diff": "비교",
    "Ctrl-click exactly two backups (same ECU / CAFD version).":
        "Ctrl+클릭으로 백업을 정확히 두 개 선택하세요(같은 ECU / CAFD 버전).",
    "Not editable": "편집 불가",
    "SYSTEM (signature) datagroups can't be edited.": "SYSTEM(서명) 데이터그룹은 편집할 수 없습니다.",
    "Invalid value": "잘못된 값",
    "Select a parameter first.": "먼저 파라미터를 선택하세요.",
    "Type or paste a value into the custom value box first.":
        "먼저 사용자 지정 값 칸에 값을 입력하거나 붙여넣으세요.",
    "src": "출처", "diag": "주소", "ecu": "ECU", "cafd": "CAFD", "date": "날짜",
    "grp": "그룹", "name": "이름", "value": "값", "label": "설명", "staged": "임시 저장",
    "hex": "HEX", "param": "파라미터", "old": "이전 값", "new": "새 값",
    "(all)": "(전체)",
    "Import": "가져오기",
    "done": "완료",
    "Value": "값",
    "SYSTEM datagroup (signature) - not editable": "SYSTEM 데이터그룹(서명) - 편집할 수 없음",
    " (the earlier staged change was removed).": " (앞서 임시 저장한 변경을 지웠습니다).",
    "Definitions ready.": "정의가 준비되었습니다.",
    "{n} parameters": "파라미터 {n}개",
    "  ({diff} of {nbytes} bytes differ)": "  ({nbytes}바이트 중 {diff}바이트 다름)",
    "Not staged: {text}": "임시 저장 안 됨: {text}",
    "Staged {name} = {hex}": "임시 저장: {name} = {hex}",
    # Modern edition: E-Sys version banner, toggle switches, theme, shortcuts
    "E-Sys version": "E-Sys 버전",
    "E-Sys version unknown": "E-Sys 버전을 알 수 없음",
    "E-Sys not found": "E-Sys를 찾지 못했습니다",
    "Set the E-Sys folder": "E-Sys 폴더를 설정하세요",
    "Main series: {series}": "메인 시리즈: {series}",
    "▶  Start": "▶  실행",
    "▶  Start (clean boot)": "▶  실행 (클린 부팅)",
    "+ Add E-Sys": "+ E-Sys 추가",
    "Add E-Sys folder": "E-Sys 폴더 추가",
    "That folder doesn't look like an E-Sys folder (E-Sys.bat and lib\\esysGui.jar not found). Add it anyway?":
        "E-Sys 폴더 같지 않습니다(E-Sys.bat, lib\\esysGui.jar 없음). 그래도 추가할까요?",
    "E-Sys folder switched: {name} ({dir})": "E-Sys 폴더 전환: {name} ({dir})",
    "E-Sys profile added: {name}": "E-Sys 프로필 추가됨: {name}",
    "E-Sys profile already added: {name}": "이미 등록된 E-Sys 폴더입니다: {name}",
    "Launch options": "시작 옵션",
    "PSDZDATA": "PSDZDATA",
    "E-Sys names": "E-Sys 이름",
    "Backup editor": "백업 편집기",
    "BimmerCode": "BimmerCode",
    "Edit backups safely": "백업을 안전하게 편집",
    "Originals are never modified": "원본은 수정되지 않습니다",
    "Open backup editor": "백업 편집기 열기",
    "Launcher update": "런처 업데이트",
    "git clone": "git 클론",
    "Theme": "테마",
    "Dark Navy": "다크 네이비",
    "Dark Charcoal (classic)": "다크 차콜(기존)",
    "Light": "라이트",
    "Dark Navy is the modern default; a theme change applies after OpenLauncher restarts":
        "다크 네이비가 모던 기본 테마입니다. 테마를 바꾸면 OpenLauncher를 다시 시작한 뒤 적용됩니다",
    "Theme saved. Restart OpenLauncher now to apply it?":
        "테마가 저장되었습니다. 지금 OpenLauncher를 다시 시작해 적용할까요?",
    "Restart OpenLauncher to apply the new theme.":
        "새 테마를 적용하려면 OpenLauncher를 다시 시작하세요.",
    "◐\nTheme": "◐\n테마",
    "Shortcuts": "바로가기",
    "Create shortcuts that point to OpenLauncher.bat":
        "OpenLauncher.bat을 가리키는 바로가기를 만듭니다",
    "Create desktop shortcut": "바탕 화면 바로가기 만들기",
    "Create Start menu shortcut": "시작 메뉴 바로가기 만들기",
    "Start menu shortcut": "시작 메뉴 바로가기",
    "Shortcut created: {path}": "바로가기 생성됨: {path}",
    "Help": "도움말",
    "Usage guide not found: {path}": "사용법 파일을 찾지 못했습니다: {path}",
    "Status refreshed.": "상태를 새로 고쳤습니다.",
    "⇩  Check updates": "⇩  업데이트 확인",
    "↻  Refresh": "↻  새로 고침",
    "▦  Workspace": "▦  워크스페이스",
    "?  Help": "?  도움말",
    # Modern v2: System tab + redesigned Settings tab (folder cards, accent swatches, chassis lookup, advanced)
    "System": "시스템",
    "🖥\nSystem": "🖥\n시스템",
    "This PC and E-Sys memory": "이 PC와 E-Sys 메모리",
    "Paths and options": "경로와 옵션",
    "Window scale": "창 배율",
    "Change": "변경",
    "Choose": "선택",
    "Not set": "설정 안 됨",
    "Not set: the shipped option titles are used": "설정 안 됨: 포함된 옵션 제목 사용",
    "Not set: the default workspace folder is used": "설정 안 됨: 기본 워크스페이스 폴더 사용",
    "Appearance": "외관",
    "Point color": "포인트 컬러",
    "Point color: {name}": "포인트 컬러: {name}",
    "UI language": "UI 언어",
    "Chassis lookup": "차대 조회",
    "Chassis code": "차대 코드",
    "E-Sys connection target": "E-Sys 연결 대상",
    "Advanced": "고급",
    "Saved automatically to config.json": "config.json에 자동 저장됨",
    "Export every CAFD version": "모든 CAFD 버전 내보내기",
    "Try anyway (untested E-Sys)": "그대로 시도 (미검증 E-Sys)",
    "Update automatically (definitions · names data only)": "자동 업데이트 (정의·이름 데이터만)",
    "Close when E-Sys starts": "E-Sys 실행 시 런처 자동 닫기",
    "Language": "언어",
    "Language changed. Restart OpenLauncher now to switch languages?":
        "언어가 바뀌었습니다. 지금 OpenLauncher를 다시 시작해 언어를 바꿀까요?",
    "Restart OpenLauncher to switch languages.": "언어를 바꾸려면 OpenLauncher를 다시 시작하세요.",
    "Appearance saved. Restart OpenLauncher now to apply it?":
        "외관이 저장되었습니다. 지금 OpenLauncher를 다시 시작해 적용할까요?",
    "Restart OpenLauncher to apply the new look.": "새 외관을 적용하려면 OpenLauncher를 다시 시작하세요.",
    "Blue": "블루", "Orange": "오렌지", "Red": "레드", "Gold": "골드", "Cyan": "시안",
    "Emerald": "에메랄드", "Purple": "퍼플", "Pink": "핑크", "Charcoal": "차콜",
    "Light Blue": "라이트 블루", "Light Green": "라이트 그린", "Teal": "틸",
    "Reading...": "확인 중...",
    "↻ Refresh": "↻ 새로고침",
    "Memory": "메모리",
    "Vehicle link (ENET)": "차량 연결 (ENET)",
    "Storage": "저장 장치",
    "Network": "네트워크",
    "Adapter": "어댑터",
    "Gateway": "게이트웨이",
    "Status": "상태",
    "Adapters that are not connected are hidden": "연결되지 않은 어댑터는 숨김",
    "E-Sys memory": "E-Sys 메모리",
    "The most memory E-Sys (Java) may use · applies from the next E-Sys start":
        "E-Sys(Java)가 쓸 수 있는 최대 메모리 · 다음 E-Sys 시작부터 적용",
    "Default": "기본값",
    "Custom": "직접 입력",
    "Apply": "적용",
    "Next: E-Sys default": "다음 설정: E-Sys 기본값",
    "Next: {text} (-Xmx{mb}m)": "다음 설정: {text} (-Xmx{mb}m)",
    "Enter a number (for example 1536)": "숫자를 입력하세요 (예: 1536)",
    "Use at least 256 MB": "256 MB 이상으로 설정하세요",
    "At most {gb} (half of this PC's memory)": "최대 {gb} (이 PC 메모리의 절반)",
    "E-Sys memory set to the default — applies from the next E-Sys start":
        "E-Sys 메모리를 기본값으로 설정했습니다 — 다음 E-Sys 시작부터 적용",
    "E-Sys memory set to {text} (-Xmx{mb}m) — applies from the next E-Sys start":
        "E-Sys 메모리를 {text}로 설정했습니다 (-Xmx{mb}m) — 다음 E-Sys 시작부터 적용",
    "Recommended for this PC: {gb}": "이 PC 권장: {gb}",
    "Now: {text} (-Xmx{mb}m)": "지금: {text} (-Xmx{mb}m)",
    "Now: E-Sys default ({gb})": "지금: E-Sys 기본값 ({gb})",
    "Now: E-Sys default": "지금: E-Sys 기본값",
    "Default = the setting inside E-Sys ({gb})": "기본값 = E-Sys 자체 설정 ({gb})",
    "Default = the setting inside E-Sys": "기본값 = E-Sys 자체 설정",
    "E-Sys default": "E-Sys 기본값",
    "E-Sys now: running": "E-Sys 지금: 실행 중",
    "E-Sys now: not running": "E-Sys 지금: 실행 중 아님",
    "Could not read this PC's information": "이 PC의 정보를 읽지 못했습니다",
    "Build {build}": "빌드 {build}",
    "Read at {time}": "확인 시각 {time}",
    "Cores: {c} · Threads: {t}": "코어 {c}개 · 스레드 {t}개",
    "Board: {b}": "메인보드: {b}",
    "{pct}% in use": "{pct}% 사용 중",
    "Cable connected": "케이블 연결됨",
    "Not connected": "연결 안 됨",
    "No 169.254.x.x link-local address": "169.254.x.x 링크-로컬 주소 없음",
    "Found automatically · {n}": "자동 감지 · {n}",
    "No storage information": "저장 장치 정보 없음",
    "Healthy": "정상",
    "Warning": "주의",
    "Unhealthy": "비정상",
    "Unknown": "알 수 없음",
    "USB drive": "USB 드라이브",
    "Disk": "디스크",
    "System disk": "시스템 디스크",
    "free {free} of {total} · {pct}%": "여유 {free} / {total} · {pct}%",
    "No connected adapters": "연결된 어댑터 없음",
    "Vehicle link": "차량 연결",
    "Internet": "인터넷",
    "Auto-update: definitions and names data": "자동 업데이트: 정의·이름 데이터",
    "E-Sys started: closing OpenLauncher": "E-Sys를 시작했습니다: OpenLauncher를 닫습니다",
    # Modern v2.1: cheat key storage info (FDL comments) + cheat sheet XML copy (v2.1.1: also the FDL tree name)
    "Modern v2.1.1": "모던 v2.1.1",
    "Cheat key storage info (start / end / mask)": "치트키용 Storage Info 표시 (start / end / mask)",
    "Show [3503 | 2-2 | 00000010b] in FDL editor tree function names. Applies after E-Sys restarts.":
        "FDL 에디터 트리 함수 이름에 [3503 | 2-2 | 00000010b] 형태로 표시합니다. E-Sys를 다시 시작하면 적용됩니다.",
}


def _ko_choose(m):
    return "불러온 백업에 임시 저장한 변경이 " + m.group(1) + "개 있습니다. 버릴까요?"


def _ko_ista_warning(m):
    return ("이 파일은 ISTA DiagDocDb로 쓸 수 없습니다:\n" + m.group(1) + "\n\n" + korean(m.group(2)) + ".\n\n"
            "선택 사항입니다: '정의 생성'은 Open CAFD Map에 포함된 옵션 제목을 대신 사용합니다. "
            "복호화한 사본이 없으면 입력란을 비워 두세요.")


def _ko_launch_option(m):
    return "시작 옵션: " + korean(m.group(1)) + (" 켜짐" if m.group(2) == "on" else " 꺼짐") + " (다음 E-Sys 시작부터 적용)"


def _ko_not_one_of(m):
    return m.group(1) + "은(는) " + m.group(2) + "의 값이 아닙니다. 그래도 임시 저장하려면 " \
        "'CAFD 목록 밖의 값 허용'에 체크하세요."


def _ko_byte_line(m):
    return "바이트 " + m.group(1) + (("-" + m.group(2)) if m.group(2) else "") + "  마스크 " + m.group(3) + \
        "   현재값: " + m.group(4)


def _ko_write_new_backup(m):
    return ("원본: " + m.group(1) + "\n\n" + m.group(2) + "\n\n"
            "새 백업이 out\\ 폴더에 기록됩니다(원본은 바뀌지 않음). 계속할까요?")


def _ko_ista_log(m):
    return "ISTA DiagDocDb: " + korean(m.group(1)) + ". 대신 기본 포함된 옵션 제목으로 생성합니다."


def _ko_esys_not_found(m):
    return "E-Sys를 '" + m.group(1) + "'에서 찾지 못했습니다(" + m.group(2) + " 없음). OpenLauncher에서 E-Sys 폴더를 " \
           "설정하세요."


PATTERNS_KO = (
    (re.compile(r"^OpenLauncher (.*) - Open CAFD Map$"), r"OpenLauncher \1 - Open CAFD Map (한글판 모던 에디션 v2.1.1)"),
    (re.compile(r"^Installed (.+)\nAvailable (.+)$"), r"설치됨 \1\n사용 가능 \2"),
    (re.compile(r"^Installed (\d[\d.]*)$"), r"설치됨 \1"),
    (re.compile(r"^([\d,]+) CAFDs$"), r"CAFD \1개"),
    (re.compile(r"^([\d,]+) CAFD versions from your backups$"), r"백업의 CAFD 버전 \1개"),
    (re.compile(r"^E-Sys (.+)\nmain series (.+)$"), r"E-Sys \1\n메인 시리즈 \2"),
    (re.compile(r"^Launch E-Sys (.+) or BimmerCode Backup Editor$"), r"E-Sys \1 또는 BimmerCode 백업 편집기 시작"),
    (re.compile(r"^Off: (.+)$"), r"꺼짐: \1"),
    (re.compile(r"^Launch option: (.+) (on|off) \(from the next E-Sys start\)$"), _ko_launch_option),
    (re.compile(r"^can't be read \((.*)\)$"), r"읽을 수 없습니다 (\1)"),
    (re.compile(r"^can't be opened \((.*)\)$"), r"열 수 없습니다 (\1)"),
    (re.compile(r"^This file can't be used as the ISTA DiagDocDb:\n(.*)\n\n(.*)\.\n\nIt's optional: Build definitions "
                r"uses the option titles that ship with Open CAFD Map instead\. Clear the field if you don't have a "
                r"decrypted copy\.$"), _ko_ista_warning),
    (re.compile(r"^ISTA DiagDocDb: (.*)\. Builds use the shipped option titles instead\.$"), _ko_ista_log),
    (re.compile(r"^Main series \(setting above\): (.+)$"), r"메인 시리즈(위 설정): \1"),
    (re.compile(r"^E-Sys connection target: (.+), the start of the car's I-step$"),
     r"E-Sys 연결 대상: \1 (차량 I-step의 앞부분)"),
    (re.compile(r"^E-Sys not found in '(.*)' \(missing (.*)\)\. Set the E-Sys folder in OpenLauncher\.$"),
     _ko_esys_not_found),
    (re.compile(r"^Clean boot needs (.+), which doesn't exist in this E-Sys folder\.$"),
     r"클린 부팅에는 \1 파일이 필요하지만 이 E-Sys 폴더에 없습니다."),
    (re.compile(r"^Couldn't download the standalone Nashorn this E-Sys needs: (.*)$"),
     r"E-Sys에 필요한 독립 실행형 Nashorn을 내려받지 못했습니다: \1"),
    (re.compile(r"^(.+): the download doesn't match its SHA-256; nothing was installed$"),
     r"\1: 내려받은 파일이 SHA-256과 일치하지 않아 설치하지 않았습니다"),
    (re.compile(r"^Option titles: (.*)\.$"), lambda m: "옵션 제목: " + korean(m.group(1)) + "."),
    (re.compile(r"^You changed or added (\d+) file\(s\) in names/definitions/data \(e\.g\. (.+)\)\.\nThey will be "
                r"backed up to workspace\\backups and replaced by the published versions\. Continue\?$"),
     lambda m: "names/definitions/data에서 바꾸거나 추가한 파일이 " + m.group(1) + "개 있습니다(예: " + m.group(2) + ").\n"
               "workspace\\backups에 백업한 뒤 배포된 버전으로 바꿉니다. 계속할까요?"),
    (re.compile(r"^Shortcut created: (.*)$"), r"바로가기 생성됨: \1"),
    # Modern edition: dynamic messages (templates are also in KO, for .format() after tr())
    (re.compile(r"^Main series: (.*)$"), r"메인 시리즈: \1"),
    (re.compile(r"^E-Sys folder switched: (.+) \((.+)\)$"), r"E-Sys 폴더 전환: \1 (\2)"),
    (re.compile(r"^E-Sys profile added: (.+)$"), r"E-Sys 프로필 추가됨: \1"),
    (re.compile(r"^E-Sys profile already added: (.+)$"), r"이미 등록된 E-Sys 폴더입니다: \1"),
    (re.compile(r"^Usage guide not found: (.+)$"), r"사용법 파일을 찾지 못했습니다: \1"),
    # BimmerCode Backup Editor
    (re.compile(r"^(\d+) backup(s)?$"), lambda m: m.group(1) + "개 백업"),
    (re.compile(r"^(\d+) staged change\(s\) belong to the loaded backup\. Discard them\?$"),
     _ko_choose),
    (re.compile(r"^(\S+)/(\S+)   group: (\S+)   CAFD (.*)$"), r"\1/\2   그룹: \3   CAFD \4"),
    (re.compile(r"^byte (\d+)(?:-(\d+))?  mask (\S+)   current: (.*)$"), _ko_byte_line),
    (re.compile(r"^driven by: (.*)$"), r"연동: \1"),
    (re.compile(r"^Source: (.+)\n\n([\s\S]*)\n\nA NEW backup is written to out\\ \(the source is not changed\)\. "
                r"Continue\?$"), _ko_write_new_backup),
    (re.compile(r"^Not staged: (.*)$"), r"임시 저장 안 됨: \1"),
    (re.compile(r"^Staged (.+) = (.+)$"), r"임시 저장: \1 = \2"),
    (re.compile(r"^  \((\d+) of (\d+) bytes differ\)$"), r"  (\2바이트 중 \1바이트 다름)"),
    (re.compile(r"^(.+): that is the backup's current value - nothing to stage$"),
     r"\1: 백업의 현재 값과 같습니다 - 임시 저장할 내용이 없습니다"),
    (re.compile(r"^Decrypting (\d+) CAFD version\(s\) from your psdzdata \.\.\.$"),
     r"psdzdata에서 CAFD 버전 \1개 복호화 중 ..."),
    (re.compile(r"^Building definitions for (\d+) CAFD version\(s\) \.\.\.$"),
     r"CAFD 버전 \1개 정의 생성 중 ..."),
    (re.compile(r"^(.+) is not one of (.+)'s values\. Tick 'allow values outside the CAFD's list' to stage it "
                r"anyway\.$"), _ko_not_one_of),
    # Modern v2: System page / Settings templates, also when already formatted
    (re.compile(r"^E-Sys default \((.+)\)$"), r"E-Sys 기본값 (\1)"),
    (re.compile(r"^Recommended for this PC: (.+)$"), r"이 PC 권장: \1"),
    (re.compile(r"^At most (.+) \(half of this PC's memory\)$"), r"최대 \1 (이 PC 메모리의 절반)"),
    (re.compile(r"^Now: (.+)$"), lambda m: "지금: " + korean(m.group(1))),
    (re.compile(r"^Default = the setting inside E-Sys(?: \((.+)\))?$"),
     lambda m: "기본값 = E-Sys 자체 설정" + (f" ({m.group(1)})" if m.group(1) else "")),
    (re.compile(r"^Build (.+)$"), r"빌드 \1"),
    (re.compile(r"^Read at (.+)$"), r"확인 시각 \1"),
    (re.compile(r"^Cores: (\d+) · Threads: (\d+)$"), r"코어 \1개 · 스레드 \2개"),
    (re.compile(r"^Board: (.+)$"), r"메인보드: \1"),
    (re.compile(r"^(\d+)% in use$"), r"\1% 사용 중"),
    (re.compile(r"^free (.+) of (.+) · (\d+)%$"), r"여유 \1 / \2 · \3%"),
    (re.compile(r"^Found automatically · (\d+)$"), r"자동 감지 · \1"),
    (re.compile(r"^Point color: (.+)$"), lambda m: "포인트 컬러: " + korean(m.group(1))),
    (re.compile(r"^E-Sys memory set to the default — applies from the next E-Sys start$"),
     "E-Sys 메모리를 기본값으로 설정했습니다 — 다음 E-Sys 시작부터 적용"),
    (re.compile(r"^E-Sys memory set to (.+) \(-Xmx(\d+)m\) — applies from the next E-Sys start$"),
     r"E-Sys 메모리를 \1로 설정했습니다 (-Xmx\2m) — 다음 E-Sys 시작부터 적용"),
    (re.compile(r"^Next: (.+) \(-Xmx(\d+)m\)$"), r"다음 설정: \1 (-Xmx\2m)"),
)


def _ko_entry(text):
    if text in KO:
        return KO[text]
    if text:                                          # the help texts are shown with a capital first letter
        for alt in (text[0].upper() + text[1:], text[0].lower() + text[1:]):
            if alt in KO:
                return KO[alt]
    for pattern, replacement in PATTERNS_KO:
        m = pattern.fullmatch(text)
        if m:
            return replacement(m) if callable(replacement) else m.expand(replacement)
    return None


def korean(text):
    hit = _ko_entry(text)
    if hit is not None:
        return hit
    if "\n" not in text:
        return text
    out = []
    for line in text.split("\n"):
        got = _ko_entry(line)
        if got is None and line:
            for pattern, replacement in PATTERNS_KO:
                m = pattern.fullmatch(line)
                if m:
                    got = replacement(m) if callable(replacement) else m.expand(replacement)
                    break
        out.append(line if got is None else got)
    return "\n".join(out)


def translator(language):
    if language == "zh-CN":
        return chinese
    if language == "ko-KR":
        return korean
    return str
