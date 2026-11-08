#pragma once

enum class Player { Red, Blue };

enum class Cell {Empty, Red, Blue};

inline Player opponent(Player player) {
    if (player == Player::Red) {
        return Player::Blue;
    }
    return Player::Red;
}

class Position {
private:
    int row_;
    int col_;

public:
    Position(int row, int col){
        row_ = row;
        col_ = col;
    }    

    int row() const { return row_; }
    int col() const { return col_; }

    bool operator==(const Position& other) const {
        return row_ == other.row_ && col_ == other.col_;
    }
};