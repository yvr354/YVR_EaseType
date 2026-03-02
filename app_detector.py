"""
app_detector.py — Detect active foreground application
Skips apps where auto-correct would be harmful (IDEs, terminals).
"""

import ctypes
import ctypes.wintypes

_DEFAULT_SKIP = {
    "code.exe", "code - insiders.exe",
    "devenv.exe", "pycharm64.exe", "pycharm.exe",
    "idea64.exe", "webstorm64.exe", "phpstorm64.exe",
    "clion64.exe", "goland64.exe", "rider64.exe",
    "notepad++.exe", "sublime_text.exe", "atom.exe",
    "vim.exe", "nvim.exe", "gvim.exe", "emacs.exe",
    "cmd.exe", "powershell.exe", "windowsterminal.exe",
    "wt.exe", "mintty.exe", "bash.exe",
    "python.exe", "python3.exe", "pythonw.exe",
    "node.exe", "git-bash.exe", "putty.exe",
}

_IDE_APPS = {
    "code.exe", "devenv.exe", "pycharm64.exe", "pycharm.exe",
    "idea64.exe", "webstorm64.exe", "notepad++.exe",
    "sublime_text.exe", "atom.exe", "vim.exe", "nvim.exe", "emacs.exe",
}


def get_active_app_name() -> str:
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        pid = ctypes.wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        hproc = ctypes.windll.kernel32.OpenProcess(0x0400 | 0x0010, False, pid)
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.psapi.GetModuleFileNameExW(hproc, None, buf, 260)
        ctypes.windll.kernel32.CloseHandle(hproc)
        path = buf.value
        if path:
            return path.split("\\")[-1].lower()
    except Exception:
        pass
    return ""


def should_skip(app_name: str, custom_skip: list) -> bool:
    if app_name in _DEFAULT_SKIP:
        return True
    return app_name.lower() in [a.lower() for a in custom_skip]


def should_skip_entirely(app_name: str, custom_skip: list) -> bool:
    return should_skip(app_name, custom_skip)


def is_ide(app_name: str) -> bool:
    return app_name in _IDE_APPS
