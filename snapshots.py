"""Private, local snapshots. Do not follow Wine's DOS drive symlinks."""
import datetime,hashlib,json,os,shutil,tempfile
from pathlib import Path
from core import DATA,shortcuts

def inventory(root):
    entries={}
    for folder,dirs,files in os.walk(root,followlinks=False):
        for name in sorted(dirs+files):
            p=Path(folder)/name
            if p==root/"manifest.json":continue
            if p.is_symlink():value=["link",os.readlink(p)]
            elif p.is_dir():value=["directory"]
            elif p.is_file():
                with p.open("rb") as stream:value=["file",hashlib.file_digest(stream,"sha256").hexdigest()]
            else:raise ValueError("Неподдерживаемый тип файла: "+str(p))
            entries[str(p.relative_to(root))]=value
    return entries

def check(f):
    cfg=json.loads((f/"config.json").read_text())
    prefix=f/"prefix"
    if Path(cfg["prefix"])!=prefix or prefix.is_symlink():
        raise ValueError("Полный снимок поддерживает только собственный префикс приложения.")
    for p in Path("/proc").glob("[0-9]*/environ"):
        try: env=p.read_bytes().split(b"\0")
        except OSError:continue
        if b"WINEPREFIX="+os.fsencode(prefix) in env:
            raise ValueError("Закройте процессы этого Wine-префикса.")
    return cfg

def create(f):
    check(f)
    base=DATA/"snapshots"/f.name
    base.mkdir(parents=True,exist_ok=True,mode=0o700)
    target=base/datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    used=sum(p.stat().st_size for p in (f/"prefix").rglob("*") if not p.is_symlink() and p.is_file())
    if shutil.disk_usage(base).free<used+32*1024**2:raise OSError("Недостаточно места для снимка")
    tmp=Path(tempfile.mkdtemp(dir=base,prefix=".pending-"))
    try:
        for name in ("config.json","launch.sh"):shutil.copy2(f/name,tmp/name)
        if (f/"prefix").exists():shutil.copytree(f/"prefix",tmp/"prefix",symlinks=True)
        (tmp/"manifest.json").write_text(json.dumps(inventory(tmp),sort_keys=True))
        tmp.rename(target)
    finally:
        if tmp.exists():shutil.rmtree(tmp)
    return target

def restore(f,src):
    check(f)
    if src.resolve().parent!=(DATA/"snapshots"/f.name).resolve():raise ValueError("Неизвестный снимок")
    manifest=json.loads((src/"manifest.json").read_text())
    if manifest!=inventory(src):raise ValueError("Контрольная сумма снимка не совпадает")
    c=json.loads((src/"config.json").read_text())
    if Path(c["prefix"])!=f/"prefix":raise ValueError("Другой Wine-префикс")
    with tempfile.TemporaryDirectory(dir=f) as work:
        stage=Path(work)/"stage";old=Path(work)/"old"
        stage.mkdir();old.mkdir()
        for name in ("config.json","launch.sh"):shutil.copy2(src/name,stage/name)
        if (src/"prefix").is_dir():shutil.copytree(src/"prefix",stage/"prefix",symlinks=True)
        if inventory(stage)!=manifest:raise OSError("Ошибка проверки копии")
        moved=[];installed=[]
        try:
            for name in ("prefix","config.json","launch.sh"):
                if (f/name).exists():(f/name).rename(old/name);moved.append(name)
                if (stage/name).exists():(stage/name).rename(f/name);installed.append(name)
            shortcuts(f,c)
        except Exception:
            for name in reversed(installed):(f/name).rename(stage/name)
            for name in reversed(moved):(old/name).rename(f/name)
            shortcuts(f,json.loads((f/"config.json").read_text()))
            raise
if __name__=="__main__":
    import sys
    f=Path(sys.argv[1])
    if len(sys.argv)==2:print(create(f))
    else:restore(f,Path(sys.argv[2]))
