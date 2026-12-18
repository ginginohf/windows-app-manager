"""Regression checks with a disposable library. Run on Ubuntu as a regular user."""
import time
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

with tempfile.TemporaryDirectory(prefix="wam-тест-") as tmp:
    root = Path(tmp)
    desktop = root/"Desktop"
    desktop.mkdir()
    (root/"user-dirs.dirs").write_text(f'XDG_DESKTOP_DIR="{desktop}"\n')
    os.environ.update(XDG_DATA_HOME=tmp, XDG_CONFIG_HOME=tmp, QT_QPA_PLATFORM="offscreen")
    assert subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip()==str(desktop)
    import core, gui, workflow
    from targets import drive
    app=gui.QApplication([])
    src=root/"Demo_1.2.exe"
    src.write_bytes(b"fixture")
    runner=root/"record arguments"
    runner.write_text('#!/bin/sh\nprintf "%s" "$1" > "$WINEPREFIX/launched"\n')
    runner.chmod(0o755)
    c=dict(name="Demo Launcher",exe=str(src),installer=True,game=True,
           args="--install",runner=str(runner),graphics="auto")
    f=core.register(c)
    prefix=f/"prefix"
    base=prefix/"pfx/drive_c"
    folder=base/"Program Files/Игра с пробелами"
    folder.mkdir(parents=True)
    target=folder/"Launcher.exe"
    shutil.copy("/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/notepad.exe",target)
    for name in ("1.2/Monitor.exe","Game.exe","Uninstall.exe","Setup.exe",
                 "Update.exe","VC_redist.x64.exe","AntiCheatExpert/ACE.exe"):
        p=folder/name
        p.parent.mkdir(exist_ok=True)
        p.touch()
    (folder/"outside.exe").symlink_to(src)
    (base.parent/"system.reg").write_text('"DisplayIcon"="C:\\\\Program Files\\\\Игра с пробелами\\\\Launcher.exe,0"\n')
    assert drive(c)==base
    assert workflow.installed(f)==[str(target),str(folder/"Game.exe"),str(folder/"1.2/Monitor.exe")]
    assert core.pending(dict(exe="sample.MSI",installer=False))
    script=f/"launch.sh"
    script.write_text(core.script_text(f,c,False))
    w=gui.Window()
    assert "--resume" in script.read_text()
    subprocess.run(["sh","-n",script],check=True)
    # Actually run the generated shell entry point without a parent GUI.
    proc=subprocess.Popen([script])
    try:
        for _ in range(50):
            assert proc.poll() is None
            if b"--resume" in Path(f"/proc/{proc.pid}/cmdline").read_bytes():break
            time.sleep(.05)
        else:raise AssertionError("shortcut did not route to the picker")
        time.sleep(1)
        assert proc.poll() is None and not (prefix/"launched").exists()
    finally:
        if proc.poll() is None:proc.terminate()
        proc.wait(timeout=10)
    script.write_text("# custom\n")
    core.protect_legacy(f,c)
    assert script.read_text()=="# custom\n"
    core.save(f,c)

    def sync(owner,label,args,done):
        if args[0]=="installed":done(workflow.installed(f))
        elif args[0]=="analyse":done(workflow.analyse(Path(args[1])))
        elif args[0]=="icon":done(False)
        else:raise AssertionError(args)

    with patch.object(gui,"task",sync),patch.object(gui.QInputDialog,"getItem",return_value=("",False)):
        w.resume(f.name)
        assert not w.jobs and dict(core.records())[f]["installer"]
    with patch.object(gui,"task",sync),patch.object(gui.QInputDialog,"getItem",return_value=("Запустить установщик…",True)),patch.object(gui.QMessageBox,"question",return_value=gui.QMessageBox.StandardButton.Cancel):
        w.run(f)
        assert not w.jobs
    src.unlink()
    with patch.object(gui,"task",sync),patch.object(gui.QInputDialog,"getItem",return_value=(str(target),True)):
        w.run(f)
        assert w.jobs[f].wait(timeout=10)==0
    saved=dict(core.records())[f]
    assert saved["exe"]==str(target) and saved["installer"] is False
    assert not saved["args"] and saved["prefix"]==str(prefix)
    assert saved["runner"]==str(runner) and saved["game"]
    assert (prefix/"launched").read_text()==str(target)
    assert "--resume" not in script.read_text() and str(src) not in script.read_text()
    assert list((f/"logs").glob("before-target-*/config.json"))
    for directory in (desktop,root/"applications"):
        link=directory/("wam-"+f.name+".desktop")
        assert str(script) in link.read_text()
        subprocess.run(["desktop-file-validate",link],check=True)
    (prefix/"launched").unlink()
    subprocess.run([script],check=True)
    assert (prefix/"launched").read_text()==str(target)
    print("Pending setup, cancel, legacy protection, missing installer, Proton layout, EXE binding and both shortcuts OK")
