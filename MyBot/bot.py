import discord
from discord.ext import commands, tasks
from discord.ui import View, Button, Modal, TextInput, Select
import json
import random
from pathlib import Path
from datetime import datetime
import asyncio

TOKEN = "MTQ4MjM5NTg3NDI4MDczODk3OA.GEpQah.9wEdwqgezhLHUbEB7aZ5WjO5x-eSFplfq_Zkbs"

BASE = Path(__file__).parent

with open(BASE / "games.json", "r", encoding="utf-8") as f:
    GAMES = json.load(f)

FAQ = {
    "How do I open a ticket?": "Click the search button, choose a game, and create a ticket.",
    "Are scripts included in the files?": "Yes! Full scripts are included, both server-side and local.",
    "Who responds?": "The Support team."
}

GAME_PASS_URL = "https://www.roblox.com/game-pass/1733165761/Game"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

product_channel_id = None


def search_games(query: str):
    q = query.lower().strip()
    if not q:
        return GAMES[:25]
    return [game for game in GAMES if q in game["name"].lower()][:25]


async def ensure_ticket_system(guild: discord.Guild):
    category = discord.utils.get(guild.categories, name="TICKETS")
    if category is None:
        category = await guild.create_category("TICKETS")

    support_role = discord.utils.get(guild.roles, name="Support")
    if support_role is None:
        support_role = await guild.create_role(name="Support")

    return category, support_role


def create_game_embed(game: dict):
    embed = discord.Embed(
        title=f"🎮 {game['name']}",
        description=(
            "╭━━━━━━━━━━━━━━━━━━━━╮\n"
            "💎 **Type:** Full Scripts\n"
            "📦 **Status:** Available\n"
            "🛠️ **Support:** Enabled\n"
            "💰 **Price:** `399 Robux`\n"
            "╰━━━━━━━━━━━━━━━━━━━━╯\n\n"
            "Click the button below to create a ticket."
        ),
        color=0x5865F2,
        timestamp=datetime.utcnow()
    )

    if game.get("icon"):
        embed.set_thumbnail(url=game["icon"])
        embed.set_image(url=game["icon"])

    embed.set_footer(text="Game Catalog")
    return embed


async def create_game_ticket(interaction: discord.Interaction, game_name: str):
    guild = interaction.guild
    user = interaction.user

    category, support_role = await ensure_ticket_system(guild)

    for ch in category.text_channels:
        if ch.name == f"ticket-{user.name.lower()}":
            if not interaction.response.is_done():
                return await interaction.response.send_message(
                    f"❌ You already have an open ticket: {ch.mention}",
                    ephemeral=True
                )
            return await interaction.followup.send(
                f"❌ You already have an open ticket: {ch.mention}",
                ephemeral=True
            )

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True),
        support_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True)
    }

    channel = await guild.create_text_channel(
        name=f"ticket-{user.name.lower()}",
        category=category,
        overwrites=overwrites,
        topic=f"Game: {game_name} | User: {user.id}"
    )

    game = next((g for g in GAMES if g["name"] == game_name), None)

    info_embed = discord.Embed(
        title="🎫 Ticket Created",
        description=(
            f"{user.mention}, you opened a ticket for:\n\n"
            f"**🎮 Game:** {game_name}\n"
            f"**📌 Status:** Full Scripts\n"
            f"**💰 Price:** `399 Robux`\n\n"
            f"The **Game Pass** button is below.\n"
            f"If you have any questions, write them in this channel."
        ),
        color=0x57F287,
        timestamp=datetime.utcnow()
    )

    if game and game.get("icon"):
        info_embed.set_thumbnail(url=game["icon"])

    await channel.send(
        content=f"{user.mention} {support_role.mention}",
        embed=info_embed
    )

    gp_embed = discord.Embed(
        title="🔗 Game Pass",
        description=f"Click the button below:\n[Game-Pass]({GAME_PASS_URL})",
        color=0xFEE75C
    )

    await channel.send(embed=gp_embed, view=TicketActionView())

    if not interaction.response.is_done():
        await interaction.response.send_message(
            f"✅ Ticket created: {channel.mention}",
            ephemeral=True
        )
    else:
        await interaction.followup.send(
            f"✅ Ticket created: {channel.mention}",
            ephemeral=True
        )


