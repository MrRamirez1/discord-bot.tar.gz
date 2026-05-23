import aiosqlite
import time
from typing import Optional

DB_PATH = "economy.db"


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db() -> None:
    db = await get_db()
    try:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT NOT NULL DEFAULT '',
                balance INTEGER NOT NULL DEFAULT 100,
                xp INTEGER NOT NULL DEFAULT 0,
                level INTEGER NOT NULL DEFAULT 1,
                voice_time INTEGER NOT NULL DEFAULT 0,
                last_daily REAL NOT NULL DEFAULT 0,
                daily_streak INTEGER NOT NULL DEFAULT 0,
                wins INTEGER NOT NULL DEFAULT 0,
                losses INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_user INTEGER NOT NULL,
                to_user INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS custom_roles (
                role_id INTEGER PRIMARY KEY,
                guild_id INTEGER NOT NULL,
                creator_id INTEGER NOT NULL,
                owner_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                color INTEGER NOT NULL DEFAULT 0,
                price INTEGER NOT NULL DEFAULT 0,
                for_sale INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS voice_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                joined_at REAL NOT NULL,
                left_at REAL DEFAULT NULL
            );

            CREATE TABLE IF NOT EXISTS cooldowns (
                user_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                expires_at REAL NOT NULL,
                PRIMARY KEY (user_id, action)
            );
        """)
        await db.commit()
    finally:
        await db.close()


async def ensure_user(user_id: int, username: str = "") -> dict:
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        if row is None:
            now = time.time()
            await db.execute(
                "INSERT INTO users (user_id, username, balance, created_at) VALUES (?, ?, 100, ?)",
                (user_id, username, now),
            )
            await db.commit()
            cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            row = await cursor.fetchone()
        return dict(row)
    finally:
        await db.close()


async def get_user(user_id: int) -> Optional[dict]:
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


async def update_balance(user_id: int, amount: int) -> int:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (amount, user_id),
        )
        await db.commit()
        cursor = await db.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        return row["balance"]
    finally:
        await db.close()


async def get_balance(user_id: int) -> int:
    user = await get_user(user_id)
    return user["balance"] if user else 0


async def add_xp(user_id: int, xp_amount: int) -> tuple[int, int, bool]:
    """Returns (new_xp, new_level, leveled_up)."""
    db = await get_db()
    try:
        await db.execute(
            "UPDATE users SET xp = xp + ? WHERE user_id = ?",
            (xp_amount, user_id),
        )
        await db.commit()
        cursor = await db.execute("SELECT xp, level FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        xp = row["xp"]
        level = row["level"]
        xp_needed = level * 100
        leveled_up = False
        while xp >= xp_needed:
            xp -= xp_needed
            level += 1
            leveled_up = True
            xp_needed = level * 100
        await db.execute(
            "UPDATE users SET xp = ?, level = ? WHERE user_id = ?",
            (xp, level, user_id),
        )
        await db.commit()
        return xp, level, leveled_up
    finally:
        await db.close()


async def record_transaction(from_user: int, to_user: int, amount: int, reason: str) -> None:
    db = await get_db()
    try:
        await db.execute(
            "INSERT INTO transactions (from_user, to_user, amount, reason, created_at) VALUES (?, ?, ?, ?, ?)",
            (from_user, to_user, amount, reason, time.time()),
        )
        await db.commit()
    finally:
        await db.close()


async def update_wins(user_id: int) -> None:
    db = await get_db()
    try:
        await db.execute("UPDATE users SET wins = wins + 1 WHERE user_id = ?", (user_id,))
        await db.commit()
    finally:
        await db.close()


async def update_losses(user_id: int) -> None:
    db = await get_db()
    try:
        await db.execute("UPDATE users SET losses = losses + 1 WHERE user_id = ?", (user_id,))
        await db.commit()
    finally:
        await db.close()


async def update_voice_time(user_id: int, minutes: int) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE users SET voice_time = voice_time + ? WHERE user_id = ?",
            (minutes, user_id),
        )
        await db.commit()
    finally:
        await db.close()


async def set_daily(user_id: int, streak: int) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE users SET last_daily = ?, daily_streak = ? WHERE user_id = ?",
            (time.time(), streak, user_id),
        )
        await db.commit()
    finally:
        await db.close()


async def get_top_users(field: str, limit: int = 10) -> list[dict]:
    allowed_fields = {"balance", "voice_time", "wins", "xp", "level"}
    if field not in allowed_fields:
        return []
    db = await get_db()
    try:
        cursor = await db.execute(
            f"SELECT * FROM users ORDER BY {field} DESC LIMIT ?",
            (limit,),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        await db.close()


async def check_cooldown(user_id: int, action: str) -> Optional[float]:
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT expires_at FROM cooldowns WHERE user_id = ? AND action = ?",
            (user_id, action),
        )
        row = await cursor.fetchone()
        if row and row["expires_at"] > time.time():
            return row["expires_at"] - time.time()
        return None
    finally:
        await db.close()


async def set_cooldown(user_id: int, action: str, seconds: float) -> None:
    db = await get_db()
    try:
        await db.execute(
            "INSERT OR REPLACE INTO cooldowns (user_id, action, expires_at) VALUES (?, ?, ?)",
            (user_id, action, time.time() + seconds),
        )
        await db.commit()
    finally:
        await db.close()


async def create_custom_role(
    role_id: int, guild_id: int, creator_id: int, name: str, color: int, price: int
) -> None:
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO custom_roles
            (role_id, guild_id, creator_id, owner_id, name, color, price, for_sale, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)""",
            (role_id, guild_id, creator_id, creator_id, name, color, price, time.time()),
        )
        await db.commit()
    finally:
        await db.close()


async def get_custom_role(role_id: int) -> Optional[dict]:
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM custom_roles WHERE role_id = ?", (role_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


async def get_roles_for_sale(guild_id: int) -> list[dict]:
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM custom_roles WHERE guild_id = ? AND for_sale = 1",
            (guild_id,),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        await db.close()


async def set_role_for_sale(role_id: int, price: int) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE custom_roles SET for_sale = 1, price = ? WHERE role_id = ?",
            (price, role_id),
        )
        await db.commit()
    finally:
        await db.close()


async def transfer_role(role_id: int, new_owner_id: int) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE custom_roles SET owner_id = ?, for_sale = 0 WHERE role_id = ?",
            (new_owner_id, role_id),
        )
        await db.commit()
    finally:
        await db.close()


async def update_username(user_id: int, username: str) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE users SET username = ? WHERE user_id = ?",
            (username, user_id),
        )
        await db.commit()
    finally:
        await db.close()


async def start_voice_session(user_id: int, guild_id: int) -> None:
    db = await get_db()
    try:
        await db.execute(
            "INSERT INTO voice_sessions (user_id, guild_id, joined_at) VALUES (?, ?, ?)",
            (user_id, guild_id, time.time()),
        )
        await db.commit()
    finally:
        await db.close()


async def end_voice_session(user_id: int, guild_id: int) -> Optional[int]:
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT id, joined_at FROM voice_sessions WHERE user_id = ? AND guild_id = ? AND left_at IS NULL ORDER BY joined_at DESC LIMIT 1",
            (user_id, guild_id),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        duration_minutes = int((time.time() - row["joined_at"]) / 60)
        await db.execute(
            "UPDATE voice_sessions SET left_at = ? WHERE id = ?",
            (time.time(), row["id"]),
        )
        await db.commit()
        return duration_minutes
    finally:
        await db.close()
