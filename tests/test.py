import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "build" / "lib"))

import hexcore

print("2 + 3 =", hexcore.add(2, 3))