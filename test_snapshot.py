import os,tempfile,subprocess
from pathlib import Path
from unittest.mock import patch
with tempfile.TemporaryDirectory(prefix="wam снимок ") as tmp:
    os.environ["XDG_DATA_HOME"]=tmp
    from core import register
    from snapshots import create,restore
    exe=Path("/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/cmd.exe")
    with patch("core.subprocess.check_output",return_value=tmp):
        f=register(dict(name="Тест",exe=str(exe),args="/c ver",runner="/usr/bin/wine",game=False))
        subprocess.run([f/"launch.sh"],check=True,timeout=120)
        prefix=f/"prefix"
        subprocess.run(["/usr/lib/x86_64-linux-gnu/wine/wineserver","-w"],env=dict(os.environ,WINEPREFIX=str(prefix)),timeout=60)
        snap=create(f)
        reg=prefix/"system.reg";original=reg.read_bytes()
        reg.write_text("changed")
        restore(f,snap)
        assert reg.read_bytes()==original and (prefix/"dosdevices/z:").is_symlink()
        (snap/"launch.sh").write_text("corrupt")
        try:restore(f,snap)
        except ValueError:pass
        else:raise AssertionError("corruption accepted")
print("Wine prefix restored, drive link preserved, corrupt snapshot refused")
