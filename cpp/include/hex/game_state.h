#pragma once

#include "hex/types.h"

class Game;

enum StateId {
    STATE_OPENING = 0,
    STATE_SWAP_CHOICE = 1,
    STATE_PLAYING = 2,
    STATE_FINISHED = 3
};

class GameState {
public:
    virtual ~GameState() {}

    virtual void play (Game& game, const Position& pos) = 0;
    virtual void swap(Game& game) = 0;
    virtual int id() const = 0;

    virtual bool canSwap() const {
        return false;
    }
};

class OpeningState : public GameState {
public:
    void play(Game& gmae, const Position& pos) override;
    void swap(Game& game) override;
    int id() const override;
};

class SwapChoiceState : public GameState {
public:
    void play(Game& game, const Position& pos) override;
    void swap(Game& game) override;
    int id() const override;
    bool canSwap() const override;
};

class PlayingState : public GameState {
public:
    void play(Game& game, const Position& pos) override;
    void swap(Game& game) override;
    int id() const override;
};

class FinishedState : public GameState {
public:
    void play (Game& game, const Position& pos) override;
    void swap(Game& game) override;
    int id() const override;
};