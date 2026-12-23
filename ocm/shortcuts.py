"""Windows shortcuts (.lnk) for OpenLauncher, made with PowerShell + WScript.Shell (no extra packages).

The script reads everything through environment variables (OCM_*), so folder names with spaces, Korean
characters or quotes never have to be escaped into the PowerShell command line.
"""
import os

NAME = "OpenLauncher.lnk"
FOLDERS = ("Desktop", "Programs")     # Programs = Start menu > Programs

PS_SCRIPT = (
    "$f = if ($env:OCM_FOLDER -eq 'Programs') { [Environment]::GetFolderPath('Programs') } "
    "else { [Environment]::GetFolderPath('Desktop') }; "
    "$link = Join-Path $f $env:OCM_NAME; "
    "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($link); "
    "$s.TargetPath = $env:OCM_T; "
    "if ($env:OCM_A) { $s.Arguments = '\"' + $env:OCM_A + '\"' }; "
    "$s.WorkingDirectory = $env:OCM_W; "
    "if ($env:OCM_I) { $s.IconLocation = $env:OCM_I }; "
    "if ($env:OCM_D) { $s.Description = $env:OCM_D }; "
    "$s.Save(); Write-Output $link"
)


def command():
    """The PowerShell command line (Windows)."""
    return ["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_SCRIPT]


def build_env(folder, target, workdir, arguments="", icon="",
              description="OpenLauncher - Open CAFD Map", name=NAME, base=None):
    """Environment for command(): which shortcut folder, what it points at (e.g. OpenLauncher.bat)."""
    if folder not in FOLDERS:
        raise ValueError(f"unknown shortcut folder: {folder!r}")
    env = dict(os.environ if base is None else base)
    env.update(OCM_FOLDER=folder, OCM_NAME=name, OCM_T=target, OCM_A=arguments or "",
               OCM_W=workdir or "", OCM_I=icon or "", OCM_D=description or "")
    return env


def bat_env(folder, root, bat_name="OpenLauncher.bat", icon="", base=None):
    """A shortcut in folder that points at <root>\\OpenLauncher.bat, starting in <root>."""
    target = os.path.join(root, bat_name)
    return build_env(folder, target, root, icon=icon, base=base)
