#include "hex/board.h"

#include <stdexcept>

Board::Board(int size) {
    if (size < 1 || size > 19) {
        throw std::invalid_argument("Board size must be between 1 and 19.");
    }
    size_ = size;
    cells_.assign(size * size, Cell::Empty);
}

bool Board::inBounds(const Position& pos) const {
    if (pos.row() < 0 || pos.row() >= size_) {
        return false;
    }
    if (pos.col() < 0 || pos.col() >= size_) {
        return false;
    }
    return true;
}
 
int Board::index(const Position& pos) const {
    if (!inBounds(pos)) {
        throw std::out_of_range("Position is outside the board");
    }
    return pos.row() * size_ + pos.col();
}
 
Cell Board::at(const Position& pos) const {
    return cells_[index(pos)];
}

bool Board::isEmpty(const Position& pos) const {
    return at(pos) == Cell::Empty;
}

void Board::clear(const Position& pos) {
    cells_[index(pos)] = Cell::Empty;
}

void Board::place(const Position& pos, Player player) {
    int i = index(pos);
    if (cells_[i] != Cell::Empty) {
        throw std::invalid_argument("Cell is already occupied");
    }
    if (player == Player::Red) {
        cells_[i] = Cell::Red;
    } else {
        cells_[i] = Cell::Blue;
    }
}

std::vector<Position> Board::neighbors(const Position& pos) const {
    index(pos); // Check if pos is in bounds

    int dRow[6] = {-1, -1, 0, 0, 1, 1};
    int dCol[6] = {0, 1, -1, 1, -1, 0};

    std::vector<Position> result;
    for (int i = 0; i < 6; ++i) {
        Position neighbor(pos.row() + dRow[i], pos.col() + dCol[i]);
        if (inBounds(next)) {
            result.push_back(next);
        }
    }
    return result;
}

std::vector<Position> Board::emptyPositions() const {
    std::vector<Position> result;
    for (int row = 0; row < size_; row++) {
        for (int col = 0; col < size_; col++) {
            Position pos(row, col);
            if (isEmpty(pos)) {
                result.push_back(pos);
            }
        }
    }
    return result;
}

int Board::emptyCount() const {
    return emptyPositions().size();
}

bool Board::operator==(const Board& other) const {
    return size_ == other.size_ && cells_ == other.cells_;
)