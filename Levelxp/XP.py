import discord
from discord.ext import commands
import random
import sqlite3
import time

# ===== CONFIG =====
GUILD_ID =   # your server ID
XP_COOLDOWN = 10

# ===== BOT SETUP =====
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ===== DATABASE =====
conn = sqlite3.connect("xp.db")
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    xp INTEGER,
    level INTEGER
)
""")

conn.commit()

# ===== COOLDOWN =====
cooldowns = {}

# ===== LEVEL CALC =====
def get_level(xp):
    return xp // 50

def get_user(user_id):
    c.execute("SELECT xp, level FROM users WHERE user_id = ?", (user_id,))
    result = c.fetchone()

    if result is None:
        c.execute("INSERT INTO users VALUES (?, ?, ?)", (user_id, 0, 0))
        conn.commit()
        return 0, 0

    return result

def update_user(user_id, xp, level):
    c.execute("""
    INSERT INTO users (user_id, xp, level)
    VALUES (?, ?, ?)
    ON CONFLICT(user_id)
    DO UPDATE SET xp = ?, level = ?
    """, (user_id, xp, level, xp, level))

    conn.commit()

# ===== ROLE REWARDS =====
level_roles = {
    5: 1513251560006746233,
    10: 1513251759752216758,
    15: 1513251835572519072,
    25: 1513252358203904101,
    35: 1513252506451312801,
    50: 1513252705571835914,
    75: 1513253816785703023,
    100: 1513253935496827082,
    150: 1513254046616649788
}

async def give_roles(member, level):
    for lvl, role_id in level_roles.items():
        role = discord.utils.get(member.guild.roles, id=role_id)

        if role and level >= lvl:
            if role not in member.roles:
                await member.add_roles(role)

# ===== XP SYSTEM =====
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if not message.guild or message.guild.id != GUILD_ID:
        return

    user_id = str(message.author.id)
    now = time.time()

    # cooldown
    if user_id in cooldowns and now - cooldowns[user_id] < XP_COOLDOWN:
        await bot.process_commands(message)
        return

    cooldowns[user_id] = now

    xp, level = get_user(user_id)

    xp += random.randint(5, 15)
    new_level = get_level(xp)

    if new_level > level:
        level = new_level

        await message.channel.send(
            f"{message.author.mention} reached **Level {level}**!"
        )

        await give_roles(message.author, level)

    update_user(user_id, xp, level)

    await bot.process_commands(message)

# ===== !level COMMAND =====
@bot.command()
async def level(ctx):
    xp, lvl = get_user(str(ctx.author.id))

    await ctx.send(
        f"**{ctx.author.name}**\nLevel: {lvl}\nXP: {xp}"
    )

# ===== RUN BOT =====
bot.run("")
