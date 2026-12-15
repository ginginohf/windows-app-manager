"""Regression tests for the mandatory drive C selection step."""
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

with tempfile.TemporaryDirectory() as work:
    os.environ.update(XDG_DATA_HOME=work,XDG_CONFIG_HOME=work,QT_QPA_PLATFORM='offscreen')
    from gui import QApplication,Window
    from core import DATA,register,records,setting,pref
    from location_dialog import choose_location
    from PyQt6.QtWidgets import QLineEdit,QPushButton,QLabel
    from PyQt6.QtCore import QTimer
    app=QApplication([])
    app.setQuitOnLastWindowClosed(False)
    root=Path(work)
    selected=root/'Другой диск с пробелами'
    selected.mkdir()
    original=root/'Original'
    original.mkdir()
    setting('library',str(original))
    ident='a'*32
    def select():
        d=app.activeModalWidget()
        assert d.windowTitle()=='Расположение диска C'
        field=d.findChild(QLineEdit,'locationRoot')
        confirm=next(b for b in d.findChildren(QPushButton) if b.text()=='Создать здесь')
        for bad in ('', 'relative', str(root/'unmounted')):
            field.setText(bad)
            confirm.click()
            assert d.isVisible()
        field.setText(str(selected))
        assert any(str(selected/ident/'prefix/drive_c') in x.text() for x in d.findChildren(QLabel))
        confirm.click()
    QTimer.singleShot(100,select)
    assert choose_location(None,original,ident)==selected
    assert not list(selected.iterdir())
    w=Window()
    for ext in ('.exe','.msi'):
        exe=root/('setup'+ext)
        exe.touch()
        with patch.object(w,'edit',return_value=True),patch('gui.choose_location',return_value=None) as dialog:
            w.plan(exe,dict(name='Demo',sha256='d'*64,installer=True))
            dialog.assert_called_once()
            assert not list(records()) and not list(original.iterdir())
    with patch('core.subprocess.check_output',return_value=str(root)):
        f=register(dict(name='Demo',exe='/bin/true',runner='/bin/true',game=False,args=''),root=selected,app_id=ident)
    assert f==selected/ident and list(records())[0][1]['prefix']==str(f/'prefix')
    assert pref('library','')==str(original)
    print('Location, validation, EXE/MSI cancellation and separate library root OK')
