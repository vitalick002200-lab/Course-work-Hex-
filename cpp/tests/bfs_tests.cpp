#include <cstdlib>
#include <iostream>
#include <vector>

#include "hex/bfs_detector.h"

int failures = 0;

void check(bool ok, const char* name) {
    if (!ok) {
        std::cout << "FAILED: " << name << "\n";
        failures++;     
    }
}

bool isNeighbor(const Board& board, const Position& a, const Position& b) {
    std::vector<Position> list = board.neighbors(a);
    for (int i = 0; i < (int)list.size(); i++) {
        if (list[i] == b) {
            return true;

        }
    }
    return false;
}

void testEmptyBoard() {
    Board board(5);
    BfsDetector detector;
    check(!detector.hasWon(board, Player::Red), "empty board has no winner (red)");
    check(!detector.hasWon(board, Player::Blue), "empty board has no winner (blue)");
    check(detector.winningPath(board, Player::Red).empty(), "empty board has no winning path (red)");
}

void testRedColumn() {
    Board board(5);
    BfsDetector detector;
    for (int row = 0; row <5; row++) {
        board.place(Position(row, 2), Player::Red);
    }
    check(detector.hasWon(board, Player::Red), "red column wins");
    check(!detector.hasWon(board, Player::Blue), "red column does not win for blue");
    check(detector.winningPath(board, Player::Red).size() == 5, "red column has winning path of length 5");
}

void testBrokenLine() {
    Board board(5);
    BfsDetector detector;
    for (int row = 0; row < 5; row++) {
        if (row != 2) {
            board.place(Position(row, 2), Player::Red);
        }
    }
    check(!detector.hasWon(board, Player::Red), "broken red column does not win");
}

void testHexAdjacency() {
    Board board(3);
    BfsDetector detector;
    board.place(Position(0, 0), Player::Red);
    board.place(Position(1, 1), Player::Red);
    board.place(Position(2, 2), Player::Red);
    check(!detector.hasWon(board, Player::Red), "anti-diagonal wins");

    Board other(3);
    other.place(Position(0, 0), Player::Red);
    other.place(Position(1, 1), Player::Red);
    other.place(Position(2, 2), Player::Red);
    check(!detector.hasWon(other, Player::Red), "main diagonal does not win");
}

void testShortestPath() {
    Board board(5);
    BfsDetector detector;
    for (int row = 0; row < 5; row++) {
        board.place(Position(row, 0), Player::Red);
    }
    board.place(Position(0, 1), Player::Red);
    board.place(Position(1, 1), Player::Red);
    check(detector.winningPath(board, Player::Red).size() == 5, "shortest path is chosen");
}

void testFullBoardHasExactlyOneWinner() {
    BfsDetector detector;
    srand(1);
    int sizes[3] = {3, 7, 11};
    for (int s = 0; s < 3; s++) {
        int size = sizes[s];
        Board board(size);
        for (int row = 0; row < size; row++) {
            for (int col = 0; col < size; col++) {
                if (rand() % 2 == 0) {
                    board.place(Position(row, col), Player::Red);
                } else {
                    board.place(Position(row, col), Player::Blue);
                }
            }
        }
        bool red = detector.hasWon(board, Player::Red);
        bool blue = detector.hasWon(board, Player::Blue);
        check(red != blue, "full board has exactly one winner");

        Player winner = Player::Blue;
        Cell winnerCell = Cell::Blue;
        if (red) {
            winner = Player::Red;
            winnerCell = Cell::Red;
        }
        std::vector<Position> path = detector.winningPath(board, winner);
        bool pathIsOk = !path.empty();
        for (int i = 0; i < (int)path.size(); i++) {
            if (board.at(path[i]) != winnerCell) {
                pathIsOk = false;
            }
            if (i > 0 && !isNeighbor(board, path[i - 1], path[i])) {
                pathIsOk = false;
            }
        }
        check(pathIsOk, "winning path is a chain of neighbors valid");
    }
}

int main() {
    testEmptyBoard();
    testRedColumn();
    testBrokenLine();
    testHexAdjacency();
    testShortestPath();
    testFullBoardHasExactlyOneWinner();

    if (failures == 0) {
        std::cout << "PASSED ALL TESTS\n";
        return 0;
    } else {
        std::cout << "FAILED " << failures << " TESTS\n";
    }

    return 1;
}