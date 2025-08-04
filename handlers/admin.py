from aiogram import Router, types, F
from core.constants import BOT_ADMIN_ID
from models.user import User

router = Router()

@router.message(F.text.startswith("/adduser"))
async def add_user_command(message: types.Message, session):
    if message.from_user.id != BOT_ADMIN_ID:
        await message.answer("⛔️ Только администратор может добавлять пользователей.")
        return

    parts = message.text.split()
    if len(parts) < 2:
        await message.answer("Используй: /adduser <user_id>")
        return

    user_id = int(parts[1])
    # По желанию можно добавить username, full_name из Telegram, если есть в чате

    # Проверяем, есть ли уже
    existing = await session.get(User, user_id)
    if existing:
        await message.answer("Пользователь уже зарегистрирован.")
        return

    user = User(
        user_id=user_id,
        username=None,
        full_name=None
    )
    session.add(user)
    await session.commit()
    await message.answer(f"✅ Пользователь {user_id} добавлен.")
