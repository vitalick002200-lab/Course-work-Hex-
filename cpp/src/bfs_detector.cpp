#include "hex/bfs_detector.h"

#include <algorithm>

bool BfsDetector::hasWon(const Board& board, Player player) const {
    return !winningPath(board, player).empty();
}

std::vector<Position> BfsDetector::winningPath(const Board& board, Player player) const {
    int size  = board.size();
    Cell mine = Cell::Blue;
    if (player == Player::Red) {
        mine = Cell::Red;
    }

    std::vector<int> parent(size * size, -2);

    std::vector<int> queue;

    for (int i = 0; i < size; ++i) {
        Position start(0, i);
        if(player == Player::Blue) {
            start = Position(i, 0);
        }
        if (board.at(start) == mine) {
            int number = start.row() * size + start.col();
            parent[number] = -1;
            queue.push_back(number);
        } 
    }

    int head = 0;
    while(head < (int)queue.size()) {
        int current = queue[head];
        head++;
        Position pos = Position(current / size, current % size);

        bool atEnd = false;
        if (player == Player::Red && pos.row() == size - 1) {
            atEnd = true;
        } else if (player == Player::Blue && pos.col() == size - 1) {
            atEnd = true;
        }

        if (atEnd) {
            std::vector<Position> path;
            int node = current;
            while (node != -1) {
                path.push_back(Position(node / size, node % size));
                node = parent[node];
            }
            std::reverse(path.begin(), path.end());
            return path;
        }

        std::vector<Position> around = board.neighbors(pos);
        for (int i = 0; i < (int)around.size(); i++) {
            int number = around[i].row() * size + around[i].col();
            if (board.at(around[i]) == mine && parent[number] == -2) {
                parent[number] = current;
                queue.push_back(number);
            }
        }
    }
    return std::vector<Position>();
}