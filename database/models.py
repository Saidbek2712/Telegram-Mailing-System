import aiosqlite
from config import config

async def create_admin(telegram_user_id: int, name: str, password_hash: str) -> bool:
    async with aiosqlite.connect(config.DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO admins (telegram_user_id, name, password_hash) VALUES (?, ?, ?)",
                (telegram_user_id, name, password_hash)
            )
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False

async def get_admin() -> dict | None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM admins LIMIT 1") as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

async def create_user(user_id: int, username: str | None, full_name: str | None) -> bool:
    async with aiosqlite.connect(config.DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO users (user_id, username, full_name) VALUES (?, ?, ?)",
                (user_id, username, full_name)
            )
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False

async def get_all_users() -> list[dict]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users") as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def get_all_users_with_schedule_status() -> list[dict]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('''
            SELECT u.*, 
                   CASE WHEN d.id IS NOT NULL THEN 1 ELSE 0 END as has_schedule 
            FROM users u
            LEFT JOIN daily_schedules d ON u.user_id = d.user_id
        ''') as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def get_user(user_id: int) -> dict | None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

async def add_notification(user_id: int, message: str, send_time: str) -> int:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO notifications (user_id, message, send_time) VALUES (?, ?, ?)",
            (user_id, message, send_time)
        )
        await db.commit()
        return cursor.lastrowid

async def get_pending_notifications() -> list[dict]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM notifications WHERE status = 'pending'") as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def mark_notification_sent(notification_id: int):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute("UPDATE notifications SET status = 'sent' WHERE id = ?", (notification_id,))
        await db.commit()

async def add_or_update_daily_schedule(user_id: int, message: str, send_time: str) -> bool:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute('''
            INSERT INTO daily_schedules (user_id, message, send_time)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                message = excluded.message,
                send_time = excluded.send_time
        ''', (user_id, message, send_time))
        await db.commit()
        return True

async def get_daily_schedules() -> list[dict]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM daily_schedules") as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def get_user_schedule(user_id: int) -> dict | None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM daily_schedules WHERE user_id = ?", (user_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

