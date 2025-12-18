# bot_server.py
from flask import Flask, request, jsonify
from flask_cors import CORS
import asyncio
import threading
import discord
from discord.ext import commands
from environs import Env
import psutil
import platform

# ---------------- ENV ----------------
env = Env()
env.read_env()
TOKEN = env.str("TOKEN", "")

# ---------------- Bot Setup ----------------
PREFIX = "-"
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix=PREFIX, intents=intents)

STATUS_MAP = {
    "online": discord.Status.online,
    "dnd": discord.Status.dnd,
    "idle": discord.Status.idle,
    "invisible": discord.Status.invisible,
}

# ---------------- Bot Helpers ----------------
async def set_presence(status, activity=None):
    status_obj = STATUS_MAP.get(status.lower(), discord.Status.online)
    activity_obj = discord.Game(name=activity) if activity else None
    await bot.change_presence(status=status_obj, activity=activity_obj)

logs = []

async def send_log(msg):
    logs.append(msg)
    if len(logs) > 100:
        logs.pop(0)
    print(msg)

# ---------------- Flask App ----------------
app = Flask(__name__)
CORS(app)

@app.route("/command", methods=["POST"])
def command():
    data = request.json
    action = data.get("action")
    status = data.get("status")
    presence = data.get("presence")

    async def handle():
        if action == "start":
            await set_presence(status)
            await send_log(f"Bot started with status {status}")
        elif action == "stop":
            await set_presence("invisible")
            await send_log("Bot stopped (invisible)")
        elif action == "restart":
            await send_log("Bot restarting...")
        elif action == "kill":
            await send_log("Bot killed")
            await bot.close()
        elif action == "presence":
            await set_presence("online", presence)
            await send_log(f"Custom presence set: {presence}")
    asyncio.run_coroutine_threadsafe(handle(), bot.loop)
    return jsonify({"status": "ok"})

@app.route("/logs")
def get_logs():
    return jsonify({"logs": logs})

@app.route("/set_token", methods=["POST"])
def set_token():
    global TOKEN
    TOKEN = request.json.get("token", "")
    return jsonify({"status": "token set"})

# ---------------- Run Bot in Thread ----------------
def run_bot():
    asyncio.run(bot.start(TOKEN))

threading.Thread(target=run_bot).start()
app.run(host="0.0.0.0", port=5000)
