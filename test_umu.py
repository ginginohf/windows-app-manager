import os,subprocess,tempfile,shutil
from pathlib import Path
assert os.environ.get("DISPLAY")==":10"
with tempfile.TemporaryDirectory(prefix="wam-ge-") as work:
    os.environ.update(XDG_CONFIG_HOME=work,XDG_DATA_HOME=work)
    root=Path(work)
    (root/"Desktop").mkdir()
    (root/"user-dirs.dirs").write_text(f'XDG_DESKTOP_DIR="{root}/Desktop"\n')
    assert subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip()==str(root/"Desktop")
    from core import register
    exe=root/"test.exe"
    subprocess.run(["x86_64-w64-mingw32-gcc","dxcheck.c","-o",exe,"-ld3d9"],check=True)
    proton=next((Path.home()/".local/share/windows-app-manager/components/GE-Proton").glob("GE-Proton*-x86_64"))
    f=register(dict(name="GE test",exe=str(exe),args="",runner="/usr/bin/wine",game=True,proton=str(proton)))
    result=subprocess.run([f/"launch.sh"],timeout=180)
    print((f/"logs/launch.log").read_text(errors="replace")[-900:])
    log="".join(p.read_text(errors="replace") for p in (f/"logs").glob("steam-*.log"))
    assert result.returncode==0 and "DXVK:" in log and "Present mode" in log and "RTX 3050" in log
    print("GE-Proton and UMU through launch.sh: DXVK hardware presentation passed")
