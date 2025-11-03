# test_kafka_integration.py
from pathlib import Path
import json
import logging
import asyncio
import datetime as dt
import sqlite3
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from test_functions import load_funcs

ROOT = Path(__file__).resolve().parents[1]
TASK_PATH = ROOT / 'services' / 'task_manager' / 'main.py'
SCHED_PATH = ROOT / 'services' / 'scheduler' / 'main.py'


def setup_db():
    engine = create_engine(
        'sqlite:///:memory:',
        future=True,
        connect_args={"detect_types": sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES},
    )
    with engine.begin() as conn:
        conn.execute(text('''
            CREATE TABLE events(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT,
                created_by INTEGER,
                assignee_id INTEGER,
                chat_id INTEGER,
                description TEXT,
                context TEXT,
                event_time TIMESTAMP,
                remind_at TIMESTAMP,
                status TEXT,
                created_at TIMESTAMP
            )
        '''))
    Session = sessionmaker(engine, expire_on_commit=False)
    return Session


def test_save_event_inserts_task():
    Session = setup_db()
    save_event = load_funcs(
        TASK_PATH,
        ['save_event'],
        {'Session': Session, 'text': text, 'json': json}
    )[0]

    event = {
        'type': 'task',
        'description': 'Demo',
        'chat_id': 1,
        'created_by': 2,
        'assignee_id': None,
        'context': None,
        'event_time': None,
        'remind_at': None,
        'status': 'active'
    }
    save_event(event)
    with Session() as s:
        row = s.execute(text('SELECT description FROM events')).one()
        assert row[0] == 'Demo'


class DummyButton:
    def __init__(self, text, callback_data):
        self.text = text
        self.callback_data = callback_data


class DummyMarkup:
    def __init__(self, inline_keyboard):
        self.inline_keyboard = inline_keyboard


class DummyBot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, parse_mode=None, reply_markup=None):
        self.sent.append((chat_id, text))


def test_remind_events_sends_message():
    Session = setup_db()
    now = dt.datetime.now(dt.UTC)
    with Session() as s:
        s.execute(text('''
            INSERT INTO events (type, description, chat_id, remind_at, status)
            VALUES ('task', 'Check', 1, :ra, 'active')
        '''), {'ra': now - dt.timedelta(minutes=1)})
        s.commit()

    bot = DummyBot()
    remind_events = load_funcs(
        SCHED_PATH,
        ['remind_events'],
        {
            'Session': Session,
            'bot': bot,
            'text': text,
            'dt': dt,
            'logging': logging,
            'InlineKeyboardMarkup': DummyMarkup,
            'InlineKeyboardButton': DummyButton
        }
    )[0]

    asyncio.run(remind_events())

    assert len(bot.sent) == 1
    assert 'Напоминание' in bot.sent[0][1]
    with Session() as s:
        status = s.execute(text('SELECT status FROM events')).scalar()
        assert status == 'notified'

