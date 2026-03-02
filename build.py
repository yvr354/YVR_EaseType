import subprocess, sys, os, shutil

def run(cmd, desc):
    print(f"\n{'='*55}\n  {desc}\n{'='*55}")
    r = subprocess.run(cmd, shell=True)
    if r.returncode != 0:
        print(f"\n❌ Failed: {desc}"); sys.exit(1)
    print(f"✅ Done: {desc}")

def find_nsis():
    for p in [r"C:\Program Files (x86)\NSIS\makensis.exe",
              r"C:\Program Files\NSIS\makensis.exe"]:
        if os.path.exists(p): return p
    return None

def main():
    print("\n" + "="*55)
    print("  YVR Easy Type — Build")
    print("="*55)

    run(f'"{sys.executable}" -m pip install -r requirements.txt',
        "Installing dependencies")

    # Use spec file — tells PyInstaller exactly what to include
    run(f'"{sys.executable}" -m PyInstaller YVR.spec --clean',
        "Building YVR.exe")

    exe = os.path.join("dist", "YVR.exe")
    if not os.path.exists(exe):
        print("❌ YVR.exe not found"); sys.exit(1)
    shutil.copy(exe, "YVR.exe")
    print("   → YVR.exe ready")

    nsis = find_nsis()
    if not nsis:
        print("\n⚠  NSIS not found — get from nsis.sourceforge.io")
        print("   EXE ready at: dist/YVR.exe")
        return

    run(f'"{nsis}" installer.nsi', "Building YVR_EasyType_Setup.exe")
    print("\n" + "="*55)
    print("  ✅ DONE — Send YVR_EasyType_Setup.exe to users")
    print("="*55)

if __name__ == "__main__":
    main()
