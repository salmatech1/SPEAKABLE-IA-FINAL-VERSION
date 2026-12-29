"""The panel shown in Google Meet, described in Python.

The page only creates one element per entry and reports the clicks.
"""
STYLE = """
:host { all: initial; }
* { box-sizing: border-box; font-family: Arial, sans-serif; }
.panel { position: fixed; z-index: 2147483646; top: 12px; right: 12px; width: 340px;
  max-height: calc(100vh - 110px); overflow-y: auto; background: #f8fafc; color: #111827;
  border-radius: 16px; box-shadow: 0 8px 30px rgb(0 0 0 / .45); padding: 12px; }
h1 { font-size: 18px; margin: 0 0 6px; color: #0b3d91; }
h2 { font-size: 14px; margin: 14px 0 6px; color: #374151; }
p { font-size: 14px; margin: 6px 0; }
button { font-size: 15px; font-weight: 700; border-radius: 10px; border: 2px solid #0b3d91;
  background: #fff; color: #0b3d91; padding: 8px 12px; margin: 4px 4px 0 0; cursor: pointer; }
button.main { display: block; width: 100%; margin-right: 0; background: #0b3d91; color: #fff; padding: 12px; }
button.active { background: #b91c1c; border-color: #b91c1c; }
button:disabled { opacity: .5; }
.message { font-size: 26px; font-weight: 800; background: #fff; border: 1px solid #cbd5e1;
  border-radius: 10px; padding: 8px; overflow-wrap: anywhere; }
.heard { font-size: 20px; font-weight: 700; color: #0b3d91; }
.note { font-size: 12px; color: #4b5563; }
.error { color: #b91c1c; }
img:not([src]) { display: none; }
img { display: block; margin: 8px auto; border-radius: 12px; }
"""

CAPTION_STATES = {
    "on": "Listening: Google Meet captions are on.",
    "waiting": "Captions are on. Waiting for someone to speak (in English).",
    "off": 'Turning on the captions... If they stay off, click "CC" at the bottom of Meet.',
    "no-button": 'Captions not found. Click "CC" (Turn on captions) at the bottom of Meet.',
}
STOPPED = 'Not listening. Click "Start listening".'


def item(ident, tag, text="", cls="", **extra):
    return {"id": ident, "tag": tag, "text": text, "cls": cls, **extra}


def panel(state):
    """The whole panel for the current state."""
    head = [item("title", "h1", "SpeakAble AI"),
            item("collapse", "button", "Show" if state.collapsed else "Hide")]
    if state.collapsed:
        return head
    signing, listening = state.signing, state.listening
    view = head + [
        item("h-signs", "h2", "MY SIGNS → PARTICIPANTS"),
        item("camera", "p", "Camera on" if state.camera else "Camera off in Meet",
             "" if state.camera else "error"),
        item("message", "p", state.session.message or "...", "message"),
        item("status", "p", state.status),
        item("sign", "button", "Stop signing" if signing else "Start signing",
             "main active" if signing else "main", disabled=not (state.camera or signing)),
        item("space", "button", "Space"),
        item("delete", "button", "Delete"),
        item("clear", "button", "Clear"),
        item("show", "button", f"Text in video: {'ON' if state.show else 'OFF'}"),
        item("help", "p", "Hold each letter still. Lower your hand between two identical letters. "
             "Your own Meet preview is mirrored; others read the text normally.", "note"),
        item("h-listen", "h2", "PARTICIPANTS → ME"),
        item("listen", "button", "Stop listening" if listening else "Start listening",
             "main active" if listening else "main"),
        item("listen-status", "p", state.listen_status),
    ]
    view += [item(f"heard-{i}", "p", line, "heard") for i, line in enumerate(state.heard)]
    view += [item("partial", "p", state.partial, "note"), item("hand", "img")]
    if state.spelled:
        view.append(item("replay", "button", "Replay in ASL"))
    return view
