from typing import Optional

START = "start"      # хост повідомляє розмір дошки
MOVE = "move"        # камінь у клітинку
SWAP = "swap"        # обмін
REQUEST = "request"  # запит скасувати або повторити хід
ANSWER = "answer"    # відповідь на запит
TIMEOUT = "timeout"  # у того, хто надіслав, вийшов час (він програв)

KINDS = [START, MOVE, SWAP, REQUEST, ANSWER, TIMEOUT]

class NetMessage:
    # одне повідомлення мережевого протоколу, поля публічні і їх читає ObjectMapper
    # неіснуючі ж для виду повідомлення поля дорівнюють none

    kind: str
    row: Optional[int]
    col: Optional[int]
    size: Optional[int]
    action: Optional[str]
    accepted: Optional[bool]
    seconds: Optional[int]

    def __init__(self, kind, row=None, col=None, size=None, action=None, accepted=None, seconds=None):
        self.kind = kind
        self.row = row
        self.col = col
        self.size = size
        self.action = action
        self.accepted = accepted
        self.seconds = seconds