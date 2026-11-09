#include <pybind11/operators.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "hex/bfs_detector.h"
#include "hex/board.h"
#include "hex/types.h"

namespace py = pybind11;

PYBIND11_MODULE(hexcore, m) {
    py::enum_<Player>(m, "Player")
        .value("Red", Player::Red)
        .value("Blue", Player::Blue);

    py::enum_<Cell>(m, "Cell")
        .value("Empty", Cell::Empty)
        .value("Red", Cell::Red)
        .value("Blue", Cell::Blue);

    m.def("opponent", &opponent);

    py::class_<Position>(m, "Position")
        .def(py::init<int, int>())
        .def_property_readonly("row", &Position::row)
        .def_property_readonly("col", &Position::col)
        .def(py::self == py::self);

    py::class_<Board>(m, "Board")
        .def(py::init<int>())
        .def_property_readonly("size", &Board::size)
        .def("in_bounds", &Board::inBounds)
        .def("at", &Board::at)
        .def("is_empty", &Board::isEmpty)
        .def("place", &Board::place)
        .def("clear", &Board::clear)
        .def("neighbors", &Board::neighbors)
        .def("empty_positions", &Board::emptyPositions)
        .def("empty_count", &Board::emptyCount)
        .def(py::self == py::self);

    py::class_<BfsDetector>(m, "BfsDetector")
        .def(py::init<>())
        .def("has_won", &BfsDetector::hasWon)
        .def("winning_path", &BfsDetector::winningPath);
}