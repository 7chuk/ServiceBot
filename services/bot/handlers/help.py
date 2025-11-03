# services/bot/handlers/help.py
from __future__ import annotations
from aiogram import Router, types
from aiogram.filters import Command, CommandStart
from aiogram.enums import ParseMode
from core.constants import build_help_text, BOT_ADMIN_ID

router = Router(name="help")

@router.message(CommandStart())
async def cmd_start(m: types.Message):
    is_admin = (m.from_user and m.from_user.id == BOT_ADMIN_ID)
    await m.answer(build_help_text(is_admin=is_admin), parse_mode=ParseMode.HTML, disable_web_page_preview=True)

@router.message(Command("help"))
async def cmd_help(m: types.Message):
    is_admin = (m.from_user and m.from_user.id == BOT_ADMIN_ID)
    await m.answer(build_help_text(is_admin=is_admin), parse_mode=ParseMode.HTML, disable_web_page_preview=True)
