import os,subprocess,tempfile
from pathlib import Path
assert os.environ["DISPLAY"]==":10"
with tempfile.TemporaryDirectory() as work:
    os.environ.update(XDG_DATA_HOME=work,XDG_CONFIG_HOME=work,WINEDEBUG="-all")
    root=Path(work)
    (root/"Desktop").mkdir()
    (root/"user-dirs.dirs").write_text(f'XDG_DESKTOP_DIR="{root}/Desktop"\n')
    assert subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip()==str(root/"Desktop")
    from core import register
    from workflow import modify
    from snapshots import create,restore
    exe=Path("/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/cmd.exe")
    f=register(dict(name="Offline",exe=str(exe),args="/c ver",runner="/usr/bin/wine",game=False,sandbox=True))
    modify(f,["init"])
    env=dict(os.environ,WINEPREFIX=str(f/"prefix"))
    def flush():
        subprocess.run(["/usr/lib/x86_64-linux-gnu/wine/wineserver","-w"],env=env,timeout=60)
    flush()
    result=subprocess.run([f/"launch.sh"],timeout=90)
    print((f/"logs/launch.log").read_text(errors="replace")[-500:],flush=True)
    assert result.returncode==0
    flush()
    modify(f,["win10"])
    flush()
    print((f/"logs/components.log").read_text(errors="replace")[-500:])
