import os
import asyncio
import logging
import time
from pathlib import Path
from collections import defaultdict

import discord
from discord.ext import commands
from dotenv import load_dotenv

from bot.command_parser import parse_poster_command, ParseError

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
ALLOWED_CHANNEL_IDS = [
    int(c) for c in os.getenv("ALLOWED_CHANNEL_IDS", "").split(",") if c.strip()
]
REQUIRED_ROLE = os.getenv("REQUIRED_ROLE", "").strip()

# Rate limit: seconds a user must wait between poster requests
RATE_LIMIT_SECONDS = int(os.getenv("RATE_LIMIT_SECONDS", "15"))

OUTPUT_DIR = Path(__file__).parent.parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# --- Logging ----------------------------------------------------------------
LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "bot.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("ksk-bot")

# --- Per-user rate limit tracker --------------------------------------------
_last_request: dict[int, float] = defaultdict(float)

HELP_TEXT = """**KSK Poster Bot**

**Generate a poster:**
```
!poster [template]
product_key | before_price | current_price | unit
...
```
Templates: `regular`  `vegetables`  `pork`  `special_offers`

**Example:**
```
!poster pork
pork_chops | 3.950 | 3.650 | KG
pork_leg_cube | 3.500 | 3.200 | KG
pork_belly_slab | 3.500 | 2.900 | KG
```
- Leave `before_price` blank to skip the strikethrough line.
- `unit` is optional — falls back to product default.

**Other commands:**
`!products` — list all product keys grouped by template
`!products pork` — filter by template
`!help_poster` — show this message
"""

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)


# ---------------------------------------------------------------------------
# Permission & rate-limit guards
# ---------------------------------------------------------------------------

def _check_channel(ctx: commands.Context) -> bool:
    return not ALLOWED_CHANNEL_IDS or ctx.channel.id in ALLOWED_CHANNEL_IDS


def _check_role(ctx: commands.Context) -> bool:
    if not REQUIRED_ROLE:
        return True
    return REQUIRED_ROLE in [r.name for r in getattr(ctx.author, "roles", [])]


def _check_rate(user_id: int) -> float:
    """Return 0 if OK to proceed, or seconds remaining if rate-limited."""
    elapsed = time.monotonic() - _last_request[user_id]
    remaining = RATE_LIMIT_SECONDS - elapsed
    return max(0.0, remaining)


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

@bot.event
async def on_ready():
    log.info("KSK Poster Bot online — %s (%s)", bot.user, bot.user.id)
    await bot.change_presence(activity=discord.Activity(
        type=discord.ActivityType.watching, name="!poster | !help_poster"
    ))


@bot.event
async def on_command_error(ctx: commands.Context, error: commands.CommandError):
    if isinstance(error, commands.CommandNotFound):
        return
    log.error("Unhandled command error: %s", error)
    raise error


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

@bot.command(name="poster")
async def poster_cmd(ctx: commands.Context, *, body: str = ""):
    if not _check_channel(ctx):
        return
    if not _check_role(ctx):
        await ctx.send("You don't have permission to use this command.")
        return

    wait = _check_rate(ctx.author.id)
    if wait > 0:
        await ctx.send(f"Please wait **{wait:.0f}s** before generating another poster.")
        return

    if not body.strip():
        await ctx.send("Missing content. Use `!help_poster` to see usage.")
        return

    async with ctx.typing():
        try:
            template_type, entries = parse_poster_command(body)
        except ParseError as e:
            await ctx.send(f"**Error:**\n{e}")
            return

        log.info("Poster request from %s: template=%s products=%d",
                 ctx.author, template_type, len(entries))

        _last_request[ctx.author.id] = time.monotonic()

        from generator.poster_generator import generate_poster
        try:
            output_paths, overflow_warning = await asyncio.get_event_loop().run_in_executor(
                None, generate_poster, template_type, entries
            )
        except Exception as e:
            log.error("Generation failed: %s", e)
            await ctx.send(f"**Generation error:** {e}")
            return

        # Phase 4: warn about overflow/pagination before sending images
        if overflow_warning:
            await ctx.send(f"> {overflow_warning}")

        pages = len(output_paths)
        label = f"`{template_type}` · {len(entries)} product(s)"

        for i, path in enumerate(output_paths):
            page_label = f"{label} (page {i + 1}/{pages})" if pages > 1 else label
            await ctx.send(page_label, file=discord.File(str(path)))
            try:
                path.unlink()
            except Exception:
                pass

        log.info("Poster sent: %s, %d page(s)", template_type, pages)


@bot.command(name="products")
async def products_cmd(ctx: commands.Context, template: str = ""):
    if not _check_channel(ctx):
        return

    import json
    config_path = Path(__file__).parent.parent / "config" / "products.json"
    with open(config_path, encoding="utf-8") as f:
        registry = json.load(f)["products"]

    if template:
        template = template.lower()
        filtered = {k: v for k, v in registry.items() if v["template"] == template}
        if not filtered:
            valid = sorted({v["template"] for v in registry.values()})
            await ctx.send(f"No products for `{template}`. Valid templates: {', '.join(valid)}")
            return
    else:
        filtered = registry

    grouped: dict[str, list[str]] = {}
    for key, val in filtered.items():
        grouped.setdefault(val["template"], []).append(key)

    lines = [f"**{len(filtered)} product(s) registered**"]
    for t in sorted(grouped):
        keys = sorted(grouped[t])
        lines.append(f"\n**{t}** ({len(keys)})")
        lines.extend(f"  `{k}`" for k in keys)

    # Discord message limit: 2000 chars — chunk if needed
    pages, chunk = [], []
    for line in lines:
        chunk.append(line)
        if len("\n".join(chunk)) > 1800:
            pages.append("\n".join(chunk[:-1]))
            chunk = [chunk[-1]]
    if chunk:
        pages.append("\n".join(chunk))

    for page in pages:
        await ctx.send(page)


@bot.command(name="help_poster")
async def help_cmd(ctx: commands.Context):
    if not _check_channel(ctx):
        return
    await ctx.send(HELP_TEXT)
