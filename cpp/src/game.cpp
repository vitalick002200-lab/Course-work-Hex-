#include "hex/game.h"

#include <stdexcept>

int Game::checkedSize(int size) {
    if (size < MIN_SIZE || size > MAX_SIZE) {
        throw std::invalid_argument("Board size must be from 7 to 11");
    }
    return size;
}

Game::Game(int size, const IWinnerDetector* detector)
    : board_(checkedSize(size)),
      current_(Player::Red),
      detector_(detector),
      state_(nullptr) {
    if (detector_ == nullptr) {
        throw std::invalid_argument("Winner detector is required");
    }
    allStates_[STATE_OPENING] = &openingState_;
    allStates_[STATE_SWAP_CHOICE] = &swapChoiceState_;
    allStates_[STATE_PLAYING] = &playingState_;
    allStates_[STATE_FINISHED] = &finishedState_;
    state_ = &openingState_;
}

void Game::play(const Position& pos) {
    state_->play(*this, pos);
}

void Game::swap() {
    state_->swap(*this);
}

Player Game::currentPlayer() const {
    return current_;
}

std::optional<Player> Game::winner() const {
    return winner_;
}

std::vector<Position> Game::legalMoves() const {
    if (winner_.has_value()) {
        return std::vector<Position>();
    }
    return board_.emptyPositions();
}

bool Game::canSwap() const {
    return state_->canSwap();
}

const Board& Game::board() const {
    return board_;
}

int Game::stateId() const {
    return state_->id();
}

GameMemento Game::createMemento() const {
    return GameMemento(board_, current_, state_->id());
}

void Game::restore(const GameMemento& memento) {
    if (memento.board().size() != board_.size()) {
        throw std::invalid_argument("Memento has a different board size");
    }
    setStateById(memento.stateId());  
    board_ = memento.board();
    current_ = memento.current();
    checkWinner();                    
}

void Game::placeStone(const Position& pos, Player player) {
    if (!board_.inBounds(pos)) {
        throw std::invalid_argument("Position is outside the board");
    }
    if (!board_.isEmpty(pos)) {
        throw std::invalid_argument("Cell is not empty");
    }
    board_.place(pos, player);
}

Position Game::findFirstStone() const {
    for (int r = 0; r < board_.size(); r++) {
        for (int c = 0; c < board_.size(); c++) {
            Position pos(r, c);
            if (!board_.isEmpty(pos)) {
                return pos;
            }
        }
    }
    throw std::logic_error("There is no stone on the board");
}

void Game::checkWinner() {
    if (detector_->hasWon(board_, Player::Red)) {
        winner_ = Player::Red;
    } else if (detector_->hasWon(board_, Player::Blue)) {
        winner_ = Player::Blue;
    } else {
        winner_.reset();
    }
}

void Game::changeState(GameState* next) {
    state_ = next;
}

void Game::setStateById(int id) {
    if (id < 0 || id > 3) {
        throw std::invalid_argument("Unknown state id");
    }
    state_ = allStates_[id];
}