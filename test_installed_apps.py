"""Ubuntu integration checks against a disposable library."""
import os
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

with tempfile.TemporaryDirectory() as work:
    os.environ.update(XDG_DATA_HOME=work,XDG_CONFIG_HOME=work,QT_QPA_PLATFORM='offscreen')
    from gui import QApplication,Window
    from core import register
    from workflow import installed
    from diagnostics import inspect
    from desktop_compat import MISA_SETUP
    from PyQt6.QtWidgets import QCheckBox
    from PyQt6.QtCore import QTimer
    import workflow
    qt=QApplication([])
    w=Window()
    assert w.items.count()==0
    with patch('core.subprocess.check_output',return_value=work):
        f=register(dict(name='Миса',exe='/bin/true',runner='/bin/true',game=False,
                        args='',sha256=MISA_SETUP))
    external=sqlite3.connect(Path(work)/'windows-app-manager/database.sqlite')
    external.execute("update apps set folder=folder || '/'")
    external.commit()
    w.update_running()
    assert w.items.count()==1 and w.items.item(0).text()=='Миса'
    drive=f/'prefix/drive_c'
    dest=drive/'users/user/AppData/Local/MisaDesktop/Misa.exe'
    for p in (dest,drive/'Program Files (x86)/Windows NT/Accessories/wordpad.exe',
              drive/'windows/cmd.exe',drive/'unins000.exe',drive/'Temp/setup.exe',drive/'helper.exe'):
        p.parent.mkdir(parents=True,exist_ok=True)
        p.touch()
    (drive/'outside.exe').symlink_to('/bin/true')
    assert installed(f)==[str(dest), str(drive/'helper.exe')]
    log=f/'logs/launch.log'
    log.write_text('FontFamily.get_FirstFontFamily\n')
    assert any('WPF' in msg for msg in inspect(f)['проблемы'])
    (f/'logs/launch.offset').write_text(str(log.stat().st_size))
    assert not any('WPF' in msg for msg in inspect(f)['проблемы'])
    checked=[]
    def dialog():
        d=qt.activeModalWidget()
        selected=[b.text() for b in d.findChildren(QCheckBox) if b.isChecked()]
        assert any('WPF' in s for s in selected)
        assert len(selected)==5
        assert not any('сеть' in s for s in selected)
        checked.append(True)
        d.reject()
    QTimer.singleShot(100,dialog)
    assert not w.edit(dict(name='Миса',exe='/bin/true',sha256=MISA_SETUP,
                           possible=workflow.requirements(dest,MISA_SETUP,[])))
    assert checked
    print('Library refresh, EXE selection, log isolation and profile UI OK')
