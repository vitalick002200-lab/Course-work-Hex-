from ai.player import Player


class RemotePlayer(Player):
    # оппонент по мережі його ходи приходять з Connection і застосовуються
    # в GameController.poll тому take_turn нічого не робить

    def accepts_ui_input(self):
        return False

    def is_remote(self):
        return True

    def take_turn(self, controller):
        pass
