#pragma once

#include <optional>
#include <vector>

#include "hex/board.h"
#include "hex/game_memento.h"
#include "hex/game_state.h"
#include "hex/i_winner_detector.h"
#include "hex/types.h"

class Game {
private:
    friend class OpeningState;
    friend class SwapChoiceState;
    friend class PlayingState;
    friend class FinishedState;
 
    static const int MIN_SIZE = 7;
    static const int MAX_SIZE = 11;
    static int checkedSize(int size);
 
    void placeStone(const Position& pos, Player player);
    Position findFirstStone() const;
    void checkWinner();
    void changeState(GameState* next);
    void setStateById(int id);
 
    Board board_;
    Player current_;
    const IWinnerDetector* detector_;
    std::optional<Player> winner_;
 
    OpeningState openingState_;
    SwapChoiceState swapChoiceState_;
    PlayingState playingState_;
    FinishedState finishedState_;
    GameState* allStates_[4];
    GameState* state_;

public:
    Game(int size, const IWinnerDetector* detector);
    Game(const Game& other) = delete;
    Game& operator=(const Game& other) = delete;
 
    void play(const Position& pos);
    void swap();
 
    Player currentPlayer() const;
    std::optional<Player> winner() const;
    std::vector<Position> legalMoves() const;
    bool canSwap() const;
    const Board& board() const;
    int stateId() const;
 
    GameMemento createMemento() const;
    void restore(const GameMemento& memento);
};