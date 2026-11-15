#include <chrono>
#include <iostream>

#include "hex/bfs_detector.h"
#include "hex/game.h"
#include "hex/mcts_strategy.h"
#include "hex/shortest_path_strategy.h"
#include "hex/time_budget.h"

static int failures = 0;

static void check(bool condition, const char* name) {
    if (!condition) {
        std::cout << "FAIL: " << name << std::endl;
        failures++;
    }
}

static void playRedAlmostWin(Game& game) {
    game.play(Position(0, 3));
    game.play(Position(0, 0));
    for (int i = 1; i <= 5; i++) {
        game.play(Position(i, 3));
        game.play(Position(i, 0));
    }
}

static void testBadDetector() {
    bool threw = false;
    try {
        MctsStrategy strategy(nullptr);
    } catch (const std::invalid_argument&) {
        threw = true;
    }
    check(threw, "null detector is rejected");
}

static void testFirstMove() {
    BfsDetector detector;
    Game game(7, &detector);
    MctsStrategy strategy(&detector, 1);

    Position move = strategy.chooseMove(game, TimeBudget(100));
    check(game.board().inBounds(move), "first move is on the board");
    game.play(move);
    check(game.stateId() == STATE_SWAP_CHOICE, "first move was accepted by the game");
}

static void testTakesWinningMove() {
    BfsDetector detector;
    Game game(7, &detector);
    playRedAlmostWin(game);

    MctsStrategy strategy(&detector, 1);
    game.play(strategy.chooseMove(game, TimeBudget(1000)));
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

    MctsStrategy strategy(&detector, 1);
    Position move = strategy.chooseMove(game, TimeBudget(1000));
    check(move == Position(0, 6), "block: red blocks cell (0, 6)");
}

static void testRespectsBudget() {
    BfsDetector detector;
    Game game(11, &detector);
    game.play(Position(5, 5));
    game.play(Position(4, 5));

    MctsStrategy strategy(&detector, 1);
    std::chrono::steady_clock::time_point start = std::chrono::steady_clock::now();
    Position move = strategy.chooseMove(game, TimeBudget(300));
    long long elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::steady_clock::now() - start).count();

    check(elapsed >= 300, "budget: search uses the whole budget");
    check(elapsed < 1000, "budget: search does not run much longer");
    check(game.board().isEmpty(move), "budget: move is on an empty cell");
}

static void testZeroBudget() {
    BfsDetector detector;
    Game game(7, &detector);
    game.play(Position(3, 3));
    game.play(Position(2, 2));

    MctsStrategy strategy(&detector, 1);
    Position move = strategy.chooseMove(game, TimeBudget(0));
    check(game.board().isEmpty(move), "zero budget: still returns a legal move");
}

static void testChooseMoveKeepsGame() {
    BfsDetector detector;
    Game game(7, &detector);
    game.play(Position(0, 3));
    Board before = game.board();

    MctsStrategy strategy(&detector, 1);
    strategy.chooseMove(game, TimeBudget(100));

    check(game.board() == before, "game board is not changed");
    check(game.currentPlayer() == Player::Blue, "current player is not changed");
    check(game.stateId() == STATE_SWAP_CHOICE, "state is not changed");
}

static void testDecideSwap() {
    BfsDetector detector;
    MctsStrategy strategy(&detector, 1);

    Game center(7, &detector);
    center.play(Position(3, 3));
    check(strategy.decideSwap(center), "swap: center stone is swapped");

    Game corner(7, &detector);
    corner.play(Position(0, 0));
    check(!strategy.decideSwap(corner), "swap: corner stone is not swapped");
}

static void testNoMovesAfterWin() {
    BfsDetector detector;
    Game game(7, &detector);
    playRedAlmostWin(game);
    game.play(Position(6, 3));

    MctsStrategy strategy(&detector, 1);
    bool threw = false;
    try {
        strategy.chooseMove(game, TimeBudget(100));
    } catch (const std::logic_error&) {
        threw = true;
    }
    check(threw, "no moves: chooseMove throws logic_error");
}

static Player playGame(int size, const IMoveStrategy* red, const IMoveStrategy* blue,
                       const TimeBudget& budget) {
    BfsDetector detector;
    Game game(size, &detector);

    int moves = 0;
    while (!game.winner().has_value() && moves < size * size + 2) {
        const IMoveStrategy* strategy = blue;
        if (game.currentPlayer() == Player::Red) {
            strategy = red;
        }
        if (game.canSwap() && strategy->decideSwap(game)) {
            game.swap();
        } else {
            game.play(strategy->chooseMove(game, budget));
        }
        moves++;
    }
    return game.winner().value();
}

static void testBeatsWeakStrategy() {
    BfsDetector detector;
    MctsStrategy mcts(&detector, 7);
    ShortestPathStrategy weak;
    TimeBudget budget(500);

    Player winner = playGame(7, &mcts, &weak, budget);
    check(winner == Player::Red, "strength: mcts wins as red");

    winner = playGame(7, &weak, &mcts, budget);
    check(winner == Player::Blue, "strength: mcts wins as blue");
}

int main() {
    testBadDetector();
    testFirstMove();
    testTakesWinningMove();
    testBlocksOpponent();
    testRespectsBudget();
    testZeroBudget();
    testChooseMoveKeepsGame();
    testDecideSwap();
    testNoMovesAfterWin();
    testBeatsWeakStrategy();

    if (failures == 0) {
        std::cout << "All mcts tests passed" << std::endl;
        return 0;
    }
    std::cout << failures << " check(s) failed" << std::endl;
    return 1;
}