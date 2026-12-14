import os,tempfile,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
tmp=tempfile.TemporaryDirectory()
os.environ["XDG_DATA_HOME"]=tmp.name
import core
class LibraryTest(unittest.TestCase):
    def test_portable(self):
        exe=Path(tmp.name)/"Тест с пробелами.sh"
        exe.write_text("#!/bin/sh\nprintf '%s' \"$1\"\n")
        exe.chmod(0o755)
        with patch("core.subprocess.check_output",return_value=tmp.name):
            f=core.register(dict(name="Тест",exe=str(exe),args="'hello; world'",runner="wine",game=False))
        subprocess.run([f/"launch.sh"],check=True)
        self.assertEqual((f/"logs/launch.log").read_text(),"hello; world")
        subprocess.run(["desktop-file-validate",Path(tmp.name)/("wam-"+f.name+".desktop")],check=True)
if __name__=="__main__":unittest.main()
