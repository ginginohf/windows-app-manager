"""Integration with Wine's own Windows tools on a disposable X11 prefix."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(prefix="wam-wine-") as work:
    os.environ.update(XDG_DATA_HOME=work,XDG_CONFIG_HOME=work,QT_QPA_PLATFORM="offscreen",
                      WINEDEBUG="-all",WINEDLLOVERRIDES="mscoree,mshtml=")
    root=Path(work)
    (root/"Desktop").mkdir()
    (root/"user-dirs.dirs").write_text(f'XDG_DESKTOP_DIR="{root}/Desktop"\n')
    assert subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip()==str(root/"Desktop")
    from core import register,records
    from gui import QApplication,Window,QTimer,QInputDialog,QMessageBox
    app=QApplication([])
    w=Window()
    source=root/"Setup.exe"
    shutil.copy("/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/cmd.exe",source)
    f=register(dict(name="Demo",runner="/usr/bin/wine",game=True,exe=str(source),
                    installer=True,args=r"/c 'copy C:\windows\system32\hostname.exe C:\Launcher.exe && exit /b 7'"))
    target=f/"prefix/drive_c/Launcher.exe"
    seen=[]
    def answer():
        dialog=app.activeModalWidget()
        if isinstance(dialog,QInputDialog):
            assert "ошибкой" in dialog.labelText(), dialog.labelText()
            assert target.is_file()
            dialog.setTextValue(str(target))
            seen.append(True)
            dialog.accept()
        elif isinstance(dialog,QMessageBox):
            print(dialog.text(),flush=True)
            app.exit(2)
        elif seen and not dict(records())[f]["installer"]:
            app.exit(0)
    def fail(*args):
        sys.__excepthook__(*args)
        app.exit(4)
    sys.excepthook=fail
    timer=QTimer()
    timer.timeout.connect(answer)
    timer.start(100)
    QTimer.singleShot(100000,lambda:app.exit(3))
    QTimer.singleShot(0,lambda:w.run(f,confirmed=True))
    result=app.exec()
    assert result==0,(result,(f/"logs/launch.log").read_text(errors="replace")[-300:])
    assert seen and dict(records())[f]["exe"]==str(target)
    source.unlink()
    subprocess.run([f/"launch.sh"],check=True,timeout=60)
    print("Wine EXE installed, nonzero installer exit handled, saved launcher runs after installer removal")