class TicketActionView(View):
    def __init__(self):
        super().__init__(timeout=None)

        self.add_item(Button(
            label="Game Pass",
            url=GAME_PASS_URL,
            emoji="🔗"
        ))

    @discord.ui.button(label="Send Screenshot", style=discord.ButtonStyle.secondary, emoji="🖼️", custom_id="send_problem_screenshot")
    async def send_screenshot(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_message(
            "📸 Send your screenshot in this ticket with your next message.",
            ephemeral=True
        )

        def check(m):
            return (
                m.author == interaction.user and
                m.channel == interaction.channel and
                len(m.attachments) > 0
            )

        try:
            msg = await bot.wait_for("message", timeout=180, check=check)
            embed = discord.Embed(
                title="📩 Screenshot Received",
                description=f"Sent by: {interaction.user.mention}",
                color=0xFEE75C,
                timestamp=datetime.utcnow()
            )
            embed.set_image(url=msg.attachments[0].url)
            await interaction.channel.send(embed=embed)
        except asyncio.TimeoutError:
            await interaction.channel.send("⏰ Screenshot upload timed out.")

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.red, emoji="🔒", custom_id="close_ticket_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_message("🔒 This ticket will be deleted in 5 seconds.")
        await asyncio.sleep(5)
        await interaction.channel.delete()


class CreateTicketForGameView(View):
    def __init__(self, game_name: str):
        super().__init__(timeout=None)
        self.game_name = game_name

    @discord.ui.button(label="Buy Now", style=discord.ButtonStyle.green, emoji="💳", custom_id="create_game_ticket")
    async def create_ticket_button(self, interaction: discord.Interaction, button: Button):
        await create_game_ticket(interaction, self.game_name)


class SearchModal(Modal, title="🔎 Search Games"):
    query = TextInput(
        label="Game Name",
        placeholder="For example: Blox Fruits",
        max_length=100,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        results = search_games(self.query.value)

        if not results:
            embed = discord.Embed(
                title="❌ No Results Found",
                description="Try another game name.",
                color=0xED4245
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        embed = discord.Embed(
            title="🔎 Search Results",
            description=f"Found games: **{len(results)}**",
            color=0x5865F2
        )

        await interaction.response.send_message(
            embed=embed,
            view=SearchResultsView(results),
            ephemeral=True
        )


class SearchResultsView(View):
    def __init__(self, results: list):
        super().__init__(timeout=180)
        self.results = results

        options = [
            discord.SelectOption(
                label=game["name"][:100],
                value=game["name"],
                emoji="🎮"
            )
            for game in results[:25]
        ]

        select = Select(placeholder="Select a game", options=options)
        select.callback = self.select_callback
        self.add_item(select)

    async def select_callback(self, interaction: discord.Interaction):
        selected_name = interaction.data["values"][0]
        game = next((g for g in self.results if g["name"] == selected_name), None)

        if not game:
            return await interaction.response.send_message("❌ Game not found.", ephemeral=True)

        embed = create_game_embed(game)
        await interaction.response.send_message(
            embed=embed,
            view=CreateTicketForGameView(game["name"]),
            ephemeral=True
        )


class MainPanelView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Search Games", style=discord.ButtonStyle.primary, emoji="🔎", custom_id="search_games_btn")
    async def search_games_btn(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(SearchModal())

    @discord.ui.button(label="Questions", style=discord.ButtonStyle.secondary, emoji="❓", custom_id="faq_btn")
    async def faq_btn(self, interaction: discord.Interaction, button: Button):
        embed = discord.Embed(
            title="❓ Frequently Asked Questions",
            color=0xFEE75C
        )
        embed.add_field(
            name="How do I open a ticket?",
            value="Click the search button, choose a game, and create a ticket.",
            inline=False
        )
        embed.add_field(
            name="Are scripts included in the files?",
            value="Yes! Full scripts are included, both server-side and local.",
            inline=False
        )
        embed.add_field(
            name="Who responds?",
            value="The Support team.",
            inline=False
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)


class ProductGameView(View):
    def __init__(self, game_name: str):
        super().__init__(timeout=None)
        self.game_name = game_name

    @discord.ui.button(label="Buy Now", style=discord.ButtonStyle.green, emoji="💳", custom_id="product_ticket_btn")
    async def product_ticket_btn(self, interaction: discord.Interaction, button: Button):
        await create_game_ticket(interaction, self.game_name)


@tasks.loop(seconds=30)
async def auto_product_post():
    global product_channel_id

    if not product_channel_id:
        return

    channel = bot.get_channel(product_channel_id)
    if not channel:
        return

    game = random.choice(GAMES)
    embed = create_game_embed(game)
    await channel.send(embed=embed, view=ProductGameView(game["name"]))


@auto_product_post.before_loop
async def before_product_post():
    await bot.wait_until_ready()


@bot.event
async def on_ready():
    bot.add_view(MainPanelView())
    bot.add_view(TicketActionView())
    print(f"✅ Logged in as {bot.user}")

    if not auto_product_post.is_running():
        auto_product_post.start()


@bot.command(name="start")
@commands.has_permissions(administrator=True)
async def start_panel(ctx):
    embed = discord.Embed(
        title="🛒 Roblox Game Store",
        description=(
            "━━━━━━━━━━━━━━━━━━━━\n"
            "📊 **Store Statistics**\n"
            f"• Games: {len(GAMES)}\n"
            "• Pass Types: 1\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "💳 **Available Passes**\n"
            "• GAME-PASS to Get game — 399 1999 Robux (80% OFF)\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "📝 **How to Buy**\n"
            "1. Click 🔍 Search Games\n"
            "2. Type the game name\n"
            "3. Select your pass\n"
            "4. Click 💳 Buy Now\n"
            "5. Purchase via the link\n"
            "6. Upload screenshot\n\n"
            "━━━━━━━━━━━━━━━━━━━━"
        ),
        color=0x5865F2,
        timestamp=datetime.utcnow()
    )
    embed.set_footer(text="Roblox Game Store")
    await ctx.send(embed=embed, view=MainPanelView())


@bot.command(name="product")
@commands.has_permissions(administrator=True)
async def set_product_channel(ctx):
    global product_channel_id
    product_channel_id = ctx.channel.id
    await ctx.send("✅ I will now send games here every 30 seconds.")


@bot.command(name="stopproduct")
@commands.has_permissions(administrator=True)
async def stop_product_channel(ctx):
    global product_channel_id
    product_channel_id = None
    await ctx.send("⛔ Auto posting has been stopped.")


bot.run(TOKEN)