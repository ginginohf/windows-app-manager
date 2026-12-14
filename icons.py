import subprocess,tempfile,shutil
from pathlib import Path
def extract(src,dest):
    if not shutil.which("wrestool"):return False
    with tempfile.TemporaryDirectory() as tmp:
        result=subprocess.run(["wrestool","-x","-t","14","-o",tmp,"--",str(src)],capture_output=True,timeout=12)
        for ico in sorted(Path(tmp).glob("*.ico"),key=lambda p:-p.stat().st_size):
            if ico.stat().st_size>8*1024**2:continue
            from PyQt6.QtGui import QImageReader
            reader=QImageReader(str(ico))
            best=None
            while reader.canRead():
                image=reader.read()
                if not image.isNull() and (best is None or image.width()>best.width()):best=image
                if not reader.jumpToNextImage():break
            if best is not None and best.save(str(dest),"PNG"):return True
    return False
