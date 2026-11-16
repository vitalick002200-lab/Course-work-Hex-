from ai.player import Player

class HumanPlayer(Player):
    # клас людського гравця, ходи будуть іти з інтерфейсу

    def accepts_ui_input(self):
        return True

    def take_turn(self, controller):        
        # чекаємо на інпут гравця
        pass