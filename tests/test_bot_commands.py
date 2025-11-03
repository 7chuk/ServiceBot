# test_bot_commands.py

import types  # needed for SimpleNamespace
import asyncio
from pathlib import Path
from test_functions import load_funcs

BOT_PATH = Path(__file__).resolve().parents[1] / 'services' / 'bot' / 'main.py'

class DummyMessage(types.SimpleNamespace):
    def __init__(self, text):
        super().__init__(text=text, chat=types.SimpleNamespace(id=1),
                         from_user=types.SimpleNamespace(id=1, username='u'),
                         date=types.SimpleNamespace(isoformat=lambda: ''))
    async def reply(self, *a, **kw):
        self._replied = True
        self._payload = (a, kw)

def test_ping():
    msg = DummyMessage("/ping")
    cmd_ping = load_funcs(BOT_PATH, ['cmd_ping'])[0]
    asyncio.run(cmd_ping(msg))
    assert getattr(msg, '_replied', False)

def test_health():
    msg = DummyMessage("/health")
    # monkey‑patch heavy deps
    cmd_health = load_funcs(
        BOT_PATH,
        ['cmd_health'],
        {
            'Session': types.SimpleNamespace,  # skip DB
            'openai': types.SimpleNamespace(chat=types.SimpleNamespace(
                completions=types.SimpleNamespace(create=lambda **k: None))),
            'producer': types.SimpleNamespace(produce=lambda *a, **k: None,
                                              flush=lambda: None),
            'conf': {'kafka': {'topics': {'tasks': 't'}}, 'openai': {'model': 'm'}},
            'text': lambda x: x,
            'json': types.SimpleNamespace(dumps=lambda *a, **k: '{}'),
            'time': types.SimpleNamespace(time=lambda: 0)
        }
    )[0]
    asyncio.run(cmd_health(msg))
    assert getattr(msg, '_replied', False)
