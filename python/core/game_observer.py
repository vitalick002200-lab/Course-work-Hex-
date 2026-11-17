class GameObserver():
    # паттер Observer (віджет інтерфейсу)

    def on_game_changed(self, event):
        # виконується коли GameController розкидує GameEvent
        raise NotImplementedError("on_game_changed is not implemented")