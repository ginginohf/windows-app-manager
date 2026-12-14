import os,tempfile,shutil,json
from pathlib import Path
from unittest.mock import patch
tmp=tempfile.TemporaryDirectory()
os.environ["XDG_DATA_HOME"]=tmp.name
from core import register,save
from diagnostics import inspect,remember
from repair import snapshot,restore
from graphics import machine
import subprocess
exe=Path("/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/cmd.exe")
with patch("core.subprocess.check_output",return_value=tmp.name):
    f=register(dict(name="Тест",exe=str(exe),args="",runner="missing-wine-for-test",game=False))
    r=inspect(f)
    assert r["метаданные"]["DLL"] and machine(exe)=="x64"
    assert r["изменения"]["runner"]==shutil.which("wine")
    rev=snapshot(f);before=(f/"launch.sh").read_bytes()
    c=json.loads((f/"config.json").read_text());c.update(r["изменения"]);save(f,c)
    remember(r["метаданные"]["SHA256"],c);restore(f,rev)
    assert before==(f/"launch.sh").read_bytes()
    msi=Path(tmp.name)/"Пакет.msi"
    subprocess.run(["msibuild",msi,"-s","Test","Local","Intel;1033"],check=True)
    c["exe"]=str(msi);save(f,c);assert "Intel" in inspect(f)["метаданные"]["MSI"]
print("PE import table, architecture, repair, rollback, profile, MSI summary: OK")
