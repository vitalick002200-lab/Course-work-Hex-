#include "hex/game_state.h"

#include <stdexcept>

#include "hex/game.h"

void OpeningState::play(Game& game, const Position& pos) {
    game.placeStone(pos, Player::Red);
    game.current_ = Player::Blue;
    game.changeState(&game.swapChoiceState_);
}

void OpeningState::swap(Game&) {
    throw std::logic_error("Swap is not possible before the first move");
}

int OpeningState::id() const {
    return STATE_OPENING;
}

void SwapChoiceState::play(Game& game, const Position& pos) {
    // Синій відмовився від обміну і грає звичайно.
    game.placeStone(pos, Player::Blue);
    game.current_ = Player::Red;
    game.changeState(&game.playingState_);
}

void SwapChoiceState::swap(Game& game) {
    Position first = game.findFirstStone();
    Position mirror(first.col(), first.row());

    game.board_.clear(first);
    game.placeStone(mirror, Player::Blue);
    game.current_ = Player::Red;
    game.changeState(&game.playingState_);
}

int SwapChoiceState::id() const {
    return STATE_SWAP_CHOICE;
}

bool SwapChoiceState::canSwap() const {
    return true;
}

void PlayingState::play(Game& game, const Position& pos) {
    game.placeStone(pos, game.current_);
    game.checkWinner();
    if (game.winner_.has_value()) {
        game.changeState(&game.finishedState_);
    } else {
        game.current_ = opponent(game.current_);
    }
}

void PlayingState::swap(Game&) {
    throw std::logic_error("Swap is allowed only after the first move");
}

int PlayingState::id() const {
    return STATE_PLAYING;
}

void FinishedState::play(Game&, const Position&) {
    throw std::logic_error("The game is over");
}

void FinishedState::swap(Game&) {
    throw std::logic_error("The game is over");
}

int FinishedState::id() const {
    return STATE_FINISHED;
}