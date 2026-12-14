import os,json,shutil,subprocess,datetime,tarfile
from pathlib import Path
from core import DATA

def backup(f):
    folder=DATA/"backups"/f.name
    folder.mkdir(parents=True,exist_ok=True)
    name=datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    temp=folder/(name+".partial")
    try:
        with tarfile.open(temp,"w:gz",compresslevel=1) as archive:
            archive.add(f,arcname=f.name,recursive=True)
        temp.rename(folder/(name+".tar.gz"))
    finally:temp.unlink(missing_ok=True)

def report(f,c):
    exe=Path(c["exe"])
    runner=shutil.which(c["runner"])
    free=shutil.disk_usage(f).free//(1024**3)
    lines=[f"Программа: {c['name']}",f"Файл: {exe.name}",f"Доступен: {exe.is_file()}",f"Wine: {runner}",f"Префикс создан: {(Path(c['prefix'])/'system.reg').is_file()}",f"Свободно: {free} ГиБ"]
    if exe.is_file():
        lines.append(subprocess.run(["file","-b","--",exe],capture_output=True,text=True).stdout.strip())
    log=f/"logs/launch.log"
    if log.exists():
        with log.open("rb") as stream:
            stream.seek(max(0,log.stat().st_size-65536))
            tail=stream.read().lower()
        for signature,message in [(b"import_dll","Ошибка загрузки DLL"),(b"failed to create","Ошибка создания ресурса"),(b"nodrv_createwindow","Графический дисплей недоступен"),(b"unhandled exception","Необработанное исключение")]:
            if signature in tail:lines.append(message)
    return "\n".join(lines)
