"""Finds libraries the package forgot: every DLL a file needs must be in the package or part of Windows. usage: check.py folder"""
import sys
from pathlib import Path

import lief

lief.logging.disable()
WINDOWS = set("""
advapi32 avrt bcrypt bcryptprimitives cabinet cfgmgr32 combase comctl32 comdlg32 crypt32 d2d1 d3d11 d3d12 d3dcompiler_47 dbghelp dnsapi dwmapi
dsound dwrite dxgi gdi32 gdiplus glu32 imm32 iphlpapi kernel32 mf mfplat mfreadwrite mpr msi msimg32 msvcrt mswsock ncrypt netapi32 ntdll ole32 oleaut32
opengl32 powrprof propsys psapi rpcrt4 secur32 setupapi shell32 shlwapi user32 userenv uxtheme version windowscodecs winhttp wininet winmm winscard winspool.drv
wintrust wldap32 ws2_32 wsock32 wtsapi32
""".split())
root = Path(sys.argv[1])
files = [p for p in root.rglob("*") if p.suffix.lower() in (".dll", ".pyd", ".exe")]
missing = {}
for path in files:
    part = path.relative_to(root).parts[0]      # the engine and Java are separate programs: a library shipped for one does not help the other
    have = {p.name.lower() for p in files if p.relative_to(root).parts[0] == part}
    pe = lief.PE.parse(str(path))
    if pe.header.machine != lief.PE.Header.MACHINE_TYPES.AMD64:
        print("not 64-bit:", path.relative_to(root))
        continue
    for needed in pe.imports:
        name = needed.name.lower()
        if name not in have and name.removesuffix(".dll") not in WINDOWS and not name.startswith(("api-ms-", "ext-ms-")):
            missing.setdefault(name, []).append(str(path.relative_to(root)))
for name, users in missing.items():
    print("missing", name, "for", *users[:3])
print(f"checked {len(files)} program files")
sys.exit(bool(missing))
