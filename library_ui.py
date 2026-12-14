import os,shutil,json,subprocess,signal
from pathlib import Path
from PyQt6.QtWidgets import *
from PyQt6.QtCore import QTimer
from core import save,db,DATA,shortcuts
from operations import task
from desktop_compat import WPF_LABEL
from compatibility_profiles import encode_profile,decode_profile,match_profile

def identity(c):
    return {key:c.get(key) or "unknown" for key in ("name","version","developer","arch","sha256")}

def components(parent,f,c,confirmed=()):
    options=["vcrun2022","directplay","d3dx9_43","dotnet48","corefonts","arial","times","win10","wpf_desktop","quartz","lavfilters","dxvk","vkd3d"]
    d=QDialog(parent)
    d.setWindowTitle("Установка компонентов")
    box=QVBoxLayout(d)
    log=Path(c["prefix"])/"winetricks.log"
    installed=log.read_text(errors="replace").splitlines() if log.is_file() else []
    box.addWidget(QLabel("Winetricks может загрузить файлы из интернета.\nПеред изменением существующего префикса будет создан снимок."))
    checks={}
    for name in options:
        suffix=" · установлен" if name in installed else ""
        if name in confirmed:suffix=" · по журналу"
        elif name in c.get("possible",[]) and name not in installed:suffix=" · рекомендуется"
        checks[name]=QCheckBox((WPF_LABEL if name=="wpf_desktop" else name)+suffix)
        checks[name].setChecked(name in confirmed)
        box.addWidget(checks[name])
    b=QPushButton("Установить выбранное")
    b.clicked.connect(d.accept);box.addWidget(b)
    if d.exec():
        verbs=[k for k,v in checks.items() if v.isChecked()]
        if verbs:task(parent,"Установка через Winetricks",["modify",f,*verbs],lambda _:QMessageBox.information(parent,"Компоненты","Установлено: "+", ".join(verbs)))

def profile(parent,f,c,write):
    if c.get("arch") not in ("x86","x64","arm64") or not c.get("sha256"):
        QMessageBox.information(parent,"Профиль","Требуется проанализированный EXE.")
        return
    if write:
        path=QFileDialog.getSaveFileName(parent,"Экспорт","profile.json","JSON (*.json)")[0]
        if path:
            chosen=c.get("graphics","auto")
            log=Path(c["prefix"])/"winetricks.log"
            deps=log.read_text().splitlines() if log.exists() else []
            Path(path).write_text(encode_profile(identity(c),dict(graphics=chosen,dependencies=sorted(set(deps)&{"vcrun2022","directplay","d3dx9_43"}))))
    else:
        path=QFileDialog.getOpenFileName(parent,"Импорт","","JSON (*.json)")[0]
        if not path:return
        with open(path,"rb") as stream:data=decode_profile(stream.read(65537).decode())
        match=match_profile(data,identity(c))
        if match=="none":raise ValueError("Профиль относится к другой программе")
        settings=data["settings"]
        if QMessageBox.question(parent,"Совпадение: "+match,"Применить профиль? "+str(settings))==QMessageBox.StandardButton.Yes:
            c["graphics"]=settings.get("graphics","auto")
            save(f,c)
            if settings.get("dependencies"):components(parent,f,c,settings["dependencies"])

def viewer(parent,path):
    d=QDialog(parent);d.resize(750,500);d.setWindowTitle(path.name)
    box=QVBoxLayout(d)
    text=QPlainTextEdit()
    box.addWidget(text)
    if path.exists():
        with path.open("rb") as stream:
            stream.seek(max(0,path.stat().st_size-128000))
            text.setPlainText(stream.read().decode(errors="replace"))
    text.setReadOnly(path.name!="launch.sh")
    if not text.isReadOnly():
        b=QPushButton("Сохранить скрипт")
        def update():
            content=text.toPlainText()
            subprocess.run(["/bin/sh","-n"],input=content,text=True,check=True)
            if QMessageBox.question(d,"Сохранить?","Изменённый скрипт будет выполняться с правами вашего пользователя.")==QMessageBox.StandardButton.Yes:
                path.write_text(content);d.accept()
        b.clicked.connect(update);box.addWidget(b)
    b=QPushButton("Экспорт")
    def export():
        target=QFileDialog.getSaveFileName(d,"Экспорт",path.name)[0]
        if target:Path(target).write_text(text.toPlainText())
    b.clicked.connect(export);box.addWidget(b)
    d.exec()

