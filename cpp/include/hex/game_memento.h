#pragma once

#include "hex/board.h"
#include "hex/types.h"

// Зберігає копію дошки, чий хід і номер стану. Після створення не змінюється.

class GameMemento {
private:
    Board board_;
    Player current_;
    int stateId_;

public:
    GameMemento(const Board& board, Player current, int stateId) : board_(board), current_(current), stateId_(stateId) {}

    const Board& board() const {
        return board_;
    }

    Player current() const {
        return current_;
    }

    int stateId() const {
        return stateId_;
    }
};