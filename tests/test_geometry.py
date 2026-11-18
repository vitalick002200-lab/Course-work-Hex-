import math

import pytest

from ui.hex_geometry import EDGE_NEIGHBORS, HexGeometry


def make(size):
    geometry = HexGeometry(size)
    geometry.set_area(700, 600)
    return geometry


def distance(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def test_bad_size():
    with pytest.raises(ValueError):
        HexGeometry(0)


def test_polygon_has_six_corners_at_radius():
    geometry = make(7)
    center = geometry.cell_center(2, 3)
    corners = geometry.polygon(2, 3)
    assert len(corners) == 6
    for corner in corners:
        assert distance(corner, center) == pytest.approx(geometry.radius())
    assert corners[0][0] == pytest.approx(center[0])
    assert corners[0][1] < center[1]
    assert corners[1][0] == pytest.approx(corners[2][0])


def test_neighbors_are_adjacent_on_screen():
    geometry = make(9)
    expected = math.sqrt(3) * geometry.radius()
    for d_row, d_col in EDGE_NEIGHBORS:
        a = geometry.cell_center(4, 4)
        b = geometry.cell_center(4 + d_row, 4 + d_col)
        assert distance(a, b) == pytest.approx(expected)


def test_edge_neighbors_share_the_edge():
    geometry = make(9)
    first = geometry.polygon(4, 4)
    for i in range(6):
        d_row, d_col = EDGE_NEIGHBORS[i]
        other = geometry.polygon(4 + d_row, 4 + d_col)
        assert distance(first[i], other[(i + 4) % 6]) == pytest.approx(0, abs=1e-6)
        assert distance(first[(i + 1) % 6], other[(i + 3) % 6]) == pytest.approx(0, abs=1e-6)


def test_cell_at_finds_every_cell_by_center():
    for size in (7, 11):
        geometry = make(size)
        for row in range(size):
            for col in range(size):
                x, y = geometry.cell_center(row, col)
                assert geometry.cell_at(x, y) == (row, col)


def test_cell_at_near_corner_still_inside_cell():
    geometry = make(7)
    x, y = geometry.cell_center(3, 3)
    assert geometry.cell_at(x + geometry.radius() * 0.5, y) == (3, 3)
    assert geometry.cell_at(x, y + geometry.radius() * 0.5) == (3, 3)


def test_cell_at_outside_board():
    geometry = make(7)
    assert geometry.cell_at(-100, -100) is None
    assert geometry.cell_at(5000, 20) is None


def test_board_fits_into_area():
    for size in (7, 11):
        geometry = HexGeometry(size)
        geometry.set_area(500, 400)
        for row in range(size):
            for col in range(size):
                for x, y in geometry.polygon(row, col):
                    assert x >= -0.001 and x <= 500.001
                    assert y >= -0.001 and y <= 400.001


def test_is_inside():
    geometry = make(7)
    assert geometry.is_inside(0, 0)
    assert geometry.is_inside(6, 6)
    assert not geometry.is_inside(-1, 0)
    assert not geometry.is_inside(0, 7)


def test_tiny_area_does_not_break():
    geometry = HexGeometry(11)
    geometry.set_area(5, 5)
    assert geometry.radius() >= 1.0