"""Operations run in a separate process from the Qt event loop."""
import hashlib,json,os,re,shutil,subprocess,sys
from pathlib import Path
from dependency_rules import recommendations
from graphics import machine
from snapshots import create
from icons import extract
from desktop_compat import requirements, configure_wpf, private_desktop, MISA_SETUP

def analyse(exe):
    info=dict(name=exe.stem,version="",developer="",arch=machine(exe),imports=[])
    with exe.open("rb") as stream:
        info["sha256"]=hashlib.file_digest(stream,"sha256").hexdigest()
    if info["arch"]:
        import pefile
        try:
            with pefile.PE(str(exe),fast_load=True) as pe:
                pe.parse_data_directories(directories=[1,2])
                info["imports"]=[i.dll.decode(errors="replace") for i in getattr(pe,"DIRECTORY_ENTRY_IMPORT",[])]
                for group in getattr(pe,"FileInfo",[]):
                    for entry in group:
                        for table in getattr(entry,"StringTable",[]):
                            for key,tag in [("name",b"ProductName"),("version",b"ProductVersion"),("developer",b"CompanyName")]:
                                value=table.entries.get(tag,b"").decode(errors="replace").strip()
                                if value and value.isprintable():info[key]=value[:240]
        except pefile.PEFormatError:pass
    if exe.suffix.lower()==".msi":
        result=subprocess.run(["msiinfo","export",exe,"Property"],capture_output=True,timeout=30)
        for line in result.stdout.decode(errors="replace").splitlines():
            k,sep,v=line.partition("\t")
            field={"ProductName":"name","Manufacturer":"developer","ProductVersion":"version"}.get(k)
            if field and v.isprintable():info[field]=v[:240]
    info["possible"]=[name for name,_ in recommendations(info["imports"],"")]
    for verb in requirements(exe,info["sha256"],info["imports"]):
        if verb not in info["possible"]:info["possible"].append(verb)
    info["installer"]=info["sha256"]==MISA_SETUP or bool(re.search("setup|install|[.]msi$",exe.name,re.I))
    return info

def modify(f,actions):
    cfg=json.loads((f/"config.json").read_text())
    prefix=Path(cfg["prefix"])
    if prefix!=f/"prefix" or prefix.is_symlink():raise ValueError("Для автоматической настройки требуется собственный префикс")
    if cfg.get("proton"):raise ValueError("Используйте средства выбранного Proton")
    env=dict(os.environ,WINEPREFIX=str(prefix),WINE=cfg["runner"])
    fresh = not prefix.exists()
    if not fresh:create(f)
    with (f/"logs/components.log").open("a") as log:
        for action in actions:
            if not re.fullmatch("[a-zA-Z0-9_]+",action):raise ValueError(action)
            if action=="wpf_desktop":
                print("→ WPF / X11", file=log, flush=True)
                configure_wpf(cfg,env,log)
                continue
            cmd=[cfg["runner"],"wineboot","-i"] if action=="init" else ["winetricks","-q",action]
            print("→",cmd,file=log,flush=True)
            result=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
            print("exit",result.returncode,file=log,flush=True)
            if result.returncode:raise RuntimeError("Ошибка "+action+" — "+str(f/"logs/components.log"))

    server=Path(cfg["runner"]).parent/"wineserver"
    if not server.exists():server=Path("/usr/lib/x86_64-linux-gnu/wine/wineserver")
    if server.is_file():subprocess.run([server,"-w"],env=env,check=True,timeout=90)

    if cfg.get("sandbox") and not cfg.get("share_home") and fresh and "init" in actions:
        private_desktop(prefix)


def installed(f):
    cfg=json.loads((f/"config.json").read_text())
    root=Path(cfg["prefix"])/"drive_c"
    candidates=[]
    absolute_root=root.resolve()
    for p in root.rglob("*"):
        rel=p.relative_to(root)
        if p.suffix.lower()!=".exe" or not p.is_file() or not p.resolve().is_relative_to(absolute_root):
            continue
        if rel.parts[0].lower()=="windows" or p.name.lower().startswith(("unins","uninstall")):
            continue
        parts=[piece.lower() for piece in rel.parts]
        if "temp" in parts or "windows nt" in parts or "common files" in parts:
            continue
        preferred=cfg.get("sha256")==MISA_SETUP and parts[-2:]==["misadesktop","misa.exe"]
        exact=p.stem.casefold()==cfg["name"].casefold()
        helper=p.stem.lower() in ("setup","install","update","updater","crashreporter")
        candidates.append((preferred,exact,not helper,p.stat().st_mtime,str(p)))
    return [item[-1] for item in sorted(candidates,reverse=True)]

if __name__=="__main__":
    op,target,*args=sys.argv[1:]
    path=Path(target)
    import catalog
    if op=="releases":print(json.dumps(list(catalog.releases(target))))
    if op=="install":catalog.install(target,args[0])
    if op=="graphics":catalog.apply_graphics(path,args[0],Path(args[1]))
    if op=="analyse":print(json.dumps(analyse(path)))
    elif op=="modify":modify(path,args)
    elif op=="installed":print(json.dumps(installed(path)))
    elif op=="snapshot":create(path)
    elif op=="icon":print(json.dumps(extract(path,Path(args[0]))))
