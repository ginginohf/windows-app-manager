"""Shared per-user components. Only verified release archives are unpacked."""
import json,shutil,hashlib,tarfile,sys,tempfile,urllib.request,os
from pathlib import Path
from core import DATA,records

sources={"Wine":"Kron4ek/Wine-Builds","GE-Proton":"GloriousEggroll/proton-ge-custom","DXVK":"doitsujin/dxvk","VKD3D-Proton":"HansKristian-Work/vkd3d-proton"}
base=DATA/"components"
def releases(kind):
    url="https://api.github.com/repos/"+sources[kind]+"/releases?per_page=6"
    with urllib.request.urlopen(url,timeout=25) as response:
        entries=json.load(response)
    found={}
    for entry in entries:
        for item in entry["assets"]:
            name=item["name"]
            if any(tag in name.lower() for tag in ("aarch64","arm64","riscv")):continue
            if kind=="Wine" and ("amd64" not in name or "tkg" in name):continue
            if kind=="GE-Proton" and "x86_64" not in name and any("x86_64" in a["name"] for a in entry["assets"]):continue
            digest=item.get("digest") or ""
            if not name.endswith((".tar.gz",".tar.zst",".tar.xz")) or "native" in name.lower():continue
            if len(digest)!=71 or not digest.startswith("sha256:"):continue
            if Path(name).name==name and item["browser_download_url"].startswith("https://github.com/"+sources[kind]+"/releases/download/"):
                found[name]=[item["browser_download_url"],digest[7:]]
    return found
def install(kind,name):
    url,digest=releases(kind)[name]
    dest=base/kind/name.split(".tar.")[0]
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():return
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        archive=Path(tmp)/name
        with urllib.request.urlopen(url,timeout=60) as response,archive.open("wb") as stream:
            shutil.copyfileobj(response,stream)
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:raise ValueError("SHA-256 не совпадает")
        tree=Path(tmp)/"tree"
        tree.mkdir()
        with tarfile.open(archive) as tf:tf.extractall(tree,filter="data")
        children=list(tree.iterdir())
        root=children[0] if len(children)==1 and children[0].is_dir() else tree
        if root.is_symlink():raise ValueError("Некорректный архив")
        if kind=="Wine" and not (root/"bin/wine").is_file():raise ValueError("Не найден bin/wine")
        if kind=="GE-Proton" and not (root/"proton").is_file():raise ValueError("Не найден proton")
        root.rename(dest)
def available():
    result={}
    for path in ["/usr/bin/wine","/opt/wine-stable/bin/wine","/opt/wine-staging/bin/wine",*map(str,(DATA/"runners").glob("*/bin/wine"))]:
        if os.access(path,os.X_OK):result[path]="wine"
    for p in (base/"Wine").glob("*/bin/wine"):
        if os.access(p,os.X_OK):result[str(p)]="wine"
    for folder in [base/"GE-Proton",Path.home()/".local/share/Steam/compatibilitytools.d",Path.home()/"snap/steam/common/.local/share/Steam/steamapps/common"]:
        for p in folder.glob("*/proton"):
            if p.is_file():result[str(p.parent)]="proton"
    for kind in ("DXVK","VKD3D-Proton"):
        for path in (base/kind).glob("*"):
            if path.is_dir() and not path.name.startswith("tmp"):result[str(path)]=kind
    return result
def apply_graphics(f,kind,source):
    from snapshots import create
    c=json.loads((f/"config.json").read_text())
    if c.get("proton") or available().get(str(source))!=kind:raise ValueError("Проверьте выбранное окружение")
    win=f/"prefix/drive_c/windows"
    if not (win/"system32").is_dir():raise ValueError("Инициализируйте Wine-префикс")
    if kind not in ("DXVK","VKD3D-Proton"):raise ValueError("Неизвестный графический компонент")
    if not list((source/"x64").glob("*.dll")):raise ValueError("Не найдены библиотеки x64")
    if c.get("arch")=="x86" and not any(list((source/sub).glob("*.dll")) for sub in ("x32","x86")):raise ValueError("Не найдены библиотеки x86")
    rev=create(f)
    try:copy_dlls(f,kind,source,c,win)
    except Exception:
        from snapshots import restore
        restore(f,rev)
        raise

def copy_dlls(f,kind,source,c,win):
    for sub,folder in [("x64","system32"),("x32","syswow64"),("x86","syswow64")]:
        if not (source/sub).exists():continue
        for dll in (source/sub).glob("*.dll"):
            dest=win/folder/dll.name
            if not dest.parent.resolve().is_relative_to((f/"prefix").resolve()):raise ValueError("Небезопасный путь")
            dest.parent.mkdir(exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as t:
                with dll.open("rb") as src:shutil.copyfileobj(src,t)
            os.replace(t.name,dest)
    c[kind]=str(source)
    c["graphics"]="dxvk" if kind=="DXVK" else "vkd3d"
    from core import save
    save(f,c)

def managed_directory(path):
    path=Path(path)
    if path.name=="wine" and path.parent.name=="bin":path=path.parent.parent
    if path.is_symlink() or path.parent.parent.resolve()!=base.resolve() or path.parent.name not in sources:
        raise ValueError("Можно удалить только сборку из каталога менеджера")
    return path

def unused(path):
    root=managed_directory(path)
    from core import db
    for (folder,) in db.execute("select folder from apps"):
        f=Path(folder)
        if not (f/"config.json").is_file():raise ValueError("Подключите диски со всеми приложениями")
        for entry in [f/"config.json",f/"launch.sh",*(f/"revisions").glob("*/config.json")]:
            if entry.is_file() and str(root) in entry.read_text():raise ValueError("Сборка используется в "+folder)
    for entry in (DATA/"snapshots").glob("*/*/config.json"):
        if str(root) in entry.read_text():raise ValueError("Сборка используется в снимке")
    import psutil
    for proc in psutil.process_iter():
        try:
            if proc.uids().real==os.getuid() and (proc.exe().startswith(str(root)+"/") or proc.environ().get("PROTONPATH")==str(root)):
                raise ValueError("Сборка используется процессом")
        except (psutil.Error,OSError):pass
    return root
