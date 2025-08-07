# services/bot/handlers/help.py
from __future__ import annotations
from aiogram import Router, types
from aiogram.filters import Command, CommandStart
from aiogram.enums import ParseMode
from sqlalchemy.ext.asyncio import AsyncSession

from core.constants import build_help_text
from core.constants import HELP_TEXT, HELP_TEXT_ADMIN
from core.constants import BOT_BRAND

# Если у тебя есть BOT_ADMIN_ID в core/constants.py — импортни:
try:
    from core.constants import BOT_ADMIN_ID  # type: ignore
except Exception:
    BOT_ADMIN_ID = None  # fallback

router = Router(name="help")

@router.message(CommandStart())
async def cmd_start(m: types.Message):
    is_admin = (BOT_ADMIN_ID is not None and m.from_user and m.from_user.id == BOT_ADMIN_ID)
    await m.answer(build_help_text(is_admin=is_admin), parse_mode=ParseMode.HTML, disable_web_page_preview=True)

@router.message(Command("help"))
async def cmd_help(m: types.Message):
    is_admin = (BOT_ADMIN_ID is not None and m.from_user and m.from_user.id == BOT_ADMIN_ID)
    await m.answer(build_help_text(is_admin=is_admin), parse_mode=ParseMode.HTML, disable_web_page_preview=True)


