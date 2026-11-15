#pragma once

#include "hex/i_move_strategy.h"
#include "hex/i_winner_detector.h"

// сильний комп'ютерний гравець через пошук Монте-Карло по дереву (MCTS)
class MctsStrategy : public IMoveStrategy {
private:
    const IWinnerDetector* detector_;
    unsigned int seed_;

public:
    MctsStrategy(const IWinnerDetector* detector);
    MctsStrategy(const IWinnerDetector* detector, unsigned int seed);

    Position chooseMove(const Game& game, const TimeBudget& budget) const override;
    bool decideSwap(const Game& game) const override;
};