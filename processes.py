import os,psutil,time
def members(folder):
    result=[]
    for p in psutil.process_iter():
        try:
            if p.uids().real!=os.getuid() or p.environ().get("WAM_ID")!=folder.name:continue
            result.append(p)
        except (psutil.Error,OSError):pass
    return result

def summary(folder):
    rows=[]
    for p in members(folder):
        try:
            age=int(time.time()-p.create_time())
            cpu=p.cpu_times()
            rows.append(f"{p.name()}   PID {p.pid}   PPID {p.ppid()}   {age} с   {int(p.memory_info().rss/1048576)} МиБ   CPU ср. {(cpu.user+cpu.system)*100/max(age,1):.1f}%")
        except psutil.Error:pass
    return "\n".join(rows)

def stop(folder):
    for p in members(folder):
        try:p.terminate()
        except psutil.NoSuchProcess:pass
