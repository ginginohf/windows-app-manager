import os,sys,json,signal,subprocess,tempfile
from pathlib import Path
from PyQt6.QtWidgets import QProgressDialog,QMessageBox
from PyQt6.QtCore import QTimer,Qt
def task(owner,label,args,callback):
    out=tempfile.TemporaryFile()
    err=tempfile.TemporaryFile()
    proc=subprocess.Popen([sys.executable,str(Path(__file__).with_name("workflow.py")),*args],stdout=out,stderr=err,start_new_session=True)
    progress=QProgressDialog(label,"Отмена",0,0,owner)
    progress.setWindowModality(Qt.WindowModality.ApplicationModal)
    progress.setMinimumDuration(0)
    progress.show()
    def cancel():
        if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
    progress.canceled.connect(cancel)
    def poll():
        if proc.poll() is None:
            QTimer.singleShot(200,poll)
            return
        aborted=progress.wasCanceled()
        progress.close()
        out.seek(0)
        data=out.read();out.close()
        err.seek(0)
        message=err.read().decode(errors='replace')[-1500:]
        err.close()
        if aborted:return
        if proc.returncode:
            QMessageBox.warning(owner,label,message)
            return
        callback(json.loads(data) if data.strip() else None)
    QTimer.singleShot(200,poll)
