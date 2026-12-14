import json,sys
from pathlib import Path
from PyQt6.QtCore import QProcess
from PyQt6.QtWidgets import QDialog,QVBoxLayout,QListWidget,QPushButton,QMessageBox
from core import DATA
def manager(parent,f):
    d=QDialog(parent);d.setWindowTitle("Снимки окружения")
    box=QVBoxLayout(d);items=QListWidget();box.addWidget(items)
    base=DATA/"snapshots"/f.name
    def refresh():
        items.clear()
        items.addItems(sorted((p.name for p in base.glob("[0-9]*") if (p/"manifest.json").is_file()),reverse=True))
    def selected():
        return base/items.currentItem().text() if items.currentItem() else None
    def contents():
        p=selected()
        if p:QMessageBox.information(d,"Состав", "\n".join(json.loads((p/"manifest.json").read_text()).keys())[:20000])
    def run(restore):
        p=selected()
        if restore and (not p or QMessageBox.question(d,"Восстановление","Заменить текущий префикс, настройки и скрипт выбранным снимком?")!=QMessageBox.StandardButton.Yes):return
        job=QProcess(d)
        args=[str(Path(__file__).with_name("snapshots.py")),str(f)]
        if restore:args.append(str(p))
        d.setEnabled(False)
        def done(rc,status):
            d.setEnabled(True);refresh()
            if rc:QMessageBox.warning(d,"Ошибка",bytes(job.readAllStandardError()).decode(errors="replace")[-1500:])
            job.deleteLater()
        job.finished.connect(done);job.start(sys.executable,args)
    def discard():
        import subprocess
        src=selected()
        if not src or src.is_symlink():return
        if QMessageBox.question(d,"Снимок","Переместить в корзину "+src.name+"?")==QMessageBox.StandardButton.Yes:
            subprocess.run(["gio","trash","--",src],check=True)
            refresh()
    for title,fn in [("Удалить снимок",discard),("Создать снимок",lambda:run(False)),("Состав снимка",contents),("Восстановить",lambda:run(True))]:
        b=QPushButton(title);box.addWidget(b);b.clicked.connect(fn)
    refresh();d.exec()
