import sys
from pathlib import Path
from maintenance import backup
if __name__=="__main__":backup(Path(sys.argv[1]))
