import appearance
from location_dialog import choose_location
from desktop_compat import MISA_FILES, WPF_LABEL
import sys
import processes
from operations import task
from library_ui import catalog_dialog,select_component,components,profile,viewer,remove
from PyQt6.QtCore import QSize
from maintenance import report
from repair import diagnose
from snapshot_ui import manager as snapshot_manager
from PyQt6.QtWidgets import *
from PyQt6.QtCore import Qt,QTimer,QProcess
from PyQt6.QtGui import QIcon
from core import *

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Windows App Manager")
        self.resize(960,600)
        self.setAcceptDrops(True)
        self.jobs={}
        for folder,config in records():
            try:protect_legacy(folder,config)
            except (OSError,ValueError,KeyError) as error:
                self.statusBar().showMessage(str(error))
        self.results={}
        self.background=[]
        base=QWidget()
        self.setCentralWidget(base)
        layout=QHBoxLayout(base)
        self.nav=QListWidget()
        self.nav.setObjectName("navigation")
        self.nav.setFixedWidth(185)
        self.nav.addItems(["Моя библиотека","Игры","Запущенные","Добавить приложение","Диагностика","Настройки","Wine и Proton"])
        layout.addWidget(self.nav)
        col=QVBoxLayout()
        layout.addLayout(col,1)
        self.title=QLabel("Моя библиотека")
        self.title.setStyleSheet("font-size:24px;font-weight:600;padding:12px")
        col.addWidget(self.title)
        self.search=QLineEdit(placeholderText="Найти приложение")
        col.addWidget(self.search)
        self.items=QListWidget()
        self.items.setIconSize(QSize(48,48))
        self.items.setSpacing(6)
        self.items.setSortingEnabled(True)
        self.nav.setMinimumWidth(210)
        self.nav.setStyleSheet("QListWidget::item {padding: 10px 6px;}")
        col.addWidget(self.items)
        row=QHBoxLayout()
        col.addLayout(row)
        for label,action in [("Добавить",self.add),("Запустить",self.launch),("Карточка",self.card),("Список / плитки",self.view)]:
            b=QPushButton(label)
            b.clicked.connect(action)
            row.addWidget(b)
        self.nav.currentRowChanged.connect(self.section)
        self.search.textChanged.connect(self.refresh)
        self.items.itemDoubleClicked.connect(self.card)
        self.nav.setCurrentRow(0)
        self.library_version=db.execute("pragma data_version").fetchone()
        self.live=QTimer(self)
        self.live.timeout.connect(self.update_running)
        self.live.start(4000)
    def update_running(self):
        version=db.execute("pragma data_version").fetchone()
        if self.nav.currentRow()!=2 and version==self.library_version:return
        self.library_version=version
        current=self.selected()
        self.refresh()
        for i in range(self.items.count()):
            if current and self.items.item(i).data(Qt.ItemDataRole.UserRole)==str(current):
                self.items.setCurrentRow(i)
                break
    def section(self,i):
        if i==3:self.add()
        if i==6:catalog_dialog(self)
        if i==4:
            tools=["wine","winetricks","umu-run","gamemoderun","mangohud","vulkaninfo"]
            QMessageBox.information(self,"Диагностика","\n".join(k+" — "+(shutil.which(k) or "не найден") for k in tools))
        if i==5:appearance.settings(self)
        if i>=3:self.nav.setCurrentRow(0);return
        self.title.setText(self.nav.item(i).text())
        self.refresh()
    def refresh(self,*args):
        self.items.clear()
        for f,c in records():
            if self.search.text().casefold() not in c["name"].casefold():continue
            if self.nav.currentRow()==1 and not c["game"]:continue
            if self.nav.currentRow()==2 and f not in self.jobs and not processes.members(f):continue
            item=QListWidgetItem(QIcon(c["icon"]) if c.get("icon") else QIcon.fromTheme("applications-games" if c["game"] else "application-x-executable"),c["name"])
            item.setData(Qt.ItemDataRole.UserRole,str(f))
            self.items.addItem(item)
    def view(self):
        v=QListView.ViewMode
        self.items.setViewMode(v.IconMode if self.items.viewMode()==v.ListMode else v.ListMode)
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls():e.acceptProposedAction()
    def dropEvent(self,e):
        for u in e.mimeData().urls():
            if u.isLocalFile():self.add(u.toLocalFile())
    def add(self,path=None):
        if not isinstance(path,str) or Path(path).is_dir():
            path=QFileDialog.getOpenFileName(self,"Выберите программу или установщик",path if isinstance(path,str) else "", "Приложения (*.exe *.EXE *.msi *.MSI *.sh *.desktop);;Все файлы (*)")[0]
        if not path:return
        exe=Path(path).absolute()
        if not exe.is_file():return
        if exe.suffix.lower() not in (".exe",".msi",".sh",".desktop"):raise ValueError("Выберите EXE, MSI, SH или Desktop")
        task(self,"Анализ файла",["analyse",exe],lambda info:self.plan(exe,info))
    def plan(self,exe,info):
        c=dict(info,exe=str(exe),args="",runner=shutil.which("wine") or "wine",game=False)
        if info.get("sha256") in MISA_FILES and shutil.which("bwrap"):
            c["sandbox"]=True
        if info.get("arch") and exe.suffix.lower()==".exe":
            from catalog import available
            names={lib.lower() for lib in info.get("imports",[])}
            if names.intersection({"d3d9.dll","d3d11.dll","d3d12.dll","vulkan-1.dll"}):
                c["game"]=True
            if "d3d12.dll" in names and shutil.which("umu-run"):
                options=[p for p,t in available().items() if t=="proton" and "GE-Proton" in p]
                if options:c["proton"]=options[-1]
        row=db.execute("select settings from profiles where sha=?",(info["sha256"],)).fetchone()
        if row:
            saved=json.loads(row[0])
            if QMessageBox.question(self,"Проверенная конфигурация","Применить ранее сохранённые настройки этого файла?")==QMessageBox.StandardButton.Yes:
                c.update({k:v for k,v in saved.items() if k in ("runner","graphics","fps","game","hud","gamemode","proton")})
        if not self.edit(c):return
        if c.get("exe")!=str(exe):
            self.add(c["exe"])
            return
        if c.get("prefix") and (c.get("sandbox") or c.get("selected_dependencies")):
            raise ValueError("Для изоляции и автоматической установки нужен новый префикс. Оставьте поле пустым.")
        if c.get("sandbox") and not shutil.which("bwrap"):raise ValueError("Установите bubblewrap")
        location=None
        app_id=uuid.uuid4().hex
        if exe.suffix.lower() in (".exe",".msi"):
            if c.get("prefix"):
                drive=Path(c["prefix"])/"drive_c"
                if not drive.is_dir():
                    raise ValueError("Укажите готовый префикс с drive_c или оставьте поле пустым для выбора новой папки.")
                if QMessageBox.question(self,"Расположение диска C",
                        "Использовать существующий диск C?\n"+str(drive)+"\nПрограмма сможет изменить это окружение.",
                        QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.Cancel,
                        QMessageBox.StandardButton.Cancel)!=QMessageBox.StandardButton.Yes:return
            else:
                default=Path(pref("library",str(DATA/"apps")))
                if not default.is_dir():default=DATA/"apps"
                location=choose_location(self,default,app_id)
                if location is None:return
        f=register(c,root=location,app_id=app_id)
        self.nav.setCurrentRow(0)
        self.search.clear()
        self.refresh()
        def ready(_):
            if c.get("sandbox"):
                access="Сеть разрешена." if c.get("network") else "Сеть отключена."
                access+=" Домашняя папка доступна." if c.get("share_home") else "Домашняя папка ограничена."
            else:
                access="Wine имеет доступ к файлам пользователя."
            prompt="Запустить установщик? После установки выберите EXE программы. " if pending(c) else "Запустить выбранный файл? "
            if QMessageBox.question(self,"Первый запуск",prompt+access)==QMessageBox.StandardButton.Yes:self.run(f,confirmed=True)
        def prepared(_):
            mode=c.get("graphics","auto")
            if mode not in ("dxvk","vkd3d"):return ready(None)
            from catalog import available
            kind="DXVK" if mode=="dxvk" else "VKD3D-Proton"
            def apply_version(_):
                choices=[p for p,t in available().items() if t==kind]
                if not choices:raise ValueError("Компонент не установлен")
                path,ok=QInputDialog.getItem(self,"Версия",kind,choices,0,False)
                if ok:task(self,"Подготовка графики",["graphics",f,kind,path],ready)
            if kind in available().values():return apply_version(None)
            if QMessageBox.question(self,"Загрузка","Получить доступные версии "+kind+" с GitHub?")!=QMessageBox.StandardButton.Yes:return
            def choose(names):
                if not names:raise ValueError("Нет проверяемой версии")
                name,ok=QInputDialog.getItem(self,"Скачать компонент",kind,names,0,False)
                if ok:task(self,"Проверка SHA-256 и установка",["install",kind,name],apply_version)
            task(self,"Список версий",["releases",kind],choose)
        def initialized(_):
            verbs=c.get("selected_dependencies",[])
            if verbs:task(self,"Подготовка компонентов",["modify",f,*verbs],prepared)
            else:prepared(None)
        def prepare(success):
            if success:
                c["icon"]=str(f/"icon.png")
                save(f,c)
                self.refresh()
            if not c.get("proton") and Path(c["prefix"])==f/"prefix" and exe.suffix.lower() in (".exe",".msi"):
                task(self,"Создание Wine-префикса",["modify",f,"init"],initialized)
            else:ready(None)
        if exe.suffix.lower() in (".exe",".dll"):task(self,"Извлечение значка",["icon",exe,f/"icon.png"],prepare)
        else:prepare(False)
    def edit(self,c):
        d=QDialog(self)
        d.setWindowTitle("Настройка приложения")
        wrap=QVBoxLayout(d)
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        content=QWidget()
        scroll.setWidget(content)
        wrap.addWidget(scroll)
        form=QFormLayout(content)
        d.resize(710,680)
        details=QLabel(" · ".join(filter(None,[c.get("developer"),c.get("version"),c.get("arch")]))+"\nSHA-256 "+c.get("sha256","—")+"\nВозможные зависимости: "+(", ".join(c.get("possible",[])) or "нет данных"))
        details.setTextFormat(Qt.TextFormat.PlainText)
        details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(details)
        planned={}
        if "prefix" not in c:
            if c.get("sha256") in MISA_FILES:
                notice=QLabel("Миса • профиль 2026.10.9.1. OK подтверждает подготовку отмеченных компонентов. "
                              "Для входа нужна сеть. Разрешите её ниже, если доверяете программе.")
                notice.setWordWrap(True)
                form.addRow(notice)
            for dep in c.get("possible",[]):
                label=WPF_LABEL if dep=="wpf_desktop" else "Установить "+dep+" через Winetricks (возможна загрузка)"
                planned[dep]=QCheckBox(label)
                if c.get("sha256") in MISA_FILES and not c.get("proton"):
                    planned[dep].setChecked(True)
                form.addRow(planned[dep])
        mode=QComboBox()
        mode.addItems(["auto","wined3d","dxvk","vkd3d"])
        mode.setCurrentText(c.get("graphics","auto"))
        form.addRow("Графика",mode)
        fields={}
        for k,label in [("name","Название"),("exe","Программа"),("runner","Wine"),("proton","Proton через UMU"),("args","Аргументы"),("prefix","Wine-префикс"),("fps","Лимит FPS для DXVK")]:
            fields[k]=QLineEdit(str(c.get(k,"")))
            form.addRow(label,fields[k])
        fields["prefix"].setPlaceholderText("Оставьте пустым, чтобы выбрать папку диска C на следующем шаге")
        isolation=QGroupBox("Ограничить доступ через Bubblewrap (X11)")
        isolation.setCheckable(True)
        isolation.setChecked(c.get("sandbox",False))
        panel=QVBoxLayout(isolation)
        network=QCheckBox("Разрешить сеть")
        network.setChecked(c.get("network",False))
        home=QCheckBox("Разрешить домашнюю папку")
        home.setChecked(c.get("share_home",False))
        folders=QPlainTextEdit(c.get("folders",""))
        folders.setMaximumHeight(55)
        folders.setPlaceholderText("Разрешённые папки для записи, по одной в строке")
        for field in [network,home,folders]:panel.addWidget(field)
        form.addRow(isolation)
        checks={}
        for k,label in [("installer","Установщик"),("game","Игра"),("gamemode","GameMode"),("hud","MangoHud")]:
            if k=="installer":
                label="Установщик — после установки выбрать EXE для запуска"
            b=QCheckBox(label)
            if k=="installer" and Path(c["exe"]).suffix.lower()==".msi":
                b.setEnabled(False)
                c[k]=True
            b.setChecked(c.get(k,False))
            if k in ("hud","gamemode"):b.setEnabled(bool(shutil.which("mangohud" if k=="hud" else "gamemoderun")))
            form.addRow(b)
            checks[k]=b
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        wrap.addWidget(buttons)
        buttons.accepted.connect(d.accept)
        buttons.rejected.connect(d.reject)
        if not d.exec():return False
        for k,w in fields.items():
            val=w.text()
            if k=="prefix" and not val:continue
            c[k]=val
        c.update({k:w.isChecked() for k,w in checks.items()})
        c["selected_dependencies"]=[name for name,box in planned.items() if box.isChecked()]
        c.update(sandbox=isolation.isChecked(),network=network.isChecked(),share_home=home.isChecked(),folders=folders.toPlainText())
        c["graphics"]=mode.currentText()
        if any(ch in c["name"] for ch in "\n\r") or not c["name"].strip():raise ValueError("Нужно название")
        if not Path(c["exe"]).is_absolute():raise ValueError("Укажите полный путь к программе")
        if not Path(c["exe"]).is_file():raise ValueError("Файл отсутствует")
        if c.get("proton") and c.get("sandbox"):raise ValueError("Изоляция Bubblewrap доступна только для Wine")
        if c.get("proton") and c.get("selected_dependencies"):raise ValueError("Дополнительные библиотеки через Winetricks доступны в режиме Wine")
        if c.get("proton") and not shutil.which("umu-run"):raise ValueError("Требуется umu-run")
        if c.get("prefix") and not Path(c["prefix"]).is_absolute():raise ValueError("Нужен абсолютный путь к префиксу")
        shlex.split(c["args"])
        return True
    def selected(self):
        item=self.items.currentItem()
        return Path(item.data(Qt.ItemDataRole.UserRole)) if item else None
    def launch(self):
        f=self.selected()
        if f:self.run(f)
    def resume(self,ident):
        for folder,c in records():
            if folder.name==ident and pending(c):
                self.run(folder)
                return
        QMessageBox.information(self,"Запуск","Запись изменилась. Выберите приложение в библиотеке.")

    def resolve_target(self,f,launch=False,failed=False):
        from targets import drive
        cfg=json.loads((f/"config.json").read_text())
        def current():
            if f in self.jobs or processes.members(f) or json.loads((f/"config.json").read_text())!=cfg:
                raise ValueError("Приложение запущено или настройки изменились. Повторите выбор после закрытия.")
        def choose(paths):
            current()
            manual="Выбрать другой EXE на диске…"
            retry="Запустить установщик…"
            options=paths+[manual]
            if pending(cfg) and Path(cfg["exe"]).is_file():options.append(retry)
            title="Установка завершилась с ошибкой. " if failed else ""
            selection,ok=QInputDialog.getItem(self,"Выбор программы",title+
                "Выберите установленный лаунчер или игру. Отмена сохранит текущие настройки.",
                options,0,False)
            if not ok:return
            if selection==retry:
                if QMessageBox.question(self,"Установка",
                        "Запустить установщик? Он может изменить уже установленную программу.\n"+cfg["exe"],
                        QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.Cancel,
                        QMessageBox.StandardButton.Cancel)==QMessageBox.StandardButton.Yes:
                    current()
                    self.run(f,confirmed=True)
                return
            if selection==manual:
                selection=QFileDialog.getOpenFileName(self,"Выберите программу",str(drive(cfg)),"Windows (*.exe *.EXE)")[0]
            if not selection:return
            exe=Path(selection)
            if not exe.is_file() or exe.suffix.lower()!=".exe":
                raise ValueError("Файл EXE недоступен")
            if pending(cfg) and exe.resolve()==Path(cfg["exe"]).resolve():
                raise ValueError("Выбран исходный установщик. Укажите установленный EXE.")
            def finish(info):
                current()
                if info.get("arch") not in ("x86","x64","ARM64") or (pending(cfg) and cfg.get("sha256") and cfg["sha256"]==info["sha256"]):
                    raise ValueError("Выберите Windows-программу, отличную от установщика.")
                if info.get("installer") and QMessageBox.question(self,"Проверка EXE",
                        "Этот файл похож на установщик. Использовать его как обычную программу?",
                        QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.Cancel,
                        QMessageBox.StandardButton.Cancel)!=QMessageBox.StandardButton.Yes:return
                def complete(found):
                    current()
                    backup=f/"logs"/("before-target-"+uuid.uuid4().hex)
                    backup.mkdir(mode=0o700)
                    for name in ("config.json","launch.sh","icon.png"):
                        if (f/name).is_file():shutil.copy2(f/name,backup/name)
                    new=dict(cfg)
                    new.update(info)
                    new.update(name=cfg["name"],exe=str(exe),args="",installer=False)
                    if found:
                        icon.replace(f/"icon.png")
                        new["icon"]=str(f/"icon.png")
                    save(f,new)
                    self.refresh()
                    self.statusBar().showMessage("Сохранён файл запуска: "+str(exe),10000)
                    if launch:
                        self.run(f)
                    elif not new.get("proton") and Path(new["prefix"])==f/"prefix" and any(
                            v not in new.get("selected_dependencies",[]) for v in info.get("possible",[])):
                        if QMessageBox.question(self,"Установленная программа","Открыть рекомендации по компонентам?")==QMessageBox.StandardButton.Yes:
                            components(self,f,new)
                icon=f/"logs"/("target-"+uuid.uuid4().hex+".png")
                task(self,"Значок установленной программы",["icon",exe,icon],complete)
            task(self,"Проверка установленного файла",["analyse",exe],finish)
        task(self,"Поиск установленных программ",["installed",f],choose)

    def run(self,f,confirmed=False):
        if f in self.jobs or processes.members(f):return
        started=(f/"config.json").read_bytes()
        cfg=json.loads(started)
        if not confirmed and (pending(cfg) or (Path(cfg["exe"]).suffix.lower()==".exe" and not Path(cfg["exe"]).is_file())):
            return self.resolve_target(f,launch=True)
        args=[str(f/"launch.sh")]
        if pending(cfg):args.append("--confirmed-setup")
        proc=subprocess.Popen(args,start_new_session=True)
        self.jobs[f]=proc
        def poll():
            if proc.poll() is None:QTimer.singleShot(1500,poll);return
            if processes.members(f):
                QTimer.singleShot(1500,poll)
                return
            self.results[f]=(proc.returncode,started)
            self.jobs.pop(f,None)
            self.refresh()
            self.statusBar().showMessage("Код выхода "+str(proc.returncode)+" · "+str(f/"logs"/"launch.log"))
            cfg=json.loads((f/"config.json").read_text())
            if (f/"config.json").read_bytes()!=started:return
            if pending(cfg):
                self.resolve_target(f,failed=bool(proc.returncode))
            elif proc.returncode:
                if QMessageBox.question(self,"Ошибка запуска","Выполнить диагностику?")==QMessageBox.StandardButton.Yes:diagnose(self,f)
        QTimer.singleShot(1500,poll)
    def card(self,*args):
        f=self.selected()
        if not f:return
        c=json.loads((f/"config.json").read_text())
        d=QDialog(self)
        d.setWindowTitle(c["name"])
        outer=QVBoxLayout(d)
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        pane=QWidget()
        scroll.setWidget(pane)
        outer.addWidget(scroll)
        d.resize(660,580)
        v=QVBoxLayout(pane)
        info=QLabel("\n".join([c["name"],c["exe"],c["prefix"],c["runner"],c["created"]]))
        info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.addWidget(info)
        def button(label,fn):
            b=QPushButton(label);v.addWidget(b);b.clicked.connect(fn)
        def configure():
            edited=dict(c)
            if not self.edit(edited):return
            if json.loads((f/"config.json").read_text())!=c:raise ValueError("Настройки изменились. Откройте карточку заново.")
            if processes.members(f):raise ValueError("Закройте приложение перед изменением настроек")
            def commit(_):
                save(f,edited)
                self.refresh()
                d.accept()
            if (f/"prefix").exists():task(d,"Снимок перед изменением",["snapshot",f],commit)
            else:commit(None)
        def tool(name):
            if QMessageBox.question(d,"Изменение окружения","Открыть "+name+" в "+c["prefix"]+"?")==QMessageBox.StandardButton.Yes:
                cmd=[name] if name=="winetricks" else [c["runner"],name]
                def open_tool(_):
                    subprocess.Popen(cmd,env=dict(os.environ,WINEPREFIX=c["prefix"],WINE=c["runner"]))
                if (f/"prefix").exists():task(d,"Снимок перед изменением",["snapshot",f],open_tool)
                else:open_tool(None)
        def replace_icon():
            path=QFileDialog.getOpenFileName(d,"Значок","","Images (*.png *.ico *.exe *.dll)")[0]
            if not path:return
            def ready(ok):
                if not ok:raise ValueError("Значок не найден")
                c["icon"]=str(f/"icon.png")
                save(f,c);self.refresh()
            if path.lower().endswith((".exe",".dll")):
                task(d,"Извлечение значка",["icon",path,f/"icon.png"],ready)
            else:
                from PyQt6.QtGui import QImage
                ready(QImage(path).save(str(f/"icon.png"),"PNG"))
        button("Открыть папку программы",lambda:subprocess.Popen(["xdg-open",str(Path(c["exe"]).parent)]))
        if (Path(c["prefix"])/"drive_c").is_dir():
            button("Открыть диск C",lambda:subprocess.Popen(["xdg-open",str(Path(c["prefix"])/"drive_c")]))
        button("Сменить значок",replace_icon)
        button("Настройки",configure)
        button("Запустить",lambda:(d.accept(),self.run(f)))
        button("Выбрать установленный EXE",lambda:(d.accept(),self.resolve_target(f)))
        button("Открыть каталог конфигурации и журналов",lambda:subprocess.Popen(["xdg-open",str(f)]))
        for name in ("winecfg","regedit","winetricks"):button(name,lambda _,n=name:tool(n))
        button("Восстановить скрипт и ярлыки",lambda:save(f,c))
        def archive():
            if QMessageBox.question(d,"Резервная копия","Скопировать управляемый каталог, включая внутренний префикс? Внешние файлы и ссылки сохраняются отдельно. Закройте приложение перед копированием.")!=QMessageBox.StandardButton.Yes:return
            job=QProcess(self)
            self.background.append(job)
            job.finished.connect(lambda code,status:QMessageBox.information(self,"Резервная копия",str(DATA/"backups"/f.name) if code==0 else "Ошибка создания архива"))
            job.start(sys.executable,[str(Path(__file__).with_name("archive_job.py")),str(f)])
        button("Диагностика",lambda:QMessageBox.information(d,"Диагностика",report(f,c)))
        button("Автоматическая диагностика и исправление",lambda:diagnose(self,f))
        button("Создать резервную копию",archive)
        button("Снимки и восстановление окружения",lambda:snapshot_manager(d,f))
        status=QLabel()
        status.setWordWrap(True)
        v.insertWidget(1,status)
        timer=QTimer(d)
        def update_status():status.setText(processes.summary(f) or "Остановлено")
        timer.timeout.connect(update_status)
        timer.start(3000)
        update_status()
        def halt(restart=False):
            if QMessageBox.question(d,"Остановить?","Завершить процессы этого запуска? Сохраните работу.")==QMessageBox.StandardButton.Yes:
                processes.stop(f)
                if restart:QTimer.singleShot(2500,lambda:self.run(f) if not processes.members(f) else update_status())
        button("Остановить",lambda:halt())
        button("Перезапустить",lambda:halt(True))
        button("Выбрать Wine, Proton или графику",lambda:select_component(d,f,c))
        button("Установить компоненты",lambda:components(d,f,c))
        button("Журнал запуска",lambda:viewer(d,f/"logs/launch.log"))
        button("Журнал компонентов",lambda:viewer(d,f/"logs/components.log"))
        button("Скрипт запуска",lambda:viewer(d,f/"launch.sh"))
        button("Экспорт профиля",lambda:profile(d,f,c,True))
        button("Импорт профиля",lambda:profile(d,f,c,False))
        button("Удалить",lambda:remove(d,f))
        d.exec()
        timer.stop()
        self.refresh()

def main():
    os.environ["PATH"]=os.environ.get("PATH","")+":"+str(Path.home()/".local/bin")+":/usr/games"
    app=QApplication(sys.argv)
    appearance.apply(app)
    app.setDesktopFileName("windows-app-manager")
    def error(kind,value,tb):QMessageBox.warning(None,"Ошибка",str(value))
    sys.excepthook=error
    w=Window();w.show()
    if len(sys.argv)==3 and sys.argv[1]=="--resume":QTimer.singleShot(0,lambda:w.resume(sys.argv[2]))
    elif len(sys.argv)>1:QTimer.singleShot(0,lambda:w.add(sys.argv[1]))
    sys.exit(app.exec())
if __name__=="__main__":main()
