"""The message being signed: stabilisation of the letters and editing."""
from .recognition import THRESHOLD

STABLE = 3       # a letter is written when seen this many times in a row
MAX_LENGTH = 120


class Session:
    def __init__(self):
        self.message = ""
        self.reset()

    def reset(self):
        """Forgets the letters seen before."""
        self._written = None
        self._candidate = None
        self._seen = 0

    def feed(self, letter, confidence):
        """One photo result -> the status shown in the panel."""
        if letter is None:
            self.reset()
            return "Show your hand to the camera (whole hand visible, good light)."
        percent = round(confidence * 100)
        if confidence < THRESHOLD:
            self._seen = 0
            return f"Not sure (maybe {letter}, {percent}%). Hold the sign still."
        self._seen = self._seen + 1 if letter == self._candidate else 1
        self._candidate = letter
        if letter == self._written:
            return f"Written: {letter}. Change the sign, or lower your hand to repeat it."
        if self._seen >= STABLE:
            self._written = letter
            self.message = (self.message + letter)[:MAX_LENGTH]
            return f"Written: {letter} ({percent}%)"
        return f"Seen: {letter} ({percent}%). Hold it..."

    def edit(self, action):
        if action == "space":
            if self.message and not self.message.endswith(" "):
                self.message = (self.message + " ")[:MAX_LENGTH]
        elif action == "delete":
            self.message = self.message[:-1]
        elif action == "clear":
            self.message = ""
        else:
            raise ValueError(f"unknown action: {action}")
        self._written = None
