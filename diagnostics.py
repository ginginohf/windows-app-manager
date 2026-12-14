"""Offline inspection. Never execute the inspected Windows binary."""
import hashlib,json,os,re,shutil,subprocess,sys
from pathlib import Path
from core import db

db.execute("create table if not exists profiles(sha text primary key,settings text)")
def probe(cmd):
    try:
        proc=subprocess.run(cmd,capture_output=True,text=True,errors="replace",timeout=12,env=dict(os.environ,LC_ALL="C"))
        return proc.returncode,(proc.stdout+proc.stderr)[:200000]
    except (OSError,subprocess.TimeoutExpired) as e:return -1,str(e)
def inspect(folder):
    c=json.loads((folder/"config.json").read_text())
    exe=Path(c["exe"]); prefix=Path(c["prefix"])
    issues=[]; changes={}; metadata={}; logs={}
    if exe.is_file():
        with exe.open("rb") as stream:metadata["SHA256"]=hashlib.file_digest(stream,"sha256").hexdigest()
        metadata["Формат"]=probe(["file","-b","--",exe])[1].strip()
        if exe.suffix.lower()==".msi":
            metadata["MSI"]=probe(["msiinfo","suminfo",exe])[1]
            metadata["Свойства MSI"]=probe(["msiinfo","export",exe,"Property"])[1][:5000]
        elif exe.suffix.lower()==".exe":
            metadata["DLL"]=re.findall(r"DLL Name:\s*(\S+)",probe(["objdump","-p","--",exe])[1],re.I)
    else:issues.append("Файл отсутствует. Выберите актуальный путь в настройках.")
    for key,program in [("hud","mangohud"),("gamemode","gamemoderun")]:
        if c.get(key) and not shutil.which(program):
            issues.append("Не установлена утилита "+program);changes[key]=False
    if not shutil.which(c["runner"]) and shutil.which("wine"):
        issues.append("Выбранный Wine недоступен. Использовать системный Wine.");changes["runner"]=shutil.which("wine")
    if c.get("proton") and (not shutil.which("umu-run") or not Path(c["proton"]).is_dir()):
        issues.append("Для Proton укажите каталог сборки и установите umu-run.")
    latest=[]
    for log in [folder/"logs/launch.log",*list((folder/"logs").glob("steam-*.log"))[:8]]:
        if log.is_file():
            with log.open("rb") as stream:
                size=log.stat().st_size
                offset=0
                marker=folder/"logs/launch.offset"
                if log.name=="launch.log" and marker.is_file():
                    try:
                        with marker.open() as pos:offset=int(pos.read(32))
                    except (ValueError,OSError):pass
                stream.seek(max(0,size-65536,offset if offset<=size else 0))
                tail=stream.read().decode(errors="replace")
            if log.name=="launch.log":
                latest=tail.splitlines()
            logs[log.name]=[line[:400] for line in tail.splitlines() if re.search(r'err:|fatal|error|failed|exception',line,re.I)][-20:]
    from dependency_rules import recommendations
    metadata["Зависимости"]=recommendations(metadata.get("DLL",[]),[line for lines in logs.values() for line in lines])
    from desktop_compat import requirements, runtime_hints
    requested=requirements(exe,metadata.get("SHA256"),metadata.get("DLL",[]))
    problems,actions=runtime_hints(latest,requested)
    issues.extend(problems)
    metadata["Профиль совместимости"]=requested
    metadata["Зависимости"].extend((v,"confirmed") for v in actions)
    if any("import_dll" in s for lines in logs.values() for s in lines):
        issues.append("Ошибка загрузки DLL. Сверьте имя библиотеки в журнале и установите соответствующий компонент через Winetricks.")
    gpu={}
    for label,cmd in [("Vulkan",["vulkaninfo","--summary"]),("OpenGL",["glxinfo","-B"])]:
        rc,out=probe(cmd);gpu[label]={"код":rc,"сведения":out[-3500:]}
        if rc:issues.append(label+" недоступен в текущем сеансе. Проверьте драйвер и графический дисплей.")
    from graphics import graphics_plan
    graphics_plan(c,exe,metadata,gpu,issues,changes)
    libs=probe(["dpkg-query","-W","-f=${binary:Package} ${db:Status-Abbrev} ${Version}\\n","libvulkan1*","libgl1*","wine32*"])[1]
    row=db.execute("select settings from profiles where sha=?",(metadata.get("SHA256"),)).fetchone()
    if row:
        for k,v in json.loads(row[0]).items():
            if k not in changes and c.get(k)!=v and (k!="runner" or shutil.which(v)):changes[k]=v
    return dict(приложение=c["name"],файл=str(exe),метаданные=metadata,графика=gpu,пакеты=libs,префикс=str(prefix),реестр=(prefix/"system.reg").exists(),журналы=logs,проблемы=issues,изменения=changes)
def remember(sha,c):
    if sha:
        with db:db.execute("insert or replace into profiles values(?,?)",(sha,json.dumps({k:c[k] for k in ("runner","fps","graphics","game","hud","gamemode","proton") if k in c})))
def readable(r):
    return "\n\n".join(k.upper()+"\n"+(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=2)) for k,v in r.items())
if __name__=="__main__":print(json.dumps(inspect(Path(sys.argv[1])),ensure_ascii=False))
