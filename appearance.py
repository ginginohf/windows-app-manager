from PyQt6.QtWidgets import QApplication,QDialog,QFormLayout,QComboBox,QDialogButtonBox,QWidget,QLabel,QPushButton,QListWidget,QCheckBox,QLineEdit
from PyQt6.QtCore import QObject,QEvent,Qt
from core import pref,setting

labels=dict(line.split("|",1) for line in """Моя библиотека|Library
Игры|Games
Запущенные|Running
Добавить приложение|Add application
Диагностика|Diagnostics
Настройки|Settings
Wine и Proton|Wine and Proton
Найти приложение|Search applications
Добавить|Add
Запустить|Launch
Карточка|Details
Список / плитки|List / Grid
Настройка приложения|Application settings
Название|Name
Программа|Application
Графика|Graphics
Аргументы|Arguments
Игра|Game
Установщик|Installer
Wine-префикс|Wine prefix
Лимит FPS для DXVK|DXVK frame rate limit
Остановить|Stop
Перезапустить|Restart
Установить компоненты|Install components
Открыть каталог конфигурации и журналов|Open configuration and logs
Журнал запуска|Launch log
Журнал компонентов|Component log
Скрипт запуска|Launch script
Удалить|Remove
Экспорт профиля|Export profile
Импорт профиля|Import profile
Восстановить скрипт и ярлыки|Rebuild launch script and shortcuts
Выбрать Wine, Proton или графику|Choose Wine, Proton or graphics
Автоматическая диагностика и исправление|Automatic diagnostics and repair
Создать резервную копию|Create backup
Снимки и восстановление окружения|Snapshots and recovery
Создать снимок|Create snapshot
Восстановить|Restore
Состав снимка|Snapshot contents
Экспорт отчёта|Export report
Установить выбранное|Install selected
Разрешить сеть|Allow network
Разрешить домашнюю папку|Allow home directory
Получить список версий с GitHub|Fetch releases from GitHub
Язык|Language
Тема|Theme
Каталог новых окружений|New environment directory
Применить предложенные исправления|Apply suggested fixes
Откат последнего исправления|Undo last fix""".splitlines())
class English(QObject):
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.Show and isinstance(obj,QWidget):
            if isinstance(obj,(QLabel,QPushButton,QCheckBox)):
                obj.setText(labels.get(obj.text(),obj.text()))
            if isinstance(obj,QLineEdit):
                obj.setPlaceholderText(labels.get(obj.placeholderText(),obj.placeholderText()))
            if isinstance(obj,QListWidget) and obj.objectName()=="navigation":
                for i in range(obj.count()):
                    item=obj.item(i)
                    item.setText(labels.get(item.text(),item.text()))
            if obj.isWindow():obj.setWindowTitle(labels.get(obj.windowTitle(),obj.windowTitle()))
        return False

def apply(app):
    app.styleHints().setColorScheme(getattr(Qt.ColorScheme,pref("theme","Unknown")))
    if pref("language","ru")=="en":
        app.translator=English(app)
        app.installEventFilter(app.translator)

def settings(parent):
    d=QDialog(parent)
    layout=QFormLayout(d)
    lang=QComboBox()
    lang.addItems(["Русский","English"])
    lang.setCurrentIndex(int(pref("language","ru")=="en"))
    theme=QComboBox()
    theme.addItems(["KDE","Light","Dark"])
    values=["Unknown","Light","Dark"]
    theme.setCurrentIndex(values.index(pref("theme","Unknown")))
    layout.addRow("Язык",lang);layout.addRow("Тема",theme)
    path=QPushButton("Каталог новых окружений")
    def select():
        from PyQt6.QtWidgets import QFileDialog
        directory=QFileDialog.getExistingDirectory(d)
        if directory:setting("library",directory)
    path.clicked.connect(select);layout.addRow(path)
    layout.addRow(QLabel("Язык меняется после перезапуска / Restart to change language"))
    b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
    b.accepted.connect(d.accept);b.rejected.connect(d.reject);layout.addRow(b)
    if d.exec():
        setting("language",["ru","en"][lang.currentIndex()])
        setting("theme",values[theme.currentIndex()])
        QApplication.styleHints().setColorScheme(getattr(Qt.ColorScheme,values[theme.currentIndex()]))
