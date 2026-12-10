import math

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from core.game_observer import GameObserver

NAMES = {"red": "червоні", "blue": "сині"}
YOU = {"red": "червоних", "blue": "синіх"}


class StatusPanel(QWidget, GameObserver):
    # показує: чий хід перемогу роздуми комп'ютера і повідомлення про помилки

    def __init__(self):
        QWidget.__init__(self)
        self._turn_label = QLabel("Почніть нову гру")
        self._clock_label = QLabel("")
        self._note_label = QLabel("")
        self._note_label.setWordWrap(True)
        layout = QVBoxLayout()
        layout.addWidget(self._turn_label)
        layout.addWidget(self._clock_label)
        layout.addWidget(self._note_label)
        self.setLayout(layout)

    def on_game_changed(self, event):
        data = event.data()
        self._clock_label.setText(self._clock_text(data["clock"]))
        if event.kind() == "tick":
            return
        if data["winner"] is not None:
            self._turn_label.setText("Перемогли " + NAMES[data["winner"]] + "!")
        else:
            self._turn_label.setText("Хід: " + NAMES[data["current"]])

        if event.kind() == "error":
            self._note_label.setText(data["message"])
        elif data["thinking"]:
            self._note_label.setText("Комп'ютер думає...")
        elif data["reason"] == "timeout":
            self._note_label.setText("Перемога за часом: у програвшого вийшов час.")
        elif data["paused"]:
            self._note_label.setText("Годинник стоїть: підтвердьте продовження партії.")
        elif data["waiting"]:
            self._note_label.setText("Чекаємо відповіді суперника...")
        elif data["can_swap"]:
            self._note_label.setText("Можна зробити обмін (swap)")
        elif data["you"] is not None:
            self._note_label.setText(self._network_note(data))
        else:
            self._note_label.setText("")

    def _clock_text(self, clock):
        # Годинники обох гравців; стрілка показує, чий час іде.
        if clock is None:
            return ""
        parts = []
        for color in ["red", "blue"]:
            seconds = math.ceil(clock[color])
            text = NAMES[color].capitalize() + " " + str(seconds // 60).zfill(2) + ":" + str(seconds % 60).zfill(2)
            if clock["running"] == color:
                text = "▶ " + text
            parts.append(text)
        return "   |   ".join(parts)

    def _network_note(self, data):
        text = "Ви граєте за " + YOU[data["you"]] + "."
        if not data["connected"]:
            return text + " З'єднання втрачено."
        if data["winner"] is None and data["current"] != data["you"]:
            text = text + " Чекаємо хід суперника."
        return text