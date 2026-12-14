import datetime,json,shutil,sys
from pathlib import Path
from PyQt6.QtCore import QProcess
from PyQt6.QtWidgets import *
from diagnostics import readable,remember
from core import save,shortcuts
def snapshot(f):
    folder=f/"revisions"/datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True)
    for name in ("config.json","launch.sh"):shutil.copy2(f/name,folder/name)
    return folder
def restore(f,folder):
    for name in ("config.json","launch.sh"):shutil.copy2(folder/name,f/name)
    shortcuts(f,json.loads((f/"config.json").read_text()))
def diagnose(owner,f):
    initial=(f/"config.json").read_bytes()
    proc=QProcess(owner)
    owner.background.append(proc)
    owner.statusBar().showMessage("Проверка графики, файлов и журналов…")
    def finished(rc,status):
        owner.statusBar().clearMessage()
        try:
            if rc:raise RuntimeError(bytes(proc.readAllStandardError()).decode(errors="replace")[-2000:])
            r=json.loads(bytes(proc.readAllStandardOutput()))
            show(owner,f,initial,r)
        except Exception as e:QMessageBox.warning(owner,"Ошибка диагностики",str(e))
        finally:owner.background.remove(proc);proc.deleteLater()
    proc.finished.connect(finished)
    proc.start(sys.executable,[str(Path(__file__).with_name("diagnostics.py")),str(f)])
def show(owner,f,initial,r):
    d=QDialog(owner);d.resize(740,540);d.setWindowTitle("Автоматическая диагностика и исправление")
    layout=QVBoxLayout(d)
    summary="\n".join(r["проблемы"]) or "Проверенные правила не выявили известных проблем."
    layout.addWidget(QLabel(summary))
    text=QPlainTextEdit(readable(r));text.setReadOnly(True);layout.addWidget(text)
    def button(label,fn):
        b=QPushButton(label);layout.addWidget(b);b.clicked.connect(fn);return b
    def export():
        path,fmt=QFileDialog.getSaveFileName(d,"Экспорт отчёта","diagnostics","JSON (*.json);;TXT (*.txt)")
        if path:Path(path).write_text(json.dumps(r,ensure_ascii=False,indent=2) if fmt.startswith("JSON") else readable(r))
    def apply():
        if (f/"config.json").read_bytes()!=initial:
            QMessageBox.warning(d,"Конфигурация изменилась","Повторите диагностику.");return
        if QMessageBox.question(d,"Применить изменения?",str(r["изменения"]))!=QMessageBox.StandardButton.Yes:return
        rev=snapshot(f);c=json.loads(initial);c.update(r["изменения"])
        try:save(f,c)
        except Exception:restore(f,rev);raise
        d.accept()
        if QMessageBox.question(owner,"Проверка","Запустить приложение с новыми настройками?")==QMessageBox.StandardButton.Yes:
            owner.run(f)
    def rollback():
        rev=sorted((f/"revisions").glob("*"))
        if rev and QMessageBox.question(d,"Откат","Восстановить настройки и скрипт от "+rev[-1].name+"?")==QMessageBox.StandardButton.Yes:
            restore(f,rev[-1]);d.accept();owner.refresh()
    confirmed=[verb for verb,level in r["метаданные"].get("Зависимости",[]) if level=="confirmed"]
    if confirmed:
        from library_ui import components
        button("Установить недостающие компоненты",lambda:components(d,f,json.loads(initial),confirmed))
    button("Экспорт отчёта",export)
    button("Применить предложенные исправления",apply).setEnabled(bool(r["изменения"]))
    button("Откат последнего исправления",rollback).setEnabled(any((f/"revisions").glob("*")))
    if owner.results.get(f)==(0,initial):
        def verified():
            if QMessageBox.question(d,"Проверка","Приложение работало правильно? Сохранить параметры для этого файла?")==QMessageBox.StandardButton.Yes:
                remember(r["метаданные"].get("SHA256"),json.loads(initial));d.accept()
        button("Сохранить проверенный профиль",verified)
    d.exec()
