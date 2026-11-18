import math

SQRT3 = math.sqrt(3)
# сусіди через кожну стороною шестигранника 
# сторона i йде від кута i до кута i + 1
# кути рахуються від верхнього за годинниковою стрілкою
# 0 верхній, 1 верхній правий, 2 нижній правий, 3 нижній, 4 нижній лівий, 5 верхній лівий
# пари збігаються із сусідами в правилах гри.
EDGE_NEIGHBORS = [(-1, 1), (0, 1), (1, 0), (1, -1), (0, -1), (-1, 0)]

class HexGeometry:
    # де стоять шестикутників на екрані.
    def __init__(self, size):
        if size < 1:
            raise ValueError("Board size must be positive")
        self._size = size
        self._radius = 20.0
        self._left = 30.0
        self._top = 30.0

    def size(self):
        return self._size

    def radius(self):
        return self._radius

    def set_area(self, width, height, margin=10):
        n = self._size
        board_units_w = SQRT3 * (1.5 * n - 0.5)
        board_units_h = 1.5 * n + 0.5
        radius_by_width = (width - 2 * margin) / board_units_w
        radius_by_height = (height - 2 * margin) / board_units_h
        radius = radius_by_width
        if radius_by_height < radius:
            radius = radius_by_height
        if radius < 1.0:
            radius = 1.0
        self._radius = radius
        board_w = board_units_w * radius
        board_h = board_units_h * radius
        self._left = (width - board_w) / 2 + SQRT3 / 2 * radius
        self._top = (height - board_h) / 2 + radius

    def is_inside(self, row, col):
        return row >= 0 and row < self._size and col >= 0 and col < self._size

    def cell_center(self, row, col):
        x = self._left + SQRT3 * self._radius * (col + row / 2.0)
        y = self._top + 1.5 * self._radius * row
        return (x, y)

    def cell_at(self, x, y):
        best_row = -1
        best_col = -1
        best_distance = None
        for row in range(self._size):
            for col in range(self._size):
                cx, cy = self.cell_center(row, col)
                distance = (x - cx) * (x - cx) + (y - cy) * (y - cy)
                if best_distance is None or distance < best_distance:
                    best_distance = distance
                    best_row = row
                    best_col = col
        if best_distance is None:
            return None
        if best_distance > self._radius * self._radius:
            return None
        return (best_row, best_col)

    def polygon(self, row, col):
        cx, cy = self.cell_center(row, col)
        corners = []
        for i in range(6):
            angle = math.radians(-90 + 60 * i)
            corners.append((cx + self._radius * math.cos(angle), cy + self._radius * math.sin(angle)))
        return corners
