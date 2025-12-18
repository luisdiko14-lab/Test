# bot.py
# Requires: discord.py v2.4+, python-dotenv, psutil
# pip install -U discord.py python-dotenv psutil

import os
import sys
import time
import asyncio
import platform
import psutil
from datetime import timedelta
from dotenv import load_dotenv

import discord
from discord.ext import commands
from discord import app_commands

# ---------------- Config ----------------
load_dotenv()
TOKEN = os.getenv("TOKEN") or "PUT_YOUR_TOKEN_HERE"
PREFIX = "-"

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

STATUS_MAP = {
    "online": discord.Status.online,
    "dnd": discord.Status.dnd,
    "idle": discord.Status.idle,
    "invisible": discord.Status.invisible,
    "offline": discord.Status.invisible,
}


# ---------------- Helpers ----------------
async def set_presence(status_key: str, activity_text: str | None = None):
    status_key = (status_key or "").lower()
    status = STATUS_MAP.get(status_key)
    if status is None:
        raise ValueError("Invalid status")
    await bot.wait_until_ready()
    activity = discord.Game(name=activity_text) if activity_text else None
    await bot.change_presence(status=status, activity=activity)
    await asyncio.sleep(1.2)


async def restart_bot(channel: discord.abc.Messageable):
    try:
        await channel.send("🔄 **Restarting bot <a:loading:1389534119125455078>!**")
        await set_presence("invisible", activity_text="Restarting…")
        await asyncio.sleep(1)
    except Exception:
        pass
    python = sys.executable
    os.execv(python, [python] + sys.argv)


async def kill_bot(channel: discord.abc.Messageable):
    try:
        await channel.send("🔴 **Disabling Token, Turning off bot…!**")
        await set_presence("invisible", activity_text="Shutting down…")
        await asyncio.sleep(1)
    except Exception:
        pass
    await bot.close()


# ---------------- Events ----------------
@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        print(f"[READY] Synced {len(synced)} slash commands")
    except Exception as e:
        print("[READY] Slash sync failed:", e)
    print(f"[READY] Logged in as {bot.user} (id={bot.user.id})")


# ---------------- Prefix Commands ----------------
@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    content = message.content.strip()
    low = content.lower()

    async def reply_and_delete(reply_text: str):
        try:
            await message.reply(reply_text)
            await message.delete()
        except discord.Forbidden:
            await message.channel.send(reply_text + " (missing delete permissions)")
        except Exception:
            await message.channel.send(reply_text)

    # ---------- -bot log ----------
    if low == f"{PREFIX}bot log" or low == f"{PREFIX} bot log":
        if not message.author.guild_permissions.administrator:
            await reply_and_delete("🚫 Administrator permission required.")
            return
        perms = [k.replace("_", " ").title() for k, v in message.author.guild_permissions if v]
        perms_text = ", ".join(perms) if perms else "None"
        log_msg = (
            f"🧾 **Bot Command Log**\n"
            f"User: {message.author.mention} ({message.author})\n"
            f"User ID: {message.author.id}\n"
            f"Server: {message.guild.name}\n"
            f"Channel: #{message.channel.name}\n"
            f"Permissions: {perms_text}"
        )
        await reply_and_delete(log_msg)
        print(f"[LOG] Sent bot log for {message.author} in {message.guild}/{message.channel}")
        return

    # ---------- -bot stop ----------
    if low in [f"{PREFIX}bot stop", f"{PREFIX} bot stop"]:
        if not message.author.guild_permissions.administrator:
            await reply_and_delete("🚫 Administrator permission required.")
            return
        await set_presence("invisible", "Stopped (invisible)")
        await reply_and_delete("🟡 Bot stopping… (invisible mode)")
        return

    # ---------- -bot online ----------
    if low in [f"{PREFIX}bot online", f"{PREFIX} bot online"]:
        if not message.author.guild_permissions.administrator:
            await reply_and_delete("🚫 Administrator permission required.")
            return
        await set_presence("online", "Waking up…")
        await reply_and_delete("🟢 Bot online, waking up…")
        return

    # ---------- -bot start <status> ----------
    if low.startswith(f"{PREFIX}bot start") or low.startswith(f"{PREFIX} bot start"):
        if not message.author.guild_permissions.administrator:
            await reply_and_delete("🚫 Administrator permission required.")
            return
        for prefix_variant in (f"{PREFIX}bot start", f"{PREFIX} bot start"):
            if low.startswith(prefix_variant):
                status_text = content[len(prefix_variant):].strip()
                break
        else:
            status_text = ""
        if not status_text:
            await reply_and_delete("Usage: `-bot start <online|dnd|idle|invisible>`")
            return
        status = status_text.split()[0].lower()
        if status not in STATUS_MAP:
            await reply_and_delete("❌ Invalid status. Use online, dnd, idle, invisible")
            return
        await set_presence(status, "Manual start")
        await reply_and_delete(f"✅ Bot status set to **{status}**")
        return

    # ---------- -bot restart ----------
    if low in [f"{PREFIX}bot restart", f"{PREFIX} bot restart"]:
        if not message.author.guild_permissions.administrator:
            await reply_and_delete("🚫 Administrator permission required.")
            return
        await reply_and_delete("🔄 Restarting bot now...")
        asyncio.create_task(restart_bot(message.channel))
        return

    # ---------- -bot kill ----------
    if low in [f"{PREFIX}bot kill", f"{PREFIX} bot kill"]:
        if not message.author.guild_permissions.administrator:
            await reply_and_delete("🚫 Administrator permission required.")
            return
        await reply_and_delete("🔴 Shutting down bot...")
        asyncio.create_task(kill_bot(message.channel))
        return

    await bot.process_commands(message)


