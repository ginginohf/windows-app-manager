"""Run only on the dedicated Ubuntu RDP display with disposable XDG paths."""
import os, tempfile, subprocess, shutil, time
from pathlib import Path
assert os.environ["DISPLAY"].split(".")[0]==":10"
with tempfile.TemporaryDirectory(prefix="wam-") as work:
    root=Path(work)
    os.environ.update(XDG_DATA_HOME=work,XDG_CONFIG_HOME=work,WINEDEBUG="-all")
    (root/"Desktop").mkdir()
    (root/"user-dirs.dirs").write_text(f'XDG_DESKTOP_DIR="{root}/Desktop"\n')
    assert subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip()==str(root/"Desktop")
    from core import register,save
    import json
    def run(*cmd,**kwargs):
        return subprocess.run(cmd,check=True,timeout=140,cwd=root,**kwargs)
    shutil.copy("/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/notepad.exe",root/"editor.exe")
    (root/"editor.wxs").write_text('''<Wix xmlns="http://schemas.microsoft.com/wix/2006/wi"><Product Id="*" Name="Editor" Language="1033" Version="1.0.0" Manufacturer="Local" UpgradeCode="610621e1-9af7-408c-a622-b43fd1f3eb4e"><Package InstallerVersion="200" Compressed="yes"/><Media Id="1" Cabinet="files.cab" EmbedCab="yes"/><Directory Id="TARGETDIR" Name="SourceDir"><Directory Id="LocalAppDataFolder"><Directory Id="APP" Name="WAMEditor"><Component Id="Editor" Guid="*"><File Id="Exe" Source="editor.exe"/></Component></Directory></Directory></Directory><Feature Id="Main" Level="1"><ComponentRef Id="Editor"/></Feature></Product></Wix>''')
    run("wixl","editor.wxs")
    (root/"setup.nsi").write_text('''Name "Test"
OutFile "setup.exe"
RequestExecutionLevel user
SilentInstall silent
Section
SetOutPath "$LOCALAPPDATA\\WAMEditor"
File "editor.exe"
SectionEnd
''')
    run("makensis","-V1","setup.nsi")
    apps=[]
    for name,args in [("setup.exe","/S"),("editor.msi","/qn")]:
        f=register(dict(name=name,exe=str(root/name),runner="/usr/bin/wine",args=args,game=False))
        run(f/"launch.sh")
        prefix=f/"prefix"
        env=dict(os.environ,WINEPREFIX=str(prefix))
        run("/usr/lib/x86_64-linux-gnu/wine/wineserver","-w",env=env)
        files=list((prefix/"drive_c/users").rglob("WAMEditor/editor.exe"))
        assert files,name
        c=json.loads((f/"config.json").read_text())
        c.update(exe=str(files[0]),args="")
        save(f,c)
        apps.append((f,env))
        print("Installed",name,flush=True)
    try:
        for f,env in apps:
            run("gio","launch",root/"Desktop"/("wam-"+f.name+".desktop"))
        time.sleep(10)
        import psutil
        def alive(env):
            return any(p.name().lower()=="editor.exe" and p.environ().get("WINEPREFIX")==env["WINEPREFIX"] for p in psutil.process_iter() if p.uids().real==os.getuid() and p.is_running() and p.status()!="zombie")
        assert all(alive(env) for _,env in apps)
        import processes
        assert processes.members(apps[0][0])
        processes.stop(apps[0][0])
        time.sleep(2)
        assert not alive(apps[0][1]) and alive(apps[1][1])
        print("Two independent GUI shortcuts and selective stop OK")
    finally:
        for f,env in apps:
            subprocess.run(["/usr/lib/x86_64-linux-gnu/wine/wineserver","-k"],env=env)
