import aiosqlite
import time
from datetime import datetime, timezone

class Database:
    def __init__(self, path: str):
        self.path = path

    async def initialize(self):
        async with aiosqlite.connect(self.path) as db:
            await db.executescript("""
            CREATE TABLE IF NOT EXISTS settings (
                guild_id INTEGER NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
                PRIMARY KEY (guild_id, key)
            );
            CREATE TABLE IF NOT EXISTS profiles (
                guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
                xp INTEGER NOT NULL DEFAULT 0, coins INTEGER NOT NULL DEFAULT 0,
                last_daily INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (guild_id, user_id)
            );
            CREATE TABLE IF NOT EXISTS warnings (
                id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL, moderator_id INTEGER NOT NULL,
                reason TEXT NOT NULL, created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_chat_user ON chat_history(guild_id, user_id, id);
            """)
            await db.commit()

    async def set_setting(self, guild_id, key, value):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("INSERT INTO settings VALUES(?,?,?) ON CONFLICT(guild_id,key) DO UPDATE SET value=excluded.value", (guild_id,key,value))
            await db.commit()

    async def get_setting(self, guild_id, key):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT value FROM settings WHERE guild_id=? AND key=?", (guild_id,key))
            row = await cur.fetchone()
            return row[0] if row else None

    async def _ensure_profile(self, db, guild_id, user_id):
        await db.execute("INSERT OR IGNORE INTO profiles(guild_id,user_id) VALUES(?,?)", (guild_id,user_id))

    async def add_xp(self, guild_id, user_id, amount):
        async with aiosqlite.connect(self.path) as db:
            await self._ensure_profile(db,guild_id,user_id)
            await db.execute("UPDATE profiles SET xp=xp+? WHERE guild_id=? AND user_id=?", (amount,guild_id,user_id))
            await db.commit()

    async def get_xp(self, guild_id, user_id):
        async with aiosqlite.connect(self.path) as db:
            await self._ensure_profile(db,guild_id,user_id)
            await db.commit()
            cur = await db.execute("SELECT xp FROM profiles WHERE guild_id=? AND user_id=?", (guild_id,user_id))
            xp = (await cur.fetchone())[0]
            return xp, int((xp // 100) ** 0.5) + 1

    async def leaderboard(self, guild_id, limit):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT user_id,xp FROM profiles WHERE guild_id=? ORDER BY xp DESC LIMIT ?", (guild_id,limit))
            rows = await cur.fetchall()
            return [(uid,xp,int((xp // 100) ** 0.5)+1) for uid,xp in rows]

    async def add_coins(self, guild_id, user_id, amount):
        async with aiosqlite.connect(self.path) as db:
            await self._ensure_profile(db,guild_id,user_id)
            await db.execute("UPDATE profiles SET coins=coins+? WHERE guild_id=? AND user_id=?", (amount,guild_id,user_id))
            await db.commit()

    async def get_coins(self, guild_id, user_id):
        async with aiosqlite.connect(self.path) as db:
            await self._ensure_profile(db,guild_id,user_id)
            await db.commit()
            cur = await db.execute("SELECT coins FROM profiles WHERE guild_id=? AND user_id=?", (guild_id,user_id))
            return (await cur.fetchone())[0]

    async def claim_daily(self, guild_id, user_id):
        now = int(time.time())
        async with aiosqlite.connect(self.path) as db:
            await self._ensure_profile(db,guild_id,user_id)
            cur = await db.execute("SELECT last_daily FROM profiles WHERE guild_id=? AND user_id=?", (guild_id,user_id))
            last = (await cur.fetchone())[0]
            if now - last < 86400:
                return None
            reward = 100
            await db.execute("UPDATE profiles SET coins=coins+?,last_daily=? WHERE guild_id=? AND user_id=?", (reward,now,guild_id,user_id))
            await db.commit()
            return reward

    async def transfer(self, guild_id, sender, receiver, amount):
        async with aiosqlite.connect(self.path) as db:
            await self._ensure_profile(db,guild_id,sender)
            await self._ensure_profile(db,guild_id,receiver)
            await db.execute("BEGIN IMMEDIATE")
            cur = await db.execute("SELECT coins FROM profiles WHERE guild_id=? AND user_id=?", (guild_id,sender))
            balance = (await cur.fetchone())[0]
            if balance < amount:
                await db.rollback()
                return False
            await db.execute("UPDATE profiles SET coins=coins-? WHERE guild_id=? AND user_id=?", (amount,guild_id,sender))
            await db.execute("UPDATE profiles SET coins=coins+? WHERE guild_id=? AND user_id=?", (amount,guild_id,receiver))
            await db.commit()
            return True

    async def add_warning(self, guild_id, user_id, moderator_id, reason):
        now = int(time.time())
        async with aiosqlite.connect(self.path) as db:
            await db.execute("INSERT INTO warnings(guild_id,user_id,moderator_id,reason,created_at) VALUES(?,?,?,?,?)", (guild_id,user_id,moderator_id,reason,now))
            cur = await db.execute("SELECT COUNT(*) FROM warnings WHERE guild_id=? AND user_id=?", (guild_id,user_id))
            count = (await cur.fetchone())[0]
            await db.commit()
            return count

    async def get_warnings(self, guild_id, user_id):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT created_at,reason FROM warnings WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 10", (guild_id,user_id))
            return await cur.fetchall()

    async def add_chat_turn(self, guild_id, user_id, prompt, answer):
        now = int(time.time())
        async with aiosqlite.connect(self.path) as db:
            await db.executemany("INSERT INTO chat_history(guild_id,user_id,role,content,created_at) VALUES(?,?,?,?,?)", [
                (guild_id,user_id,"user",prompt,now),(guild_id,user_id,"model",answer,now)
            ])
            await db.execute("""DELETE FROM chat_history WHERE guild_id=? AND user_id=? AND id NOT IN
                (SELECT id FROM chat_history WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 20)""", (guild_id,user_id,guild_id,user_id))
            await db.commit()

    async def get_chat_history(self, guild_id, user_id):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT role,content FROM chat_history WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 10", (guild_id,user_id))
            rows = await cur.fetchall()
            return list(reversed(rows))

    async def clear_chat(self, guild_id, user_id):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("DELETE FROM chat_history WHERE guild_id=? AND user_id=?", (guild_id,user_id))
            await db.commit()
