import logging
from datetime import datetime
import discord
from discord import app_commands
from discord.ext import commands, tasks

from config import load_config
from database import init_db, get_quest, save_quest, deactivate_missing, active_quests
from quest_source import QuestSource

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("quest-scanner")

config = load_config()
source = QuestSource(config.source_url)
bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())

def relative_time(value):
    if not value:
        return "Unknown"
    try:
        return f"<t:{int(datetime.fromisoformat(value).timestamp())}:R>"
    except Exception:
        return value

def make_embed(q):
    embed = discord.Embed(title="🟢 " + q["name"], color=discord.Color.green())
    embed.add_field(name="🎮 Game", value=q.get("game") or "Unknown", inline=True)
    embed.add_field(name="🌍 Country", value=q.get("country_name") or q.get("country_code") or "Unknown", inline=True)
    embed.add_field(name="⏳ Expires", value=relative_time(q.get("ends_at")), inline=True)
    if q.get("reward"):
        embed.add_field(name="🎁 Reward", value=str(q["reward"])[:1024], inline=False)
    if q.get("url"):
        embed.add_field(name="🔗 Quest", value=f"[Open Quest]({q['url']})", inline=False)
    return embed

async def perform_scan():
    quests = await source.fetch()
    active = [q for q in quests if q["active"]]
    await deactivate_missing([q["id"] for q in active])
    now = datetime.utcnow().isoformat()
    new = []
    for q in active:
        old = await get_quest(q["id"])
        q["first_seen"] = old["first_seen"] if old else now
        await save_quest(q, now)
        if old is None:
            new.append(q)
    if config.channel_id and new:
        channel = bot.get_channel(config.channel_id)
        if channel:
            for q in new:
                await channel.send(embed=make_embed(q))
    log.info("Scan complete: active=%s new=%s", len(active), len(new))

@tasks.loop(seconds=900)
async def scanner():
    try:
        await perform_scan()
    except Exception:
        log.exception("Scanner error")

@scanner.before_loop
async def before_scanner():
    await bot.wait_until_ready()
    scanner.change_interval(seconds=config.scan_interval)

@bot.event
async def setup_hook():
    await init_db()
    if config.guild_id:
        guild = discord.Object(id=config.guild_id)
        bot.tree.copy_global_to(guild=guild)
        await bot.tree.sync(guild=guild)
    else:
        await bot.tree.sync()
    scanner.start()

@bot.event
async def on_ready():
    log.info("Logged in as %s", bot.user)

@bot.tree.command(name="quests", description="Show active quests")
@app_commands.describe(country="ISO country code, e.g. KR", game="Optional game name")
async def quests(interaction, country=None, game=None):
    rows = await active_quests(10, country, game)
    if not rows:
        await interaction.response.send_message("No active quests found.", ephemeral=True)
        return
    await interaction.response.defer()
    for row in rows:
        await interaction.followup.send(embed=make_embed(dict(row)))

@bot.tree.command(name="scan", description="Run a scan now")
async def scan(interaction):
    await interaction.response.defer(ephemeral=True)
    try:
        await perform_scan()
        await interaction.followup.send("✅ Scan completed.", ephemeral=True)
    except Exception:
        log.exception("Manual scan failed")
        await interaction.followup.send("❌ Scan failed. Check Render Logs.", ephemeral=True)

@bot.tree.command(name="status", description="Show scanner status")
async def status(interaction):
    await interaction.response.send_message(
        f"🤖 Status: `{('running' if scanner.is_running() else 'stopped')}`\n"
        f"Interval: `{config.scan_interval}s`", ephemeral=True
    )

bot.run(config.token)
