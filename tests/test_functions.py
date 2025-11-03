# test_functions.py

from pathlib import Path
import ast
import json
import types
import logging
import datetime as dt
import traceback

ROOT = Path(__file__).resolve().parents[1]

NLP_PATH = ROOT / 'services' / 'nlp' / 'main.py'
BOT_PATH = ROOT / 'services' / 'bot' / 'main.py'


def load_funcs(path, names, extra_globals=None):
    source = Path(path).read_text()
    tree = ast.parse(source)
    body = [
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name in names
    ]
    mod = ast.Module(body=body, type_ignores=[])
    ns = {}
    if extra_globals:
        ns.update(extra_globals)
    exec(compile(mod, path, 'exec'), ns)
    return [ns[name] for name in names]


def make_openai(resp_text=None, raise_error=False):
    class DummyChat:
        class completions:
            @staticmethod
            def create(**kwargs):
                if raise_error:
                    raise RuntimeError('fail')
                return types.SimpleNamespace(
                    choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=resp_text))]
                )
    return types.SimpleNamespace(chat=DummyChat)


def test_parse_event_valid():
    openai = make_openai('{"type":"task","description":"Test"}')
    parse_event = load_funcs(
        NLP_PATH,
        ['make_prompt', 'parse_event'],
        {'openai': openai, 'json': json, 'logging': logging, 'dt': dt, 'conf': {'openai': {'model': 'm'}}}
    )[1]
    event = parse_event('hi')
    assert event['type'] == 'task'
    assert event['description'] == 'Test'
    assert 'assignee_name' in event
    assert 'remind_at' in event


def test_parse_event_null():
    openai = make_openai('null')
    parse_event = load_funcs(
        NLP_PATH,
        ['make_prompt', 'parse_event'],
        {'openai': openai, 'json': json, 'logging': logging, 'dt': dt, 'conf': {'openai': {'model': 'm'}}}
    )[1]
    assert parse_event('x') is None


def test_parse_event_error():
    openai = make_openai(raise_error=True)
    parse_event = load_funcs(
        NLP_PATH,
        ['make_prompt', 'parse_event'],
        {'openai': openai, 'json': json, 'logging': logging, 'dt': dt, 'conf': {'openai': {'model': 'm'}}}
    )[1]
    assert parse_event('x') is None


def test_ask_llm_success():
    openai = make_openai('answer')
    ask_llm = load_funcs(
        BOT_PATH,
        ['ask_llm'],
        {'openai': openai, 'logging': logging, 'conf': {'openai': {'model': 'm'}}, 'traceback': traceback}
    )[0]
    assert ask_llm('q') == 'answer'


def test_ask_llm_error():
    openai = make_openai(raise_error=True)
    ask_llm = load_funcs(
        BOT_PATH,
        ['ask_llm'],
        {'openai': openai, 'logging': logging, 'conf': {'openai': {'model': 'm'}}, 'traceback': traceback}
    )[0]
    resp = ask_llm('q')
    assert 'Не могу сейчас' in resp
