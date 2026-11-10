#pragma once

#include <vector>

#include "hex/board.h"
#include "hex/types.h"

// Інтерфейс пошуку виграшного ланцюжка (для підсвітки в інтерфейсі).
class IPathFinder {
public:
    virtual ~IPathFinder() {}

    virtual std::vector<Position> winningPath(const Board& board, Player player) const = 0;
};