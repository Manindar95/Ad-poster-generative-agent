import os
import sys
from dotenv import load_dotenv

load_dotenv()

if not os.getenv("DISCORD_TOKEN"):
    sys.exit("ERROR: DISCORD_TOKEN is not set. Copy .env.example to .env and fill in your token.")

from bot.discord_bot import bot

if __name__ == "__main__":
    bot.run(os.getenv("DISCORD_TOKEN"))
