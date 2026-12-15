import os,tempfile,shutil,sys
from pathlib import Path
assert os.environ.get("DISPLAY")==":10"
with tempfile.TemporaryDirectory(prefix="wam-wizard-") as work:
    os.environ.update(XDG_DATA_HOME=work,XDG_CONFIG_HOME=work,WINEDEBUG="-all")
    from gui import *
    root=Path(work)
    (root/"Desktop").mkdir()
    (root/"user-dirs.dirs").write_text(f'XDG_DESKTOP_DIR="{root}/Desktop"\n')
    assert subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip()==str(root/"Desktop")
    exe=root/"Редактор для теста.exe"
    shutil.copy("/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/notepad.exe",exe)
    app=QApplication([])
    w=Window()
    w.show()
    def drive():
        d=app.activeModalWidget()
        if isinstance(d,QMessageBox):
            if d.windowTitle()=="Первый запуск":
                d.done(QMessageBox.StandardButton.No)
                app.exit(0)
            else:
                print(d.text());app.exit(2)
        elif d and d.windowTitle()=="Расположение диска C":
            next(b for b in d.findChildren(QPushButton) if b.text()=="Создать здесь").click()
        elif d and d.windowTitle()=="Настройка приложения":
            d.accept()
    timer=QTimer()
    timer.timeout.connect(drive);timer.start(150)
    QTimer.singleShot(110000,lambda:app.exit(3))
    QTimer.singleShot(50,lambda:w.add(str(exe)))
    assert app.exec()==0
    f,c=next(records())
    assert (f/"prefix/system.reg").exists() and (f/"icon.png").exists()
    assert c["arch"]=="x64" and c["sha256"]
    assert (root/"Desktop"/("wam-"+f.name+".desktop")).is_file()
    print("Qt portable wizard: analysis, icon, prefix, shortcut, declined launch OK")
