#pragma once

#include <vector>

#include "C:\Course-work-Hex-\Course-work-Hex-\cpp\include\hex\types.h"

class Board {
private:
    int index(const Position& pos) const;

    int size_;
    std::vector<Cell> cells_;
    
public:
    Board(int size);

    int size() const { return size_; }
    bool inBounds(const Position& pos) const;

    Cell at(const Position& pos) const;
    bool isEmpty(const Position& pos) const;
    void clear(const Position& pos);

    void place(const Position& pos, Player player);

    std::vector<Position> neighbors(const Position& pos) const;
    std::vector<Position> emptyPositions() const;
    int emptyCount() const;

    bool operator==(const Board& other) const;
};