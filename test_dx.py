import os,subprocess,tempfile
from pathlib import Path
assert os.environ["DISPLAY"]==":10"
with tempfile.TemporaryDirectory(prefix="wamdx-") as work:
    os.environ.update(XDG_CONFIG_HOME=work,XDG_DATA_HOME=work,WINEDEBUG="-all")
    root=Path(work)
    (root/"Desktop").mkdir()
    (root/"user-dirs.dirs").write_text(f'XDG_DESKTOP_DIR="{root}/Desktop"\n')
    assert subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip()==str(root/"Desktop")
    from core import register
    from workflow import modify
    from catalog import apply_graphics
    exe=root/"test.exe"
    subprocess.run(["x86_64-w64-mingw32-gcc","dxcheck.c","-o",exe,"-ld3d9"],check=True)
    import shutil
    src=Path("/tmp/wam14-dx/windows-app-manager/components/DXVK/dxvk-3.2.1")
    target=root/"windows-app-manager/components/DXVK"/src.name
    shutil.copytree(src,target)
    f=register(dict(name="D3D",exe=str(exe),args="",runner="/usr/bin/wine",game=True,env={"DXVK_LOG_LEVEL":"info"}))
    modify(f,["init"])
    subprocess.run(["/usr/lib/x86_64-linux-gnu/wine/wineserver","-w"],env=dict(os.environ,WINEPREFIX=str(f/"prefix")),timeout=60)
    apply_graphics(f,"DXVK",target)
    result=subprocess.run([f/"launch.sh"],timeout=90)
    log=(f/"logs/launch.log").read_text(errors="replace")
    print(log[-2500:])
    assert result.returncode==0 and "DXVK" in log and "RTX 3050" in log
