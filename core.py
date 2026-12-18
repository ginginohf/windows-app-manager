import os, json, sqlite3, shutil, subprocess, shlex, uuid, datetime
from pathlib import Path

DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home()/".local/share"))/"windows-app-manager"
DATA.mkdir(parents=True, exist_ok=True)
db = sqlite3.connect(DATA/"database.sqlite")
db.execute("create table if not exists apps(id text primary key, folder text not null)")
db.execute("create table if not exists preferences(key text primary key,value text)")
def pref(k, default):
    row = db.execute("select value from preferences where key=?", (k,)).fetchone()
    return row[0] if row else default
def setting(k,v):
    with db:
        db.execute("insert or replace into preferences values(?,?)",(k,v))
def records():
    for key,folder in db.execute("select id,folder from apps order by rowid desc"):
        f=Path(folder)
        if (f/"config.json").is_file():
            yield f,json.loads((f/"config.json").read_text())
def quote_exec(path):
    s=str(path).replace("%","%%")
    for ch in ('\\','"', '$',chr(96)):
        s=s.replace(ch,'\\'+ch)
    return '"'+s.replace('\\','\\\\')+'"'
def shortcuts(f,c):
    name=c["name"].replace("\n"," ").replace("\r"," ")
    ident="wam-"+f.name+".desktop"
    body=f"[Desktop Entry]\nType=Application\nName={name}\nExec={quote_exec(f/'launch.sh')}\nIcon={c.get('icon') or 'application-x-executable'}\nTerminal=false\nCategories={'Game' if c['game'] else 'Utility'};\n"
    desktop=Path(subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip())
    for directory in [DATA.parent/"applications",desktop]:
        directory.mkdir(parents=True,exist_ok=True)
        p=directory/ident
        p.write_text(body)
        p.chmod(0o755)
def pending(c):
    return bool(c.get("installer")) or Path(c["exe"]).suffix.lower()==".msi"

def script_text(f,c,guard=True):

    exe=Path(c["exe"])
    runner=c["runner"]
    env={"WINEPREFIX":str(c["prefix"]),**c.get("env",{})}
    env["WAM_ID"]=f.name
    mode=c.get("graphics","auto")
    if mode=="wined3d":
        if c.get("proton"):env["PROTON_USE_WINED3D"]="1"
        else:env["WINEDLLOVERRIDES"]="d3d9,d3d10core,d3d11,dxgi=b"
    elif mode in ("dxvk","vkd3d") and not c.get("proton"):
        env["WINEDLLOVERRIDES"]=("d3d9,d3d11,dxgi=n,b" if mode=="dxvk" else "d3d12,d3d12core,dxgi=n,b")
    argv=[runner]
    if c.get("proton"):
        env["PROTONPATH"]=c["proton"]
        umu=shutil.which("umu-run") or str(Path.home()/".local/bin/umu-run")
        env.update(PROTON_LOG="1",PROTON_LOG_DIR=str(f/"logs"),GAMEID="umu-default")
        argv=[umu]
    if exe.suffix.lower()==".sh":
        argv=[str(exe)]
    elif exe.suffix.lower()==".desktop":
        argv=["gio","launch",str(exe)]
    elif exe.suffix.lower()==".msi":
        argv+=["msiexec","/i",str(exe)]
    else:
        argv.append(str(exe))
    if c.get("gamemode"): argv.insert(0,"gamemoderun")
    if c.get("hud"): argv.insert(0,"mangohud")
    if c.get("fps"): env["DXVK_FRAME_RATE"]=str(c["fps"])
    command=["env","--",*[k+"="+v for k,v in env.items()],*argv,*shlex.split(c["args"])]
    if c.get("sandbox"):
        from isolation import launch_command
        prelude,cmd=launch_command(f,c,command)
    else:prelude,cmd="",shlex.join(command)
    header='#!/bin/sh\nset -eu\n[ "$(id -u)" != 0 ] || exit 1\n'
    if guard and pending(c):
        resume=shlex.join(["/usr/bin/python3",str(Path(__file__).with_name("gui.py")),"--resume",f.name])
        header+='[ "${1-}" = --confirmed-setup ] || exec '+resume+'\n'
    return header+"cd "+shlex.quote(str(exe.parent))+"\n: >>"+shlex.quote(str(f/"logs"/"launch.log"))+"\nwc -c <"+shlex.quote(str(f/"logs"/"launch.log"))+" >"+shlex.quote(str(f/"logs"/"launch.offset"))+"\n"+prelude+"exec "+cmd+" >>"+shlex.quote(str(f/"logs"/"launch.log"))+" 2>&1\n"

def write_atomic(path,text,mode):
    tmp=path.with_name("."+path.name+"-"+uuid.uuid4().hex)
    try:
        tmp.write_text(text)
        tmp.chmod(mode)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def protect_legacy(f,c):
    script=f/"launch.sh"
    if pending(c) and script.is_file() and not script.is_symlink():
        old=script.read_text()
        if "--confirmed-setup" not in old and old==script_text(f,c,False):
            write_atomic(script,script_text(f,c),0o755)

def save(f,c):
    text=script_text(f,c)
    write_atomic(f/"launch.sh",text,0o755)
    write_atomic(f/"config.json",json.dumps(c,ensure_ascii=False,indent=2),0o600)
    shortcuts(f,c)
def register(c, *, root=None, app_id=None):
    if root is None:
        root=Path(pref("library",str(DATA/"apps")))
        root.mkdir(parents=True,exist_ok=True)
    elif root==DATA/"apps":
        root.mkdir(exist_ok=True)
    app_id=app_id or uuid.uuid4().hex
    if uuid.UUID(app_id).hex!=app_id:raise ValueError("Неверный идентификатор приложения")
    f=root/app_id
    f.mkdir(mode=0o700)
    (f/"logs").mkdir()
    (f/"app").mkdir()
    c.setdefault("prefix",str(f/"prefix"))
    c.setdefault("created",datetime.date.today().isoformat())
    save(f,c)
    with db: db.execute("insert into apps values(?,?)",(f.name,str(f)))
    return f
