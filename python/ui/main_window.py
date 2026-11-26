from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QMainWindow, QMessageBox, QPushButton, QVBoxLayout, QWidget

from core.game_observer import GameObserver
from ui.board_widget import BoardWidget
from ui.status_panel import StatusPanel

MODES = [("hvh", "Людина - людина"),
         ("hvc", "Людина (червоний) - комп'ютер"),
         ("chv", "Комп'ютер (червоний) - людина")]
LEVELS = [("easy", "Легкий ШІ"), ("hard", "Сильний ШІ")]
SIZES = [7, 8, 9, 10, 11]
FILE_FILTER = "Партія Гекс (*.json)"


class MainWindow(QMainWindow, GameObserver):
    def __init__(self, controller, storage, saves_dir):
        QMainWindow.__init__(self)
        self.setWindowTitle("Гекс")
        self._controller = controller
        self._storage = storage
        self._saves_dir = saves_dir

        self._board = BoardWidget()
        self._status = StatusPanel()

        self._mode_box = QComboBox()
        for item in MODES:
            self._mode_box.addItem(item[1])
        self._size_box = QComboBox()
        for size in SIZES:
            self._size_box.addItem(str(size) + " x " + str(size))
        self._level_box = QComboBox()
        for item in LEVELS:
            self._level_box.addItem(item[1])

        self._new_button = QPushButton("Нова гра")
        self._swap_button = QPushButton("Обмін")
        self._undo_button = QPushButton("Скасувати")
        self._redo_button = QPushButton("Повторити")
        self._save_button = QPushButton("Зберегти")
        self._load_button = QPushButton("Завантажити")
        self._set_buttons(False, False, False)
        self._save_button.setEnabled(False)

        top = QHBoxLayout()
        top.addWidget(self._mode_box)
        top.addWidget(self._size_box)
        top.addWidget(self._level_box)
        top.addWidget(self._new_button)

        bottom = QHBoxLayout()
        bottom.addWidget(self._swap_button)
        bottom.addWidget(self._undo_button)
        bottom.addWidget(self._redo_button)

        files = QHBoxLayout()
        files.addWidget(self._save_button)
        files.addWidget(self._load_button)

        layout = QVBoxLayout()
        layout.addLayout(top)
        layout.addWidget(self._board, 1)
        layout.addWidget(self._status)
        layout.addLayout(bottom)
        layout.addLayout(files)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        controller.subscribe(self._board)
        controller.subscribe(self._status)
        controller.subscribe(self)

        self._board.cell_clicked.connect(controller.cell_clicked)
        self._new_button.clicked.connect(self._on_new_game)
        self._swap_button.clicked.connect(controller.request_swap)
        self._undo_button.clicked.connect(controller.undo)
        self._redo_button.clicked.connect(controller.redo)
        self._save_button.clicked.connect(self._on_save)
        self._load_button.clicked.connect(self._on_load)

        self._timer = QTimer()
        self._timer.timeout.connect(controller.poll)
        self._timer.start(50)

    def on_game_changed(self, event):
        data = event.data()
        self._set_buttons(data["can_swap"], data["can_undo"], data["can_redo"])
        self._new_button.setEnabled(not data["thinking"])
        self._save_button.setEnabled(not data["thinking"])
        self._load_button.setEnabled(not data["thinking"])

    def _set_buttons(self, can_swap, can_undo, can_redo):
        self._swap_button.setEnabled(can_swap)
        self._undo_button.setEnabled(can_undo)
        self._redo_button.setEnabled(can_redo)

    def _on_new_game(self):
        mode = MODES[self._mode_box.currentIndex()][0]
        size = SIZES[self._size_box.currentIndex()]
        level = LEVELS[self._level_box.currentIndex()][0]
        try:
            self._controller.start_game(size, mode, level)
        except (ValueError, RuntimeError) as error:
            QMessageBox.warning(self, "Помилка", str(error))

    def _on_save(self):
        path, chosen_filter = QFileDialog.getSaveFileName(self, "Зберегти партію", self._saves_dir, FILE_FILTER)
        if path == "":
            return
        if not path.endswith(".json"):
            path = path + ".json"
        try:
            saved_game = self._controller.export_game()
            self._storage.save(path, saved_game)
        except (ValueError, RuntimeError, OSError) as error:
            QMessageBox.warning(self, "Не вдалося зберегти", str(error))
            return
        self.statusBar().showMessage("Партію збережено: " + path, 5000)

    def _on_load(self):
        path, chosen_filter = QFileDialog.getOpenFileName(
            self, "Завантажити партію", self._saves_dir, FILE_FILTER)
        if path == "":
            return
        try:
            saved_game = self._storage.load(path)
            self._controller.load_game(saved_game)
        except (ValueError, RuntimeError, OSError) as error:
            QMessageBox.warning(self, "Не вдалося завантажити", str(error))
            return
        self._show_loaded_settings(saved_game)
        self.statusBar().showMessage("Партію завантажено: " + path, 5000)

    def _show_loaded_settings(self, saved_game):
        for i in range(len(MODES)):
            if MODES[i][0] == saved_game.mode:
                self._mode_box.setCurrentIndex(i)
        for i in range(len(SIZES)):
            if SIZES[i] == saved_game.size:
                self._size_box.setCurrentIndex(i)
        for i in range(len(LEVELS)):
            if LEVELS[i][0] == saved_game.level:
                self._level_box.setCurrentIndex(i)