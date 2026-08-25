import os
import sys
import shutil
import subprocess
from pathlib import Path

def run_cmd(cmd, cwd=None):
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd)
    if result.returncode != 0:
        print(f"Error: Command failed with exit code {result.returncode}")
        sys.exit(1)

def locate_iscc():
    # a. ISCC.exe on PATH
    path_iscc = shutil.which("ISCC.exe")
    if path_iscc:
        return path_iscc
    
    # b. %LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe
    localappdata = os.environ.get("LOCALAPPDATA", "")
    if localappdata:
        p = Path(localappdata) / "Programs" / "Inno Setup 6" / "ISCC.exe"
        if p.exists():
            return str(p)
            
    # c. %ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
    pf86 = os.environ.get("ProgramFiles(x86)", "")
    if pf86:
        p = Path(pf86) / "Inno Setup 6" / "ISCC.exe"
        if p.exists():
            return str(p)
            
    # d. %ProgramFiles%\Inno Setup 6\ISCC.exe
    pf = os.environ.get("ProgramFiles", "")
    if pf:
        p = Path(pf) / "Inno Setup 6" / "ISCC.exe"
        if p.exists():
            return str(p)
            
    return None

def extract_version_info(project_root):
    version_file = project_root / "common" / "version.py"
    info = {}
    if version_file.exists():
        with open(version_file, "r", encoding="utf-8") as f:
            for line in f:
                if "=" in line:
                    key, val = line.split("=", 1)
                    info[key.strip()] = val.strip().strip('"\'')
    return info

def main():
    target = "all"
    if len(sys.argv) > 1:
        target = sys.argv[1].lower()
        if target not in ["poise", "align", "all"]:
            print("Usage: python build.py [poise|align|all]")
            sys.exit(1)
            
    apps_to_build = ["Poise", "Align"] if target == "all" else [target.capitalize()]

    print("--- 1. Checking PyInstaller ---")
    try:
        import PyInstaller
    except ImportError:
        print("Error: PyInstaller is not installed.")
        print("Please run: pip install pyinstaller")
        sys.exit(1)
    
    print("--- 2. Checking Inno Setup 6 ---")
    iscc_path = locate_iscc()
    if not iscc_path:
        print("Error: Inno Setup 6 compiler (ISCC.exe) not found.")
        print("Please download and install it from: https://jrsoftware.org/isdl.php")
        sys.exit(1)
    print(f"Resolved ISCC to: {iscc_path}")
    
    current_dir = Path(__file__).parent.resolve()
    project_root = current_dir.parent
    
    version_info = extract_version_info(project_root)
    app_version = version_info.get("APP_VERSION", "1.0.0")
    app_publisher = version_info.get("APP_PUBLISHER", "Posture Guardian")
    
    print("\n--- 3. Generating App Icons ---")
    run_cmd([sys.executable, "make_icon.py"], cwd=str(current_dir))
    
    for app_name in apps_to_build:
        print(f"\n--- Building {app_name} ---")
        spec_file = f"{app_name}.spec"
        iss_file = f"{app_name}.iss"
        
        print(f"--- 4. Building PyInstaller Bundle for {app_name} ---")
        run_cmd([sys.executable, "-m", "PyInstaller", "--noconfirm", spec_file], cwd=str(current_dir))
        
        print(f"--- 5. Building Inno Setup Installer for {app_name} ---")
        iscc_cmd = [
            iscc_path,
            f"/DAppName={app_name}",
            f"/DAppVersion={app_version}",
            f"/DAppPublisher={app_publisher}",
            iss_file
        ]
        run_cmd(iscc_cmd, cwd=str(current_dir))
        
        installer_path = project_root / "build" / "dist_installer" / f"{app_name}-Setup-{app_version}.exe"
        if installer_path.exists():
            size_mb = installer_path.stat().st_size / (1024 * 1024)
            print(f"Success! {app_name} installer built at:")
            print(f"  {installer_path}")
            print(f"  Size: {size_mb:.2f} MB")
        else:
            print(f"Warning: Installer file not found at expected path: {installer_path}")

    print("\n--- Done ---")

if __name__ == "__main__":
    main()
