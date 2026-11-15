#pragma once

#include <stdexcept>

class TimeBudget {
private:
    int milliseconds_;

public:
    TimeBudget(int milliseconds) {
        if (milliseconds < 0) {
            throw std::invalid_argument("Time budget cannot be negative");
        }
        milliseconds_ = milliseconds;
    }

    int milliseconds() const {return milliseconds_; }
};