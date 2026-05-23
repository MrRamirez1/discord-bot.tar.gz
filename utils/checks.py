import database as db


async def check_and_set_cooldown(user_id: int, action: str, cooldown_seconds: float) -> float | None:
    """Check if a user is on cooldown. Returns remaining seconds or None if not on cooldown."""
    remaining = await db.check_cooldown(user_id, action)
    if remaining is not None:
        return remaining
    await db.set_cooldown(user_id, action, cooldown_seconds)
    return None


def format_cooldown(seconds: float) -> str:
    if seconds >= 3600:
        hours = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        return f"{hours}ч {mins}м"
    if seconds >= 60:
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins}м {secs}с"
    return f"{int(seconds)}с"
