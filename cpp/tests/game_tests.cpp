#include <iostream>
#include <stdexcept>
 
#include "hex/bfs_detector.h"
#include "hex/game.h"
 
static int failures = 0;
 
static void check(bool condition, const char* name) {
    if (!condition) {
        std::cout << "FAIL: " << name << std::endl;
        failures++;
    }
}
 
static bool playThrows(Game& game, int row, int col, bool wantInvalidArgument) {
    try {
        game.play(Position(row, col));
    } catch (const std::invalid_argument&) {
        return wantInvalidArgument;
    } catch (const std::logic_error&) {
        return !wantInvalidArgument;
    }
    return false;
}
 
static void testNewGame() {
    BfsDetector detector;
    Game game(7, &detector);
    check(game.currentPlayer() == Player::Red, "new game: red moves first");
    check(!game.winner().has_value(), "new game: no winner");
    check(!game.canSwap(), "new game: swap not available");
    check(game.legalMoves().size() == 49, "new game: 49 legal moves");
    check(game.stateId() == STATE_OPENING, "new game: opening state");
}
 
static void testBadSize() {
    BfsDetector detector;
    bool tooSmall = false;
    bool tooBig = false;
    try {
        Game game(6, &detector);
    } catch (const std::invalid_argument&) {
        tooSmall = true;
    }
    try {
        Game game(12, &detector);
    } catch (const std::invalid_argument&) {
        tooBig = true;
    }
    check(tooSmall, "size 6 is rejected");
    check(tooBig, "size 12 is rejected");
}
 
static void testSwap() {
    BfsDetector detector;
    Game game(7, &detector);
    game.play(Position(2, 3));
    check(game.currentPlayer() == Player::Blue, "swap: blue to move after first move");
    check(game.canSwap(), "swap: available after first move");
 
    game.swap();
    check(game.board().isEmpty(Position(2, 3)), "swap: first stone removed");
    check(game.board().at(Position(3, 2)) == Cell::Blue, "swap: blue stone on mirror cell");
    check(game.currentPlayer() == Player::Red, "swap: red moves next");
    check(!game.canSwap(), "swap: only once");
    check(game.legalMoves().size() == 48, "swap: 48 legal moves");
    check(game.stateId() == STATE_PLAYING, "swap: playing state");
}
 
static void testSwapOnDiagonal() {
    BfsDetector detector;
    Game game(7, &detector);
    game.play(Position(3, 3));
    game.swap();
    check(game.board().at(Position(3, 3)) == Cell::Blue, "swap on diagonal: stone becomes blue");
}
 
static void testNoSwap() {
    BfsDetector detector;
    Game game(7, &detector);
    game.play(Position(0, 0));
    game.play(Position(1, 1));
    check(game.board().at(Position(1, 1)) == Cell::Blue, "no swap: blue stone placed");
    check(game.currentPlayer() == Player::Red, "no swap: red moves next");
    check(!game.canSwap(), "no swap: swap is gone");
 
    bool threw = false;
    try {
        game.swap();
    } catch (const std::logic_error&) {
        threw = true;
    }
    check(threw, "no swap: swap() throws");
}
 
static void testSwapBeforeFirstMove() {
    BfsDetector detector;
    Game game(7, &detector);
    bool threw = false;
    try {
        game.swap();
    } catch (const std::logic_error&) {
        threw = true;
    }
    check(threw, "swap before first move throws");
}
 
static void testBadMoves() {
    BfsDetector detector;
    Game game(7, &detector);
    game.play(Position(0, 0));
    check(playThrows(game, 0, 0, true), "occupied cell throws invalid_argument");
    check(playThrows(game, 7, 0, true), "outside board throws invalid_argument");
    check(playThrows(game, -1, 2, true), "negative row throws invalid_argument");
    check(game.currentPlayer() == Player::Blue, "bad move does not change the turn");
}
 
// Червоний будує стовпець 3 зверху вниз, синій ходить у стовпець 0 і не виграє.
static void playRedColumnWin(Game& game) {
    game.play(Position(0, 3));  // червоний
    game.play(Position(0, 0));  // синій, без обміну
    for (int i = 1; i < 7; i++) {
        game.play(Position(i, 3));      // червоний
        if (i < 6) {
            game.play(Position(i, 0));  // синій
        }
    }
}
 
static void testRedWins() {
    BfsDetector detector;
    Game game(7, &detector);
    playRedColumnWin(game);
 
    check(game.winner().has_value(), "win: winner found");
    check(game.winner().has_value() && game.winner().value() == Player::Red, "win: red wins");
    check(game.stateId() == STATE_FINISHED, "win: finished state");
    check(game.currentPlayer() == Player::Red, "win: current is the winner");
    check(game.legalMoves().empty(), "win: no legal moves");
    check(!game.canSwap(), "win: no swap");
    check(playThrows(game, 6, 6, false), "win: play throws logic_error");
}
 
static void testMemento() {
    BfsDetector detector;
    Game game(7, &detector);
    game.play(Position(0, 3));
    GameMemento afterFirst = game.createMemento();
 
    game.play(Position(0, 0));
    game.play(Position(1, 3));
    check(game.board().at(Position(1, 3)) == Cell::Red, "memento: moves were made");
 
    game.restore(afterFirst);
    check(game.board().at(Position(0, 3)) == Cell::Red, "memento: first stone kept");
    check(game.board().isEmpty(Position(0, 0)), "memento: later stone removed");
    check(game.board().isEmpty(Position(1, 3)), "memento: later stone removed 2");
    check(game.currentPlayer() == Player::Blue, "memento: turn restored");
    check(game.canSwap(), "memento: swap available again");
    check(game.stateId() == STATE_SWAP_CHOICE, "memento: state restored");
 
    game.swap();
    check(game.board().at(Position(3, 0)) == Cell::Blue, "memento: swap works after restore");
}
 
static void testMementoFromFinished() {
    BfsDetector detector;
    Game game(7, &detector);
    game.play(Position(0, 3));
    GameMemento early = game.createMemento();
    game.play(Position(0, 0));
    for (int i = 1; i < 7; i++) {
        game.play(Position(i, 3));
        if (i < 6) {
            game.play(Position(i, 0));
        }
    }
    check(game.winner().has_value(), "memento finished: game is won");
    GameMemento finished = game.createMemento();
 
    game.restore(early);
    check(!game.winner().has_value(), "memento finished: winner cleared");
    game.play(Position(5, 5));
    check(game.board().at(Position(5, 5)) == Cell::Blue, "memento finished: can play again");
 
    game.restore(finished);
    check(game.winner().has_value(), "memento finished: winner restored");
    check(game.stateId() == STATE_FINISHED, "memento finished: finished state restored");
}
 
static void testMementoOtherSize() {
    BfsDetector detector;
    Game small(7, &detector);
    Game big(9, &detector);
    bool threw = false;
    try {
        big.restore(small.createMemento());
    } catch (const std::invalid_argument&) {
        threw = true;
    }
    check(threw, "memento with other size is rejected");
}
 
int main() {
    testNewGame();
    testBadSize();
    testSwap();
    testSwapOnDiagonal();
    testNoSwap();
    testSwapBeforeFirstMove();
    testBadMoves();
    testRedWins();
    testMemento();
    testMementoFromFinished();
    testMementoOtherSize();
 
    if (failures == 0) {
        std::cout << "All Game tests passed" << std::endl;
        return 0;
    }
    std::cout << failures << " check(s) failed" << std::endl;
    return 1;
}