"""Non-destructive checks on the target KDE Xorg display."""
import subprocess,os,tempfile,shutil,json
from pathlib import Path
assert os.environ.get("DISPLAY")==":10"
home=Path.home()
real=home/".local/share/windows-app-manager/components"
with tempfile.TemporaryDirectory(prefix="wam-релиз-") as work:
    os.environ.update(XDG_DATA_HOME=work,XDG_CONFIG_HOME=work,WINEDEBUG="-all",WINEDLLOVERRIDES="mscoree,mshtml=")
    root=Path(work)
    (root/"Desktop").mkdir()
    (root/"user-dirs.dirs").write_text(f'XDG_DESKTOP_DIR="{root}/Desktop"\n')
    assert subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip()==str(root/"Desktop")
    from core import register,save,db,records
    from snapshots import create,restore
    from diagnostics import inspect,readable
    import catalog
    exe=root/"Редактор с пробелами.exe"
    shutil.copy("/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/cmd.exe",exe)
    c=dict(name="Тест",exe=str(exe),args="/c ver",runner="/usr/bin/wine",game=False)
    f=register(c)
    def launch(runner):
        c["runner"]=str(runner)
        save(f,c)
        subprocess.run([f/"launch.sh"],timeout=120,check=True)
        subprocess.run([Path(runner).parent/"wineserver" if str(runner)!="/usr/bin/wine" else "/usr/lib/x86_64-linux-gnu/wine/wineserver","-w"],env=dict(os.environ,WINEPREFIX=str(f/"prefix")),timeout=90,check=True)
    launch("/usr/bin/wine")
    backup=create(f)
    staging=next((real/"Wine").glob("*staging*/bin/wine"))
    launch(staging)
    restore(f,backup)
    assert json.loads((f/"config.json").read_text())["runner"]=="/usr/bin/wine"
    print("System Wine → Staging → restored",flush=True)
    c["runner"]="/usr/bin/wine"
    c["exe"]=str(root/"missing.exe")
    save(f,c)
    report=inspect(f)
    assert report["проблемы"] and "missing.exe" in readable(report)
    (root/"report.json").write_text(json.dumps(report))
    (root/"report.txt").write_text(readable(report))
    assert json.loads((root/"report.json").read_text())==report
    c["exe"]=str(exe)
    save(f,c)
    from PyQt6.QtWidgets import QApplication,QDialog,QInputDialog,QMessageBox
    from unittest.mock import patch
    from library_ui import remove
    app=QApplication([])
    with patch.object(QInputDialog,"getItem",return_value=("Убрать из библиотеки и сохранить файлы",True)),patch.object(QMessageBox,"exec",return_value=QMessageBox.StandardButton.Ok):
        remove(QDialog(),f)
    assert not list(records()) and exe.exists() and (f/"prefix/system.reg").exists()
    assert not list((root/"Desktop").glob("*.desktop"))
    print("Missing executable, diagnostic export, removal, preservation OK")