# ---------------- Slash Commands ----------------
# /start
@bot.tree.command(name="start", description="Set bot status")
@app_commands.describe(status="online, dnd, idle, invisible")
@app_commands.checks.has_permissions(administrator=True)
async def slash_start(interaction: discord.Interaction, status: str):
    status = status.lower()
    if status not in STATUS_MAP:
        await interaction.response.send_message("❌ Invalid status", ephemeral=True)
        return
    await set_presence(status, "Slash start")
    await interaction.response.send_message(f"✅ Bot status set to **{status}**")


# /stop
@bot.tree.command(name="stop", description="Set bot invisible")
@app_commands.checks.has_permissions(administrator=True)
async def slash_stop(interaction: discord.Interaction):
    await set_presence("invisible", "Stopped (invisible)")
    await interaction.response.send_message("🟡 Bot stopping… (invisible mode)")


# /restart
@bot.tree.command(name="restart", description="Restart the bot")
@app_commands.checks.has_permissions(administrator=True)
async def slash_restart(interaction: discord.Interaction):
    await interaction.response.send_message("🔄 Restarting bot now...")
    asyncio.create_task(restart_bot(interaction.channel))


# /kill
@bot.tree.command(name="kill", description="Shutdown the bot")
@app_commands.checks.has_permissions(administrator=True)
async def slash_kill(interaction: discord.Interaction):
    await interaction.response.send_message("🔴 Shutting down bot...")
    asyncio.create_task(kill_bot(interaction.channel))


# /logs
@bot.tree.command(name="logs", description="Send a bot command log (everyone)")
async def slash_logs(interaction: discord.Interaction):
    perms = [k.replace("_", " ").title() for k, v in interaction.user.guild_permissions if v]
    perms_text = ", ".join(perms) if perms else "None"
    log_msg = (
        f"🧾 **Bot Command Log**\n"
        f"User: {interaction.user.mention} ({interaction.user})\n"
        f"User ID: {interaction.user.id}\n"
        f"Server: {interaction.guild.name}\n"
        f"Channel: #{interaction.channel.name}\n"
        f"Permissions: {perms_text}"
    )
    await interaction.response.send_message(log_msg)


# /presence-custom
@bot.tree.command(name="presence-custom", description="Set a custom bot presence")
@app_commands.describe(text="Custom presence text")
@app_commands.checks.has_permissions(administrator=True)
async def presence_custom(interaction: discord.Interaction, text: str):
    await set_presence("online", text)
    await interaction.response.send_message(f"✅ Custom presence set: {text}")


# /specs
@bot.tree.command(name="specs", description="Show server/CPU/RAM info")
async def slash_specs(interaction: discord.Interaction):
    # RAM
    ram_total = psutil.virtual_memory().total / (1024 ** 3)
    ram_used = psutil.virtual_memory().used / (1024 ** 3)
    ram_percent = psutil.virtual_memory().percent

    # CPU
    cpu_percent = psutil.cpu_percent(interval=1)
    cpu_cores = psutil.cpu_count(logical=True)
    cpu_freq = psutil.cpu_freq()
    cpu_current = cpu_freq.current if cpu_freq else 0

    # OS
    os_name = platform.system()
    os_ver = platform.version()
    python_ver = platform.python_version()

    embed = discord.Embed(title="💻 System Specs", color=discord.Color.green())
    embed.add_field(name="RAM", value=f"{ram_used:.2f}/{ram_total:.2f} GB ({ram_percent}%)", inline=False)
    embed.add_field(name="CPU Usage", value=f"{cpu_percent}% ({cpu_cores} cores @ {cpu_current:.2f} MHz)", inline=False)
    embed.add_field(name="OS", value=f"{os_name} {os_ver}", inline=False)
    embed.add_field(name="Python", value=python_ver, inline=False)
    await interaction.response.send_message(embed=embed)


# ---------------- Console Loading ----------------
def console_loading_bar(total_seconds: int = 11, steps: int = 10):
    step_seconds = total_seconds / steps
    for i in range(1, steps + 1):
        percent = int((i / steps) * 100)
        bar = "#" * i + "-" * (steps - i)
        print(f"[INIT] Initializing [{bar}] {percent}%")
        time.sleep(step_seconds)
    print("[INIT] Initialization complete. Starting bot...")


# ---------------- Entrypoint ----------------
if __name__ == "__main__":
    console_loading_bar()
    bot.run(TOKEN)
