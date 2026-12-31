"""Who is asking.

In the room, sign-in is a setting: `uv run lab.py signin casey.morgan`.
In production this one function reads the person from your identity provider instead.
Claude never supplies the name. It is not a tool argument.
"""
import os

from db import ROOT


def who():
    if os.environ.get("ASKING_AS"):
        return os.environ["ASKING_AS"]
    f = ROOT / ".signed-in-as"
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""
