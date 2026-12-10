from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from core.game_observer import GameObserver
from ui.hex_geometry import EDGE_NEIGHBORS, HexGeometry

COLOR_EMPTY = QColor("#e6e6e6")
COLOR_RED = QColor("#c0392b")
COLOR_BLUE = QColor("#2e6db4")
COLOR_GRID = QColor("#8a8a8a")
COLOR_PATH = QColor("#f1c40f")

class BoardWidget(QWidget, GameObserver):
    # малює дошку через інформацію з GameEvent
    cell_clicked = Signal(int, int)

    def __init__(self):
        QWidget.__init__(self)
        self._geometry = None
        self._cells = []
        self._path = []
        self.setMinimumSize(400, 300)

    def on_game_changed(self, event):
        if event.kind() == "tick":
            return
        data = event.data()
        if self._geometry is None or self._geometry.size() != data["size"]:
            self._geometry = HexGeometry(data["size"])
            self._geometry.set_area(self.width(), self.height())
        self._cells = data["cells"]
        self._path = data["path"]
        self.update()

    def resizeEvent(self, event):
        if self._geometry is not None:
            self._geometry.set_area(self.width(), self.height())
        QWidget.resizeEvent(self, event)

    def mousePressEvent(self, event):
        if self._geometry is None:
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        position = event.position()
        cell = self._geometry.cell_at(position.x(), position.y())
        if cell is not None:
            self.cell_clicked.emit(cell[0], cell[1])

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self._geometry is None:
            painter.end()
            return

        size = self._geometry.size()
        for row in range(size):
            for col in range(size):
                self._draw_cell(painter, row, col)
        for position in self._path:
            self._draw_path_cell(painter, position[0], position[1])
        for row in range(size):
            for col in range(size):
                self._draw_borders(painter, row, col)
        painter.end()

    def _to_polygon(self, row, col):
        polygon = QPolygonF()
        for point in self._geometry.polygon(row, col):
            polygon.append(QPointF(point[0], point[1]))
        return polygon

    def _draw_cell(self, painter, row, col):
        value = self._cells[row][col]
        if value == "red":
            color = COLOR_RED
        elif value == "blue":
            color = COLOR_BLUE
        else:
            color = COLOR_EMPTY
        painter.setPen(QPen(COLOR_GRID, 1))
        painter.setBrush(QBrush(color))
        painter.drawPolygon(self._to_polygon(row, col))

    def _draw_path_cell(self, painter, row, col):
        painter.setPen(QPen(COLOR_PATH, 4))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolygon(self._to_polygon(row, col))

    def _draw_borders(self, painter, row, col):
        corners = self._geometry.polygon(row, col)
        for i in range(6):
            d_row, d_col = EDGE_NEIGHBORS[i]
            if self._geometry.is_inside(row + d_row, col + d_col):
                continue
            if row + d_row < 0 or row + d_row >= self._geometry.size():
                painter.setPen(QPen(COLOR_RED, 5))
            else:
                painter.setPen(QPen(COLOR_BLUE, 5))
            start = corners[i]
            end = corners[(i + 1) % 6]
            painter.drawLine(QPointF(start[0], start[1]), QPointF(end[0], end[1]))
