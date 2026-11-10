#pragma once

#include <vector>

#include "hex/board.h"
#include "hex/i_path_finder.h"
#include "hex/i_winner_detector.h"

class BfsDetector : public IWinnerDetector, public IPathFinder {
public:
    bool hasWon(const Board& board, Player player) const;

    std::vector<Position> winningPath(const Board& board, Player player) const; 
};