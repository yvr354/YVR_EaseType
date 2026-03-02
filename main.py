import sys, os, shutil, threading, asyncio, ctypes, winreg


APP_NAME    = "YVR Easy Type"
EXE_NAME    = "YVR.exe"
STARTUP_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
UNINST_KEY  = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\YVREasyType"

# ── This makes local imports work inside PyInstaller EXE ──────────────────
if getattr(sys, 'frozen', False):
    # Running as EXE — add the bundle folder to sys.path
    sys.path.insert(0, os.path.join(sys._MEIPASS))
else:
    # Running as script — add current folder
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Now these imports will work in both dev AND EXE


def ensure_single_instance():
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "YVREasyType_Mutex")
    if ctypes.windll.kernel32.GetLastError() == 183:
        sys.exit(0)
    return mutex


def self_install():
    try:
        dest_dir = os.path.join(os.environ.get("APPDATA", ""), "YVREasyType")
        dest_exe = os.path.join(dest_dir, EXE_NAME)
        current  = sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__)
        if os.path.normcase(current) == os.path.normcase(dest_exe):
            return
        os.makedirs(dest_dir, exist_ok=True)
        shutil.copy2(current, dest_exe)
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_KEY, 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{dest_exe}"')
        winreg.CloseKey(key)
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINST_KEY)
        winreg.SetValueEx(key, "DisplayName",     0, winreg.REG_SZ,    APP_NAME)
        winreg.SetValueEx(key, "DisplayVersion",  0, winreg.REG_SZ,    "1.0.0")
        winreg.SetValueEx(key, "Publisher",       0, winreg.REG_SZ,    APP_NAME)
        winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ,    dest_dir)
        winreg.SetValueEx(key, "DisplayIcon",     0, winreg.REG_SZ,    dest_exe)
        winreg.SetValueEx(key, "NoModify",        0, winreg.REG_DWORD, 1)
        winreg.CloseKey(key)
        os.startfile(dest_exe)
        sys.exit(0)
    except Exception as e:
        print(f"[Install] {e}")


def main():
    _mutex = ensure_single_instance()

    from config import Config
    from hook import KeyboardHook
    from tray import TrayIcon
    
    config = Config()
    loop   = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()
    hook = KeyboardHook(config=config, loop=loop)
    hook.start()
    tray = TrayIcon(config=config, hook=hook)
    tray.run()
    hook.stop()
    loop.call_soon_threadsafe(loop.stop)
    sys.exit(0)


if __name__ == "__main__":
    main()
