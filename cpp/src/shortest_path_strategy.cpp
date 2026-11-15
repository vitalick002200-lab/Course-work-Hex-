#include "hex/shortest_path_strategy.h"

#include <cstdlib>
#include <stdexcept>
#include "vector"

static const int INFINITE_DISTANCE = 1000;

static int shortestDistance(const Board& board, Player player) {
    int size = board.size();
    Cell mine = Cell::Blue;
    Cell theirs = Cell::Red;
    if (player == Player::Red) {
        mine = Cell::Red;
        theirs = Cell::Blue;
    }

    std::vector<int> dist(size * size, INFINITE_DISTANCE);
    std::vector<int> done(size * size, 0);

    for (int i = 0; i < size; i++){
        Position start(0, i);
        if (player == Player::Blue) {
            start = Position(i, 0);
        }
        Cell cell = board.at(start);
        if (cell == theirs) {
            continue;
        }
        int cost = 1;
        if (cell == mine) {
            cost = 0;
        }
        dist[start.row() * size + start.col()] = cost;
    }

    for (int step = 0; step < size * size; step++) {
        int current = -1;
        for (int i = 0; i < size * size; i++) {
            if (done[i] == 0 && dist[i] < INFINITE_DISTANCE) {
                if (current == -1 || dist[i] < dist[current]) {
                    current = i;
                }
            }
        }
        if (current == -1) {
            break;
        }
        done[current] = 1;

        Position pos(current / size, current % size);
        std::vector<Position> around = board.neighbors(pos);
        for (int i = 0; i < (int)around.size(); i++) {
            Cell cell = board.at(around[i]);
            if (cell == theirs) {
                continue;
            }
            int cost = 1;
            if (cell == mine) {
                cost = 0;
            }
            int number = around[i].row() * size + around[i].col();
            if (dist[current] + cost < dist[number]) {
                dist[number] = dist[current] + cost;
            }
        }
    }

    int best = INFINITE_DISTANCE;
    for (int i = 0; i < size; i++) {
        Position end(size - 1, i);
        if (player == Player::Blue) {
            end = Position(i, size - 1);
        }
        int number = end.row() * size + end.col();
        if (dist[number] < best) {
            best = dist[number];
        }
    }
    return best;
}

static int centerDistance(const Board& board, const Position& pos) {
    int mid = (board.size() - 1) / 2;
    return std::abs(pos.row() - mid) + std::abs(pos.col() - mid);
}

Position ShortestPathStrategy::chooseMove(const Game& game, const TimeBudget&) const {
    std::vector<Position> moves = game.legalMoves();
    if (moves.empty()) {
        throw std::logic_error("There are no legal moves");
    }

    Board board = game.board();
    int size = board.size();

    if (board.emptyCount() == size * size) {
        return Position(1, size / 2);
    }

    Player me = game.currentPlayer();
    Player other = opponent(me);

    Position best = moves[0];
    int bestScore = -100000;
    int bestCenter = 100000;

    for (int i = 0; i < (int)moves.size(); i++) {
        board.place(moves[i], me);
        int myDist = shortestDistance(board, me);
        int otherDist = shortestDistance(board, other);
        board.clear(moves[i]);

        int score = otherDist - myDist;
        if (myDist == 0) {
            score = 10000;
        }
        int center = centerDistance(board, moves[i]);

        if (score > bestScore || (score == bestScore && center < bestCenter)) {
            best = moves[i];
            bestScore = score;
            bestCenter = center;
        }
    }
    return best;
}

bool ShortestPathStrategy::decideSwap(const Game& game) const {
    if (!game.canSwap()) {
        return false;
    }

    const Board& board = game.board();
    int size = board.size();
    int limit = size / 4;

    for (int row = 0; row < size; row++) {
        for (int col = 0; col < size; col++) {
            Position pos(row, col);
            if (!board.isEmpty(pos)) {
                int mid = (size - 1) / 2;
                return std::abs(row - mid) <= limit && std::abs(col - mid) <= limit;
            }
        }
    }
    return false;

}