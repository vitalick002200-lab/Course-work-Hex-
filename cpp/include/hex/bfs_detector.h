#pragma once

#include <vector>

#include "hex/board.h"

class BfsDetector {
public:
    bool hasWon(const Board& board, Player player) const;

    std::vector<Position> winningPath(const Board& board, Player player) const; 
};