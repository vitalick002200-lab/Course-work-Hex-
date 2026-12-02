from typing import Optional

START = "start"      # хост повідомляє розмір дошки
MOVE = "move"        # камінь у клітинку
SWAP = "swap"        # обмін
REQUEST = "request"  # запит скасувати або повторити хід
ANSWER = "answer"    # відповідь на запит

KINDS = [START, MOVE, SWAP, REQUEST, ANSWER]


class NetMessage:
    # одне повідомлення мережевого протоколу, поля публічні і їх читає ObjectMapper
    # неіснуючі ж для виду повідомлення поля дорівнюють none

    kind: str
    row: Optional[int]
    col: Optional[int]
    size: Optional[int]
    action: Optional[str]
    accepted: Optional[bool]

    def __init__(self, kind, row=None, col=None, size=None, action=None, accepted=None):
        self.kind = kind
        self.row = row
        self.col = col
        self.size = size
        self.action = action
        self.accepted = accepted