"""Everything the panel knows, and what each event of the page changes."""
import base64
import time

from . import drawing, gloss, ui
from .captions import CaptionTracker
from .session import Session


def b64(data):
    return base64.b64encode(data).decode()


class State:
    def __init__(self, recognizer, clock=time.monotonic):
        self.recognizer = recognizer
        self.clock = clock
        self.session = Session()
        self.captions = CaptionTracker(clock)
        self.camera = self.signing = self.listening = self.collapsed = False
        self.show = True
        self.status = "Python server connected."
        self.listen_status = ui.STOPPED
        self.heard, self.partial = [], ""
        self.spelled = []   # last sentence, for "Replay"
        self.queue = []     # (letter, end time) being shown
        self._overlay = None

    # ---------- events ----------

    def handle(self, event):
        """Returns what the page must now show."""
        kind = str(event.get("type"))
        action = getattr(self, f"on_{kind}", None)
        if action is None:
            raise LookupError(kind)
        letters = action(event)
        answer = {"view": ui.panel(self), "signing": self.signing, "listening": self.listening}
        if kind == "start":
            answer["style"] = ui.STYLE
            self._overlay = None
        text = self.session.message if self.show else ""
        if text != self._overlay:
            self._overlay = text
            answer["overlay"] = b64(drawing.overlay(text))
        if letters:
            answer["hand"] = b64(drawing.animation(letters))
        return answer

    def on_start(self, event):
        self.signing = self.listening = False
        self.listen_status = ui.STOPPED

    def on_camera(self, event):
        self.camera = bool(event["on"])
        if not self.camera:
            self.signing = False

    def on_click(self, event):
        button = event["id"]
        if button == "sign":
            self.signing = not self.signing and self.camera
            self.session.reset()
            self.status = "Watching your signs..." if self.signing else "Stopped."
        elif button == "listen":
            self.listening = not self.listening
            self.listen_status = "Looking for the captions..." if self.listening else ui.STOPPED
            self.partial = ""
        elif button in ("space", "delete", "clear"):
            self.session.edit(button)
        elif button == "show":
            self.show = not self.show
        elif button == "collapse":
            self.collapsed = not self.collapsed
        elif button == "replay":
            self.queue = []
            return self.spell(self.spelled)
        else:
            raise ValueError(f"unknown button: {button}")

    def on_photo(self, event):
        if self.signing:
            letter, confidence = self.recognizer(base64.b64decode(event["image"]))
            self.status = self.session.feed(letter, confidence)

    def on_captions(self, event):
        if not self.listening:
            return None
        if "state" in event:
            self.listen_status = ui.CAPTION_STATES[event["state"]]
        finals, self.partial = self.captions.update(event.get("items", []))
        letters = []
        for sentence in finals:
            if gloss.is_noise(sentence["text"]):
                continue
            speaker, text = sentence["speaker"], sentence["text"]
            self.heard = (self.heard + [f"{speaker}: {text}" if speaker else text])[-3:]
            for word in gloss.plan(text):
                letters += word["letters"] + [" "]
        if letters:
            self.spelled = letters
            return self.spell(letters)

    def spell(self, letters):
        """The new letters after those not shown yet (at most about 40 seconds)."""
        now = self.clock()
        waiting = [letter for letter, end in self.queue if end > now]
        letters = (waiting + list(letters))[-60:]
        end, self.queue = now, []
        for letter in letters:
            end += (drawing.PAUSE_MS if letter == " " else drawing.LETTER_MS) / 1000
            self.queue.append((letter, end))
        return letters
