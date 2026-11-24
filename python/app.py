import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))

from PySide6.QtWidgets import QApplication

from core.game_controller import GameController
from core.pybind_engine import PybindEngine
from mapper.object_mapper import ObjectMapper
from persistence.game_storage import GameStorage
from ui.main_window import MainWindow

def main():
    saves_dir = os.path.join(ROOT, "saves")
    os.makedirs(saves_dir, exist_ok=True)

    application = QApplication(sys.argv)
    engine = PybindEngine(think_ms=2000)
    controller = GameController(engine)
    storage = GameStorage(ObjectMapper())
    window = MainWindow(controller, storage, saves_dir)
    window.resize(800, 700)
    window.show()
    sys.exit(application.exec())

main()