from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from core.game_observer import GameObserver

NAMES = {"red": "червоні", "blue": "сині"}

class StatusPanel(QWidget, GameObserver):
    # показує: чий хід, перемогу, 
    # роздуми комп'ютера і повідомлення про помилки.
    def __init__(self):
        QWidget.__init__(self)
        self._turn_label = QLabel("Почніть нову гру")
        self._note_label = QLabel("")
        self._note_label.setWordWrap(True)
        layout = QVBoxLayout()
        layout.addWidget(self._turn_label)
        layout.addWidget(self._note_label)
        self.setLayout(layout)

    def on_game_changed(self, event):
        data = event.data()
        if data["winner"] is not None:
            self._turn_label.setText("Перемогли " + NAMES[data["winner"]] + "!")
        else:
            self._turn_label.setText("Хід: " + NAMES[data["current"]])

        if event.kind() == "error":
            self._note_label.setText(data["message"])
        elif data["thinking"]:
            self._note_label.setText("Комп'ютер думає...")
        elif data["can_swap"]:
            self._note_label.setText("Можна зробити обмін (swap)")
        else:
            self._note_label.setText("")

