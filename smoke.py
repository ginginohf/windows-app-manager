import os,tempfile,shutil,subprocess
from pathlib import Path
from unittest.mock import patch
with tempfile.TemporaryDirectory(prefix="wam-тест ") as tmp:
    os.environ["XDG_DATA_HOME"]=tmp
    os.environ["WINEDEBUG"]="-all"
    from core import register
    from maintenance import backup
    exe=Path("/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/cmd.exe")
    with patch("core.subprocess.check_output",return_value=tmp):
        f=register(dict(name="Проверка Wine",exe=str(exe),args="/c ver",runner="/usr/bin/wine",game=False))
    subprocess.run([f/"launch.sh"],check=True,timeout=120)
    print((f/"logs/launch.log").read_text(errors="replace")[-500:])
    subprocess.run(["/usr/lib/x86_64-linux-gnu/wine/wineserver","-w"],env=dict(os.environ,WINEPREFIX=str(f/"prefix")),timeout=60)
    assert (f/"prefix/system.reg").is_file()
