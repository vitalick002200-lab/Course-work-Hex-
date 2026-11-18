import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))

from PySide6.QtWidgets import QApplication

from core.game_controller import GameController
from core.pybind_engine import PybindEngine
from ui.main_window import MainWindow

def main():
    application = QApplication(sys.argv)
    engine = PybindEngine(think_ms=2000)
    controller = GameController(engine)
    window = MainWindow(controller)
    window.resize(800, 650)
    window.show()
    sys.exit(application.exec())

main()