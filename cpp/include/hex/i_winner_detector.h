#pragma once

#include "hex/board.h"
#include "hex/types.h"

// Інтерфейс визначення переможця (щоб Game не залежав від конкретного алгоритму).
class IWinnerDetector {
public:
    virtual ~IWinnerDetector () {}

    virtual bool hasWon(const Board& board, Player player) const = 0;
};