"""Per-application storage selection, before any library writes."""
import os
import shutil
import tempfile
from pathlib import Path
from PyQt6.QtCore import Qt, QStorageInfo
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QFileDialog, QComboBox,
                             QDialogButtonBox)


def destination(value, default):
    if not value.strip() or any(ch in value for ch in '\r\n\0'):
        raise ValueError('Укажите папку для установки.')
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise ValueError('Укажите полный путь к папке.')
    # Never recreate a missing external mount under the system disk.
    if path == default and not path.exists() and not path.is_symlink():
        base = path.parent
    else:
        base = path
    if not base.is_dir():
        raise ValueError('Папка недоступна. Подключите диск или выберите другую папку.')
    base = base.resolve(strict=True)
    if not os.access(base, os.W_OK | os.X_OK):
        raise ValueError('Нет прав на запись. Выберите доступную папку.')
    if os.statvfs(base).f_flag & getattr(os, 'ST_NOEXEC', 0):
        raise ValueError('На диске запрещён запуск файлов. Выберите другой диск.')
    return path.resolve(), base


def choose_location(parent, default, app_id):
    dialog = QDialog(parent)
    dialog.setWindowTitle('Расположение диска C')
    dialog.resize(640, 345)
    layout = QVBoxLayout(dialog)
    layout.setSpacing(12)
    def label(text):
        widget = QLabel(text)
        widget.setTextFormat(Qt.TextFormat.PlainText)
        widget.setWordWrap(True)
        widget.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(widget)
        return widget

    title = label('Где создать диск C для этого приложения?')
    title.setStyleSheet('font-size: 17px; font-weight: bold;')
    choices = QComboBox()
    choices.addItem('Папка по умолчанию', str(default))
    choices.addItem('Домашняя папка', str(Path.home()))
    seen = set()
    for volume in QStorageInfo.mountedVolumes():
        mount = Path(volume.rootPath())
        if mount in seen or not volume.isReady() or volume.isReadOnly():
            continue
        if not any(mount.is_relative_to(root) for root in ('/mnt','/media','/run/media')):
            continue
        seen.add(mount)
        choices.addItem(f'{mount}  ·  свободно {volume.bytesAvailable()/2**30:.1f} ГиБ', str(mount))
    choices.addItem('Другая папка…', None)
    layout.addWidget(choices)
    row = QHBoxLayout()
    field = QLineEdit(str(default))
    field.setObjectName('locationRoot')
    row.addWidget(field)
    browse = QPushButton('Обзор…')
    browse.setAutoDefault(False)
    row.addWidget(browse)
    layout.addLayout(row)
    preview = label('')
    space = label('')
    label('В установщике Windows выберите путь на C:. Для каждой программы создаётся отдельная папка. Исходный EXE останется на месте.')
    error = label('')
    error.setStyleSheet('color: #da5b43;')
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    confirm = buttons.addButton('Создать здесь', QDialogButtonBox.ButtonRole.AcceptRole)
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Отмена')
    layout.addWidget(buttons)
    result = None

    def update():
        preview.clear()
        space.clear()
        error.clear()
        confirm.setEnabled(False)
        choices.setCurrentIndex(next((i for i in range(choices.count())
                                      if choices.itemData(i)==field.text()),choices.count()-1))
        try:
            root, base = destination(field.text(), default)
            free = shutil.disk_usage(base).free
            preview.setText('Путь к диску C\n' + str(root/app_id/'prefix/drive_c'))
            space.setText(f'Свободно {free/2**30:.1f} ГиБ')
            if not free:
                raise ValueError('На выбранном диске нет свободного места.')
            confirm.setEnabled(True)
        except (OSError, ValueError, RuntimeError) as exc:
            error.setText(str(exc))

    def select():
        path = QFileDialog.getExistingDirectory(dialog, 'Выберите папку для приложений', field.text())
        if path:
            field.setText(path)
        update()

    def accept():
        nonlocal result
        try:
            root, base = destination(field.text(), default)
            with tempfile.TemporaryDirectory(dir=base, prefix='.wam-check-') as tmp:
                folder = Path(tmp)
                (folder/'target').touch()
                (folder/'link').symlink_to('target')
                if not (folder/'link').is_file():
                    raise ValueError('Для Wine требуется поддержка символических ссылок.')
            result = root
            dialog.accept()
        except (OSError, ValueError, RuntimeError) as exc:
            error.setText(f'Проверьте права на запись и поддержку ссылок. {exc}')

    choices.activated.connect(lambda i: field.setText(choices.itemData(i)) if choices.itemData(i) else select())
    field.textChanged.connect(update)
    browse.clicked.connect(select)
    buttons.rejected.connect(dialog.reject)
    buttons.accepted.connect(accept)
    update()
    return result if dialog.exec() == QDialog.DialogCode.Accepted else None
