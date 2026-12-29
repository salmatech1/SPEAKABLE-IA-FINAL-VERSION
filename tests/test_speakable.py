"""Tests:  python -m unittest discover tests"""
import base64
import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))

from speakable import drawing, gloss  # noqa: E402
from speakable.app import App, make_server  # noqa: E402
from speakable.captions import CaptionTracker, new_words  # noqa: E402
from speakable.recognition import LetterRecognizer, preprocess  # noqa: E402
from speakable.session import Session  # noqa: E402
from speakable.state import State  # noqa: E402
from training.evaluate import evaluate  # noqa: E402
from training.extract import extract  # noqa: E402
from training.train import compare  # noqa: E402


def hand():
    return np.random.default_rng(0).uniform(0.2, 0.8, (21, 3))


def picture(data):
    return Image.open(io.BytesIO(base64.b64decode(data) if isinstance(data, str) else data))


class Logic(unittest.TestCase):
    def test_preprocessing(self):
        a = preprocess(hand(), "Right").reshape(21, 3)
        b = preprocess(hand() * 2 + 0.1, "Left").reshape(21, 3)
        np.testing.assert_allclose(a[:, 0], -b[:, 0], atol=1e-5)

    def test_letters_and_editing(self):
        session = Session()
        for _ in range(8):
            session.feed("A", 0.9)
        self.assertEqual(session.message, "A")
        session.feed(None, 0)
        for _ in range(3):
            session.feed("A", 0.9)
        session.edit("space")
        session.edit("space")
        self.assertEqual(session.message, "AA ")
        session.edit("delete")
        session.edit("clear")
        self.assertEqual(session.message, "")

    def test_sentences_and_captions(self):
        self.assertEqual([i["label"] for i in gloss.plan("Hello, how are you?")], ["HELLO", "HOW", "YOU"])
        self.assertTrue(gloss.is_noise("uh huh"))
        self.assertEqual(new_words("Hello how", "Hello how are you"), "are you")
        self.assertEqual(new_words("Hello how are you", "are you doing today"), "doing today")
        now = [0.0]
        tracker = CaptionTracker(clock=lambda: now[0])
        items = [{"id": 1, "speaker": "Sam", "text": "hello"}]
        self.assertEqual(tracker.update(items), ([], "hello"))
        now[0] = 2.0
        self.assertEqual(tracker.update(items)[0], [{"speaker": "Sam", "text": "hello"}])


class Drawing(unittest.TestCase):
    def test_every_letter_has_its_own_picture(self):
        pictures = {drawing.hand_picture(letter).tobytes() for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
        self.assertEqual(len(pictures), 26)

    def test_animation_shows_double_letters(self):
        image = picture(drawing.animation("LL"))
        self.assertTrue(image.is_animated)
        self.assertEqual(image.n_frames, 2)

    def test_overlay(self):
        self.assertIsNone(picture(drawing.overlay("")).getbbox())
        self.assertIsNotNone(picture(drawing.overlay("HELLO " * 30)).getbbox())


class Panel(unittest.TestCase):
    def test_from_signing_to_listening(self):
        now = [0.0]
        state = State(lambda image: ("B", 0.9), clock=lambda: now[0])
        self.assertIn("style", state.handle({"type": "start"}))
        state.handle({"type": "camera", "on": True})
        self.assertTrue(state.handle({"type": "click", "id": "sign"})["signing"])
        for _ in range(3):
            answer = state.handle({"type": "photo", "image": ""})
        self.assertEqual(state.session.message, "B")
        self.assertIn("overlay", answer)
        self.assertFalse(state.handle({"type": "camera", "on": False})["signing"])
        state.handle({"type": "click", "id": "listen"})
        event = {"type": "captions", "state": "on", "items": [{"id": 1, "speaker": "Sam", "text": "hi"}]}
        self.assertNotIn("hand", state.handle(event))
        now[0] = 2.0
        answer = state.handle(event)
        self.assertIn("hand", answer)
        self.assertIn("Sam: hi", [entry["text"] for entry in answer["view"]])
        self.assertIn("hand", state.handle({"type": "click", "id": "replay"}))


class Server(unittest.TestCase):
    """The real models behind the real HTTP server."""

    @classmethod
    def setUpClass(cls):
        cls.recognizer = LetterRecognizer()
        cls.server = make_server(App(cls.recognizer), port=0)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.recognizer.close()

    def post(self, body, origin=None, path="/event"):
        headers = {"Origin": origin} if origin else {}
        request = urllib.request.Request(self.url + path, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(request) as response:
            return json.load(response)

    def test_photo_without_hand(self):
        buffer = io.BytesIO()
        Image.new("RGB", (320, 240), (128, 128, 128)).save(buffer, "JPEG")
        self.post({"type": "start"}, "chrome-extension://abc")
        self.post({"type": "camera", "on": True})
        self.post({"type": "click", "id": "sign"})
        answer = self.post({"type": "photo", "image": base64.b64encode(buffer.getvalue()).decode()})
        self.assertIn("Show your hand", str(answer["view"]))
        self.assertEqual(len(self.recognizer.letters), 24)

    def test_refused_requests(self):
        for body, origin, path, code in (({"type": "start"}, "https://example.com", "/event", 403),
                                         ({"type": "start"}, None, "/nothing", 404),
                                         ({"type": "nothing"}, None, "/event", 404),
                                         ({"type": "camera"}, None, "/event", 400)):
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.post(body, origin, path)
            self.assertEqual(error.exception.code, code)
            error.exception.close()


class Training(unittest.TestCase):
    """On made-up data: checks the code, says nothing about the model's quality."""

    def test_extract_compare_evaluate(self):
        rng = np.random.default_rng(0)
        shapes = {letter: rng.uniform(0, 1, (21, 3)) for letter in "ABC"}
        with tempfile.TemporaryDirectory() as folder:
            for letter in shapes:
                (Path(folder) / letter).mkdir()
                for i in range(30):
                    (Path(folder) / letter / f"{i}.jpg").touch()
            features, labels = extract(
                folder, lambda path: (shapes[path.parent.name] + rng.normal(0, 0.005, (21, 3)), "Right"))
        results = compare(features, labels)
        _, names, matrix, _ = evaluate(results["SVM"][2], features, labels)
        self.assertEqual(names, ["A", "B", "C"])
        self.assertEqual(int(matrix.sum()), 18)


if __name__ == "__main__":
    unittest.main()
