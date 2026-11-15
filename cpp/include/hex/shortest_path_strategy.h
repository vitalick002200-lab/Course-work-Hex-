#pragma once

#include "hex/i_move_strategy.h"

class ShortestPathStrategy : public IMoveStrategy {
public:
    Position chooseMove(const Game& game, const TimeBudget& budget) const override;
    bool decideSwap(const Game& game) const override;
};