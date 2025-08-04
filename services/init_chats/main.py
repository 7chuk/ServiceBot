import os
import asyncpg
import asyncio

CHATS = [
    {
        "id": int(os.environ["TELEGRAM_MAIN_CHAT_ID"]),
        "title": "Основной чат",
        "profile": "общий",
    },
    {
        "id": int(os.environ["TELEGRAM_HEAD_CHAT_ID"]),
        "title": "Руководство",
        "profile": "руководство",
    },
    {
        "id": int(os.environ["TELEGRAM_PM_CHAT_ID"]),
        "title": "Project Manager",
        "profile": "project_manager",
    },
    {
        "id": int(os.environ["TELEGRAM_BILD_ID"]),
        "title": "Строительство/Бригадиры",
        "profile": "строительство",
    },
    {
        "id": int(os.environ["TELEGRAM_PROJECT_CHAT_ID"]),
        "title": "Проектный отдел",
        "profile": "проектирование",
    },
    {
        "id": int(os.environ["TELEGRAM_COWORK_CHAT_ID"]),
        "title": "Общий чат",
        "profile": "общий",
    },
]

async def main():
    conn = await asyncpg.connect(
        host=os.environ.get("POSTGRES_HOST", "postgres"),
        port=os.environ.get("POSTGRES_PORT", 5432),
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        database=os.environ["POSTGRES_DB"],
    )
    for chat in CHATS:
        await conn.execute(
            """
            INSERT INTO chats (id, title, profile)
            VALUES ($1, $2, $3)
            ON CONFLICT (id) DO UPDATE SET title=$2, profile=$3
            """,
            chat["id"], chat["title"], chat["profile"]
        )
        print(f"[init_chats] Добавлен/обновлён чат: {chat['title']} ({chat['id']}) [{chat['profile']}]")
    await conn.close()

if __name__ == "__main__":
    asyncio.run(main())
