#pragma once

#include "hex/game.h"
#include "hex/time_budget.h"
#include "hex/types.h"

class IMoveStrategy {
public:
    virtual ~IMoveStrategy() {}

    virtual Position chooseMove(const Game& game, const TimeBudget& budget) const = 0;
    virtual bool decideSwap(const Game& game) const = 0;
};