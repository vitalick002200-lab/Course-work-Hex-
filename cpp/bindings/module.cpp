#include <pybind11/operators.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "hex/bfs_detector.h"
#include "hex/board.h"
#include "hex/types.h"
#include "hex/game.h"
#include "hex/game_memento.h"
#include "hex/game_state.h"
#include "hex/i_path_finder.h"
#include "hex/i_winner_detector.h"
#include "hex/i_move_strategy.h"
#include "hex/shortest_path_strategy.h"
#include "hex/time_budget.h"
#include "hex/mcts_strategy.h"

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

    py::class_<IWinnerDetector>(m, "IWinnerDetector");
    py::class_<IPathFinder>(m, "IPathFinder");

    py::class_<BfsDetector, IWinnerDetector, IPathFinder>(m, "BfsDetector")
        .def(py::init<>())
        .def("has_won", &BfsDetector::hasWon)
        .def("winning_path", &BfsDetector::winningPath);

    m.attr("STATE_OPENING") = static_cast<int>(STATE_OPENING);
    m.attr("STATE_SWAP_CHOICE") = static_cast<int>(STATE_SWAP_CHOICE);
    m.attr("STATE_PLAYING") = static_cast<int>(STATE_PLAYING);
    m.attr("STATE_FINISHED") = static_cast<int>(STATE_FINISHED);
 
    py::class_<GameMemento>(m, "GameMemento")
        .def_property_readonly("board", &GameMemento::board)
        .def_property_readonly("current", &GameMemento::current)
        .def_property_readonly("state_id", &GameMemento::stateId);

    py::class_<TimeBudget>(m, "TimeBudget")
        .def(py::init<int>())
        .def_property_readonly("milliseconds", &TimeBudget::milliseconds);

    py::class_<IMoveStrategy>(m, "IMoveStrategy");

    py::class_<ShortestPathStrategy, IMoveStrategy>(m, "ShortestPathStrategy")
        .def(py::init<>())
        .def("choose_move", &ShortestPathStrategy::chooseMove,
            py::call_guard<py::gil_scoped_release>())
        .def("decide_swap", &ShortestPathStrategy::decideSwap);
    
    py::class_<MctsStrategy, IMoveStrategy>(m, "MctsStrategy")
        .def(py::init<const IWinnerDetector*>(), py::keep_alive<1, 2>())
        .def(py::init<const IWinnerDetector*, unsigned int>(), py::keep_alive<1, 2>())
        .def("choose_move", &MctsStrategy::chooseMove,
            py::call_guard<py::gil_scoped_release>())
        .def("decide_swap", &MctsStrategy::decideSwap);
 
    py::class_<Game>(m, "Game")
        .def(py::init<int, const IWinnerDetector*>(), py::keep_alive<1, 3>())
        .def("play", &Game::play)
        .def("swap", &Game::swap)
        .def("current_player", &Game::currentPlayer)
        .def("winner", &Game::winner)
        .def("legal_moves", &Game::legalMoves)
        .def("can_swap", &Game::canSwap)
        .def("board", &Game::board)
        .def("state_id", &Game::stateId)
        .def("create_memento", &Game::createMemento)
        .def("restore", &Game::restore);
}