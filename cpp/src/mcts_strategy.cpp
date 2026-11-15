#include "hex/mcts_strategy.h"

#include <chrono>
#include <cmath>
#include <random>
#include <stdexcept>
#include <vector>

#include "hex/board.h"
#include "hex/shortest_path_strategy.h"

static const double EXPLORATION = 1.4;

struct MctsNode {
    Position move;
    Player player;
    int visits;
    int wins;
    MctsNode* parent;
    std::vector<MctsNode*> children;
    std::vector<Position> untried;

    MctsNode(const Position& m, Player p, MctsNode* par)
        : move(m), player(p), visits(0), wins(0), parent(par) {}
};

static void deleteTree(MctsNode* node) {
    for (int i = 0; i < (int)node->children.size(); i++) {
        deleteTree(node->children[i]);
    }
    delete node;
}

static MctsNode* bestUctChild(MctsNode* node) {
    MctsNode* best = node->children[0];
    double bestScore = -1.0;

    for (int i = 0; i < (int)node->children.size(); i++) {
        MctsNode* child = node->children[i];
        double winRate = (double)child->wins / child->visits;
        double bonus = EXPLORATION * std::sqrt(std::log((double)node->visits) / child->visits);
        double score = winRate + bonus;
        if (score > bestScore) {
            best = child;
            bestScore = score;
        }
    }
    return best;
}

static Player playout(Board& board, Player toMove, const IWinnerDetector* detector,
                      std::mt19937& random) {
    std::vector<Position> empty = board.emptyPositions();

    // алгоритм фішера йєтса
    for (int i = (int)empty.size() - 1; i > 0; i--) {
        int j = random() % (i + 1);
        Position temp = empty[i];
        empty[i] = empty[j];
        empty[j] = temp;
    }

    Player player = toMove;
    for (int i = 0; i < (int)empty.size(); i++) {
        board.place(empty[i], player);
        player = opponent(player);
    }

    if (detector->hasWon(board, Player::Red)) {
        return Player::Red;
    }
    return Player::Blue;
}

MctsStrategy::MctsStrategy(const IWinnerDetector* detector) {
    if (detector == nullptr) {
        throw std::invalid_argument("Winner detector is required");
    }
    std::random_device device;
    detector_ = detector;
    seed_ = device();
}

MctsStrategy::MctsStrategy(const IWinnerDetector* detector, unsigned int seed) {
    if (detector == nullptr) {
        throw std::invalid_argument("Winner detector is required");
    }
    detector_ = detector;
    seed_ = seed;
}

Position MctsStrategy::chooseMove(const Game& game, const TimeBudget& budget) const {
    std::vector<Position> moves = game.legalMoves();
    if (moves.empty()) {
        throw std::logic_error("There are no legal moves");
    }

    const Board& rootBoard = game.board();
    int size = rootBoard.size();

    if (rootBoard.emptyCount() == size * size) {
        return Position(1, size / 2);
    }

    std::mt19937 random(seed_);
    Player rootPlayer = game.currentPlayer();

    MctsNode* root = new MctsNode(Position(-1, -1), opponent(rootPlayer), nullptr);
    root->untried = moves;

    std::chrono::steady_clock::time_point start = std::chrono::steady_clock::now();

    while (true) {
        Board board = rootBoard;
        MctsNode* node = root;
        Player toMove = rootPlayer;

        while (node->untried.empty() && !node->children.empty()) {
            node = bestUctChild(node);
            board.place(node->move, node->player);
            toMove = opponent(node->player);
        }

        if (!node->untried.empty()) {
            int index = random() % node->untried.size();
            Position move = node->untried[index];
            node->untried[index] = node->untried.back();
            node->untried.pop_back();

            board.place(move, toMove);
            MctsNode* child = new MctsNode(move, toMove, node);
            child->untried = board.emptyPositions();
            node->children.push_back(child);

            node = child;
            toMove = opponent(toMove);
        }

        Player winner = playout(board, toMove, detector_, random);

        while (node != nullptr) {
            node->visits++;
            if (node->player == winner) {
                node->wins++;
            }
            node = node->parent;
        }

        long long elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
            std::chrono::steady_clock::now() - start).count();
        if (elapsed >= budget.milliseconds()) {
            break;
        }
    }

    MctsNode* best = root->children[0];
    for (int i = 1; i < (int)root->children.size(); i++) {
        if (root->children[i]->visits > best->visits) {
            best = root->children[i];
        }
    }
    Position result = best->move;

    deleteTree(root);
    return result;
}

bool MctsStrategy::decideSwap(const Game& game) const {
    ShortestPathStrategy helper;
    return helper.decideSwap(game);
}