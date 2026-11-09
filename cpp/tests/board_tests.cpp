#include <iostream>
#include <stdexcept>
#include <vector>

#include "C:\Course-work-Hex-\Course-work-Hex-\cpp\include\hex\board.h"

int failures = 0;

void check(bool ok, const char* name) {
    if (!ok) {
        std::cout << "FAILED: " << name << "\n";
        failures++; 
    }
}

bool contains(const std::vector<Position>& list, const Position& pos) {
    for (int i = 0; i < (int)list.size(); i++) {
        if (list[i] == pos) {
            return true;
        }
    }

    return false;
}

void testNewBoard() {
    Board board(7);
    check(board.size() == 7, "size");
    check(board.emptyCount() == 49, "all cells are empty");
    check(board.emptyPositions().size() == 49, "empty positions");
}

void testWrongSize() {
    bool thrown = false;
    try {
        Board board(0);
    } catch (const std::invalid_argument&) {
        thrown = true;
    }
    check (thrown, "size 0 is rejected");

    thrown = false;
    try {
        Board board(100);
    } catch (const std::invalid_argument&) {
        thrown = true;
    }
    check(thrown, "size 100 is rejected");
}

void testBounds() {
    Board board(7);
    check(board.inBounds(Position(0, 0)), "in bounds (0, 0)");
    check(board.inBounds(Position(6, 6)), "in bounds (6, 6)");
    check(!board.inBounds(Position(-1, 0)), "out of bounds (-1, 0)");
    check(!board.inBounds(Position(0, 7)), "out of bounds (0, 7)");

    bool thrown = false;
    try {
        board.at(Position(7, 0));
    } catch (const std::out_of_range&) {
        thrown = true;
    }
    check(thrown, "at() outside the board throws");
}

void testPlaceAndClear() {
    Board board(7);
    board.place(Position(3, 4), Player::Red);
    board.place(Position(0, 0), Player::Blue);
    check(board.at(Position(3, 4)) == Cell::Red, "red stone");
    check(board.at(Position(0, 0)) == Cell::Blue, "blue stone");
    check(board.emptyCount() == 47, "two cells taken");

    bool thrown = false;
    try {
        board.place(Position(3, 4), Player::Blue);
    } catch (const std::invalid_argument&) {
        thrown = true;
    }
    check(thrown, "placing on an occupied cell throws");
    check(board.at(Position(3, 4)) == Cell::Red, "occupied cell not changed");

    board.clear(Position(3, 4));
    check(board.isEmpty(Position(3, 4)), "clear");
    check(board.emptyCount() == 48, "one cell freed");
}

void testNeighbors() {
    Board board(7);
    
    std::vector<Position> inner = board.neighbors(Position(3, 3));
    check(inner.size() == 6, "inner cell has 6 neighbors");
    check(contains(inner, Position(2, 3)), "neighbor (2, 3)");
    check(contains(inner, Position(2, 4)), "neighbor (2, 4)");
    check(contains(inner, Position(3, 2)), "neighbor (3, 2)");
    check(contains(inner, Position(3, 4)), "neighbor (3, 4)");
    check(contains(inner, Position(4, 2)), "neighbor (4, 2)");
    check(contains(inner, Position(4, 3)), "neighbor (4, 3)");

    check(board.neighbors(Position(0, 0)).size() == 2, "corner (0, 0)");
    check(board.neighbors(Position(0, 6)).size() == 3, "corner (0, 6)");
    check(board.neighbors(Position(6, 0)).size() == 3, "corner (6, 0)");
    check(board.neighbors(Position(6, 6)).size() == 2, "corner (6, 6)");

    check(board.neighbors(Position(0, 3)).size() == 4, "top edge (0, 3)");
    check(board.neighbors(Position(3, 0)).size() == 4, "left edge (3, 0)");
}

void testNeighborsAreMutual() {
    Board board(11);
    bool allMutual = true;
    for (int row = 0; row < 11; row++){
        for (int col = 0; col < 11; col++) {
            Position a(row, col);
            std::vector<Position> list = board.neighbors(a);
            for (int i = 0; i < (int)list.size(); i++) {
                if (!contains(board.neighbors(list[i]), a)) {
                    allMutual = false;
                }
            }
        }
    }
    check(allMutual, "neighbors are mutual");
}

void testEquality() {
    Board a(5);
    Board b(5);
    check(a == b, "empty boards are equal");
    a.place(Position(1, 1), Player::Red);
    check(!(a == b), "different boards)");
    b.place(Position(1, 1), Player::Red);
    check(a == b, "equal again");
}

void testOpponent() {
    check(opponent(Player::Red) == Player::Blue, "opponent of red");
    check(opponent(Player::Blue) == Player::Red, "opponent of blue");
}

int main() {
    testNewBoard();
    testWrongSize();
    testBounds();
    testPlaceAndClear();
    testNeighbors();
    testNeighborsAreMutual();
    testEquality();
    testOpponent();

    if (failures == 0) {
        std::cout << "All tests passed\n";
        return 0;
    }

    return 1;
}