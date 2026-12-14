"""Run an X11 probe with the exact command generator used by desktop shortcuts."""
import os
import subprocess
import tempfile
from pathlib import Path
from isolation import launch_command

with tempfile.TemporaryDirectory(prefix='wam display ') as tmp:
    root = Path(tmp)
    exe = root / 'app' / "Тест $HOME ' файл.exe"
    exe.parent.mkdir()
    cfg = dict(exe=str(exe), prefix=str(root/'prefix'), network=False)
    pre, cmd = launch_command(root, cfg, ['xdpyinfo'])
    script = '#!/bin/sh\nset -eu\n' + pre + 'exec ' + cmd
    assert '--unshare-net' in cmd and '--tmpfs' in cmd
    assert 'xauth_' in pre
    if os.environ.get('XAUTHORITY'):
        assert os.environ['XAUTHORITY'] not in script
    subprocess.run(['sh','-n'], input=script, text=True, check=True)
    out = subprocess.check_output(['sh','-c',script],text=True,timeout=15)
    assert 'dimensions:' in out
    print(os.environ['DISPLAY'], 'isolated X11 OK')