def remove(parent,f):
    options=["Только ярлыки","Убрать из библиотеки и сохранить файлы","Переместить управляемую папку и ярлыки в корзину"]
    choice,ok=QInputDialog.getItem(parent,"Удаление","Что убрать?",options,0,False)
    if not ok:return
    desktop=Path(subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip())
    paths=[base/("wam-"+f.name+".desktop") for base in (desktop,DATA.parent/"applications")]
    if choice!=options[0]:
        import processes
        if processes.members(f):raise ValueError("Сначала закройте приложение")
    if choice==options[2]:
        from snapshots import check
        check(f)
        if f.is_symlink() or len(f.name)!=32 or any(ch not in "0123456789abcdef" for ch in f.name):raise ValueError("Неизвестный каталог")
        paths.append(f)
    message=QMessageBox(parent)
    message.setWindowTitle("Подтверждение удаления")
    message.setText("В корзину будут перемещены существующие объекты:\n"+"\n".join(map(str,paths)))
    size=sum(p.stat().st_size for root in paths for p in ([root] if root!=f else root.rglob("*")) if not p.is_symlink() and p.is_file())
    message.setInformativeText(f"Объём файлов {size/1048576:.1f} МиБ. Если корзина недоступна, файлы сохранятся рядом в .wam-removed.")
    message.setDetailedText("\n".join(str(p) for root in paths for p in ([root] if root!=f else root.rglob("*"))))
    message.setStandardButtons(QMessageBox.StandardButton.Cancel|QMessageBox.StandardButton.Ok)
    if message.exec()!=QMessageBox.StandardButton.Ok:return
    import tempfile
    archived=[]
    try:
        for path in paths:
            if not (path.exists() or path.is_symlink()):continue
            base=path.parent/".wam-removed"
            if base.is_symlink():raise ValueError("Недопустимый каталог восстановления")
            base.mkdir(mode=0o700,exist_ok=True)
            dest=Path(tempfile.mkdtemp(dir=base))/path.name
            path.rename(dest)
            archived.append((path,dest))
        if choice!=options[0]:
            with db:db.execute("delete from apps where id=?",(f.name,))
    except Exception:
        for path,dest in reversed(archived):dest.rename(path)
        raise
    for original,dest in archived:
        result=subprocess.run(["gio","trash","--",dest],capture_output=True)
        if result.returncode:
            print("Сохранено в",dest)
        else:
            try:dest.parent.rmdir()
            except OSError:pass
    parent.accept()


def catalog_dialog(owner):
    import catalog
    d=QDialog(owner);d.setWindowTitle("Wine, Proton и графика");d.resize(680,420)
    layout=QVBoxLayout(d)
    items=QListWidget();layout.addWidget(items)
    def refresh():
        items.clear();items.addItems(list(catalog.available()))
    refresh()
    kind=QComboBox();kind.addItems(list(catalog.sources));layout.addWidget(kind)
    button=QPushButton("Получить список версий с GitHub")
    def fetch():
        selected=kind.currentText()
        def choose(names):
            if not names:raise ValueError("Нет релизов с опубликованной SHA-256")
            name,ok=QInputDialog.getItem(d,"Загрузить и проверить",selected,names,0,False)
            if ok:task(d,"Загрузка и проверка SHA-256",["install",selected,name],lambda _:refresh())
        task(d,"Загрузка списка релизов",["releases",selected],choose)
    button.clicked.connect(fetch);layout.addWidget(button)
    remove_version=QPushButton("Удалить неиспользуемую версию")
    def discard():
        if not items.currentItem():return
        root=catalog.unused(items.currentItem().text())
        if QMessageBox.question(d,"Версии","Переместить в корзину "+str(root)+"?")==QMessageBox.StandardButton.Yes:
            subprocess.run(["gio","trash","--",root],check=True)
            refresh()
    remove_version.clicked.connect(discard)
    layout.addWidget(remove_version)
    d.exec()

def select_component(parent,f,c):
    import catalog
    choices=catalog.available()
    path,ok=QInputDialog.getItem(parent,"Окружение","Установленная версия",list(choices),0,False)
    if not ok:return
    kind=choices[path]
    if kind=="proton" and not shutil.which("umu-run"):raise ValueError("Для Proton требуется umu-run")
    if QMessageBox.question(parent,"Смена версии","Создать снимок и применить "+path+"?")==QMessageBox.StandardButton.Yes:
        if kind in ("wine","proton"):
            def done(_):
                if kind=="wine":c.update(runner=path,proton="")
                else:c.update(proton=path,graphics="auto")
                save(f,c);parent.accept()
            task(parent,"Снимок перед сменой версии",["snapshot",f],done)
        else:task(parent,"Установка графических библиотек",["graphics",f,kind,path],lambda _:parent.accept())
