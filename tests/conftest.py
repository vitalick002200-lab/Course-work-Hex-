import sys
from pathlib import Path

root = Path(__file__).parent.parent

sys.path.insert(0, str(root / "build" / "lib")) # модуль "hexcore"
sys.path.insert(0, str(root / "python")) # пакети py