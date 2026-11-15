#include <iostream>

#include "hex/bfs_detector.h"
#include "hex/game.h"
#include "hex/shortest_path_strategy.h"
#include "hex/time_budget.h"

static int failures = 0;

static void check(bool condition, const char* name) {
    if (!condition) {
        std::cout << "FAIL: " << name << std::endl;
        failures++;
    }
}

static void testTimeBudget() {
    TimeBudget budget(500);
    check(budget.milliseconds() == 500, "time budget keeps milliseconds");

    bool threw = false;
    try {
        TimeBudget bad(-1);
    } catch (const std::invalid_argument&) {
        threw = true;
    }
    check(threw, "negative time budget is rejected");
}

static void testFirstMove() {
    BfsDetector detector;
    Game game(7, &detector);
    ShortestPathStrategy strategy;

    Position move = strategy.chooseMove(game, TimeBudget(1000));
    check(game.board().inBounds(move), "first move is on the board");
    check(game.board().isEmpty(move), "first move is on an empty cell");
    game.play(move);
    check(game.stateId() == STATE_SWAP_CHOICE, "first move was accepted by the game");
}

static void playRedAlmostWin(Game& game) {
    game.play(Position(0, 3));
    game.play(Position(0, 0));
    for (int i = 1; i <= 5; i++) {
        game.play(Position(i, 3));
        game.play(Position(i, 0));
    }
}

static void testTakesWinningMove() {
    BfsDetector detector;
    Game game(7, &detector);
    playRedAlmostWin(game);
    check(!game.winner().has_value(), "winning move: nobody has won yet");

    ShortestPathStrategy strategy;
    game.play(strategy.chooseMove(game, TimeBudget(1000)));
    check(game.winner().has_value(), "winning move: game is won");
    check(game.winner().has_value() && game.winner().value() == Player::Red,
          "winning move: red wins");
}

static void testBlocksOpponent() {
    BfsDetector detector;
    Game game(7, &detector);
    game.play(Position(3, 0));
    game.play(Position(0, 0));
    for (int c = 1; c <= 5; c++) {
        game.play(Position(3, c));
        game.play(Position(0, c));
    }
    check(!game.winner().has_value(), "block: nobody has won yet");
    check(game.currentPlayer() == Player::Red, "block: red to move");

    ShortestPathStrategy strategy;
    Position move = strategy.chooseMove(game, TimeBudget(1000));
    check(move == Position(0, 6), "block: red blocks cell (0, 6)");
}

static void testDecideSwap() {
    BfsDetector detector;
    ShortestPathStrategy strategy;

    Game notYet(7, &detector);
    check(!strategy.decideSwap(notYet), "swap: not offered before the first move");

    Game center(7, &detector);
    center.play(Position(3, 3));
    check(strategy.decideSwap(center), "swap: center stone is swapped");

    Game corner(7, &detector);
    corner.play(Position(0, 0));
    check(!strategy.decideSwap(corner), "swap: corner stone is not swapped");

    Game big(11, &detector);
    big.play(Position(5, 5));
    check(strategy.decideSwap(big), "swap: center of 11x11 is swapped");
}

static void testNoMovesAfterWin() {
    BfsDetector detector;
    Game game(7, &detector);
    playRedAlmostWin(game);
    game.play(Position(6, 3));
    check(game.winner().has_value(), "no moves: game is over");

    ShortestPathStrategy strategy;
    bool threw = false;
    try {
        strategy.chooseMove(game, TimeBudget(1000));
    } catch (const std::logic_error&) {
        threw = true;
    }
    check(threw, "no moves: chooseMove throws logic_error");
}

static void testFullGame(int size) {
    BfsDetector detector;
    Game game(size, &detector);
    ShortestPathStrategy strategy;

    int moves = 0;
    while (!game.winner().has_value() && moves < size * size + 2) {
        if (game.canSwap() && strategy.decideSwap(game)) {
            game.swap();
        } else {
            game.play(strategy.chooseMove(game, TimeBudget(1000)));
        }
        moves++;
    }
    check(game.winner().has_value(), "full game: somebody wins");
}

int main() {
    testTimeBudget();
    testFirstMove();
    testTakesWinningMove();
    testBlocksOpponent();
    testDecideSwap();
    testNoMovesAfterWin();
    testFullGame(7);
    testFullGame(11);

    if (failures == 0) {
        std::cout << "All strategy tests passed" << std::endl;
        return 0;
    }
    std::cout << failures << " check(s) failed" << std::endl;
    return 1;
}