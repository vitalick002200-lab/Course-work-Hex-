from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
                               QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from core.game_observer import GameObserver
from net.lobby import HostLobby, JoinLobby, local_address
from ui.board_widget import BoardWidget
from ui.status_panel import StatusPanel

MODES = [("hvh", "Людина — людина"),
         ("hvc", "Людина (червоні) — комп'ютер"),
         ("chv", "Комп'ютер (червоні) — людина"),
         ("host", "Мережа: створити гру (червоні)"),
         ("join", "Мережа: підключитися (сині)")]
LEVELS = [("easy", "Легкий ШІ"), ("hard", "Сильний ШІ")]
SIZES = [7, 8, 9, 10, 11]
FILE_FILTER = "Партія Гекс (*.json)"
DEFAULT_PORT = 5000


class MainWindow(QMainWindow, GameObserver):
    def __init__(self, controller, storage, saves_dir):
        QMainWindow.__init__(self)
        self.setWindowTitle("Гекс")
        self._controller = controller
        self._storage = storage
        self._saves_dir = saves_dir
        self._lobby = None
        self._dialog_open = False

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

        self._address_label = QLabel("IP хоста:")
        self._address_edit = QLineEdit("127.0.0.1")
        self._port_label = QLabel("Порт:")
        self._port_box = QSpinBox()
        self._port_box.setRange(1024, 65535)
        self._port_box.setValue(DEFAULT_PORT)

        self._time_label = QLabel("Час на гравця (0 = без обмеження):")
        self._minutes_box = QSpinBox()
        self._minutes_box.setRange(0, 180)
        self._minutes_box.setSuffix(" хв")
        self._seconds_box = QSpinBox()
        self._seconds_box.setRange(0, 59)
        self._seconds_box.setSuffix(" с")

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
        clock = QHBoxLayout()
        clock.addWidget(self._time_label)
        clock.addWidget(self._minutes_box)
        clock.addWidget(self._seconds_box)
        network = QHBoxLayout()
        network.addWidget(self._address_label)
        network.addWidget(self._address_edit)
        network.addWidget(self._port_label)
        network.addWidget(self._port_box)
        bottom = QHBoxLayout()
        bottom.addWidget(self._swap_button)
        bottom.addWidget(self._undo_button)
        bottom.addWidget(self._redo_button)
        files = QHBoxLayout()
        files.addWidget(self._save_button)
        files.addWidget(self._load_button)

        layout = QVBoxLayout()
        layout.addLayout(top)
        layout.addLayout(clock)
        layout.addLayout(network)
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
        self._mode_box.currentIndexChanged.connect(self._on_mode_changed)
        self._on_mode_changed()

        self._timer = QTimer()
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(50)

    def on_game_changed(self, event):
        if event.kind() == "tick":
            return
        data = event.data()
        self._set_buttons(data["can_swap"], data["can_undo"], data["can_redo"])
        self._new_button.setEnabled(not data["thinking"])
        self._save_button.setEnabled(not data["thinking"])
        self._load_button.setEnabled(not data["thinking"])

    def _on_mode_changed(self):
        mode = MODES[self._mode_box.currentIndex()][0]
        is_join = mode == "join"
        is_net = mode == "host" or mode == "join"
        self._address_label.setVisible(is_join)
        self._address_edit.setVisible(is_join)
        self._port_label.setVisible(is_net)
        self._port_box.setVisible(is_net)
        self._level_box.setVisible(not is_net)
        self._size_box.setEnabled(mode != "join")
        has_clock = mode == "hvh" or mode == "host"
        self._time_label.setVisible(has_clock)
        self._minutes_box.setVisible(has_clock)
        self._seconds_box.setVisible(has_clock)

    def _on_tick(self):
        if self._dialog_open:
            return
        self._check_lobby()
        self._controller.poll()
        self._check_request()

    def _check_lobby(self):
        if self._lobby is None:
            return
        lobby = self._lobby
        if lobby.error() is not None:
            self._lobby = None
            self.statusBar().clearMessage()
            self._warn("Не вдалося підключитися", lobby.error())
        elif lobby.is_ready():
            self._lobby = None
            try:
                self._controller.start_network_game(lobby.size(), lobby.connection(), lobby.is_host(), lobby.seconds())
            except (ValueError, RuntimeError) as error:
                self._warn("Не вдалося почати гру", str(error))
                return
            self._show_size(lobby.size())
            self._show_time(lobby.seconds())
            self.statusBar().showMessage("Суперника підключено. Гра почалась.", 5000)

    def _check_request(self):
        request = self._controller.incoming_request()
        if request is None:
            return
        if request == "undo":
            text = "Суперник просить скасувати останній хід. Дозволити?"
        else:
            text = "Суперник просить повторити скасований хід. Дозволити?"
        self._dialog_open = True
        answer = QMessageBox.question(self, "Запит суперника", text)
        self._dialog_open = False
        self._controller.answer_request(answer == QMessageBox.StandardButton.Yes)

    def _warn(self, title, text):
        self._dialog_open = True
        QMessageBox.warning(self, title, text)
        self._dialog_open = False

    def _time_limit(self):
        return self._minutes_box.value() * 60 + self._seconds_box.value()

    def _show_time(self, seconds):
        self._minutes_box.setValue(seconds // 60)
        self._seconds_box.setValue(seconds % 60)

    def _show_size(self, size):
        for i in range(len(SIZES)):
            if SIZES[i] == size:
                self._size_box.setCurrentIndex(i)

    def _set_buttons(self, can_swap, can_undo, can_redo):
        self._swap_button.setEnabled(can_swap)
        self._undo_button.setEnabled(can_undo)
        self._redo_button.setEnabled(can_redo)

    def _on_new_game(self):
        mode = MODES[self._mode_box.currentIndex()][0]
        size = SIZES[self._size_box.currentIndex()]
        level = LEVELS[self._level_box.currentIndex()][0]
        self._cancel_lobby()
        if mode == "host" or mode == "join":
            self._start_lobby(mode, size)
            return
        time_limit = 0
        if mode == "hvh":
            time_limit = self._time_limit()
        try:
            self._controller.start_game(size, mode, level, time_limit)
        except (ValueError, RuntimeError) as error:
            self._warn("Помилка", str(error))

    def _cancel_lobby(self):
        if self._lobby is not None:
            self._lobby.cancel()
            self._lobby = None
            self.statusBar().clearMessage()

    def _start_lobby(self, mode, size):
        port = self._port_box.value()
        try:
            if mode == "host":
                self._lobby = HostLobby(port, size, self._time_limit())
                self.statusBar().showMessage("Чекаємо суперника. Ваша адреса: " + local_address() + ", порт " + str(port))
            else:
                address = self._address_edit.text().strip()
                self._lobby = JoinLobby(address, port)
                self.statusBar().showMessage("Підключення до " + address + ":" + str(port) + "...")
        except OSError as error:
            self._warn("Не вдалося створити гру", "Порт " + str(port) + " недоступний: " + str(error))

    def _on_save(self):
        path, chosen_filter = QFileDialog.getSaveFileName(
            self, "Зберегти партію", self._saves_dir, FILE_FILTER)
        if path == "":
            return
        if not path.endswith(".json"):
            path = path + ".json"
        try:
            saved_game = self._controller.export_game()
            self._storage.save(path, saved_game)
        except (ValueError, RuntimeError, OSError) as error:
            self._warn("Не вдалося зберегти", str(error))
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
            self._warn("Не вдалося завантажити", str(error))
            return
        self._show_loaded_settings(saved_game)
        self.statusBar().showMessage("Партію завантажено: " + path, 5000)
        if self._controller.is_paused():
            self._confirm_resume()

    def _confirm_resume(self):
        self._dialog_open = True
        QMessageBox.information(
            self, "Партію завантажено",
            "Годинник стоїть. Натисніть OK, коли будете готові продовжити: тоді він піде.")
        self._dialog_open = False
        self._controller.resume_clock()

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
        limit = saved_game.time_limit
        if limit is None:
            limit = 0
        self._show_time(limit)
