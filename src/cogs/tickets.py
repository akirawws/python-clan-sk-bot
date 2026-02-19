import discord
import json
import io
import asyncio
from discord.ext import commands
from discord import app_commands, ui
import config

def get_next_ticket_id():
    """Читает и увеличивает счетчик тикетов в JSON файле"""
    path = "data/ticket_counter.json"
    try:
        with open(path, "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {"count": 0}
    
    data["count"] += 1
    
    with open(path, "w") as f:
        json.dump(data, f)
    
    return data["count"]

async def create_transcript(thread: discord.Thread):
    """Создает текстовый файл с историей переписки"""
    messages = [message async for message in thread.history(limit=None, oldest_first=True)]
    output = io.StringIO()
    
    output.write(f"Transcript for {thread.name}\n")
    output.write("====================================\n\n")
    
    for msg in messages:
        timestamp = msg.created_at.strftime("%Y-%m-%d %H:%M:%S")
        output.write(f"[{timestamp}] {msg.author}: {msg.content}\n")
        if msg.attachments:
            for att in msg.attachments:
                output.write(f"   [ATTACHMENT]: {att.url}\n")
    
    output.seek(0)
    return discord.File(io.BytesIO(output.read().encode('utf-8')), filename=f"{thread.name}.txt")


class TicketModal(ui.Modal, title="Заявка на вступление"):
    name_age = ui.TextInput(label="Имя / Возраст", placeholder="Иван / 20", max_length=50)
    hours = ui.TextInput(label="Сколько часов наиграно", placeholder="Например: 3000", max_length=20)
    role = ui.TextInput(label="Роль", placeholder="Main / Builder / Coller / Elec / Pilot", max_length=50)
    steam = ui.TextInput(label="Ссылка на Steam профиль", style=discord.TextStyle.long)
    about = ui.TextInput(label="О себе", style=discord.TextStyle.long, required=False, placeholder="Необязательно...")

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        ticket_num = get_next_ticket_id()
        ticket_name = f"Ticket-{ticket_num:04d}"

        channel = interaction.guild.get_channel(config.TICKET_CHANNEL_SEND_ID)
        if not channel:
            return await interaction.followup.send("Ошибка: Канал тикетов не найден в конфиге.", ephemeral=True)

        try:
            thread = await channel.create_thread(name=ticket_name, type=discord.ChannelType.private_thread)
        except Exception as e:
            return await interaction.followup.send(f"Не удалось создать ветку: {e}", ephemeral=True)

        await thread.add_user(interaction.user)

        staff_mentions = []
        for role_id in config.TICKET_CHANNEL_STAFF_ID:
            role = interaction.guild.get_role(role_id)
            if role:
                staff_mentions.append(role.mention)
                for member in role.members:
                    if member != interaction.user and member != interaction.guild.me:
                        try:
                            await thread.add_user(member)
                        except:
                            pass 

        embed = discord.Embed(title=f"Заявка №{ticket_num:04d}", color=discord.Color.yellow())
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.add_field(name="Имя / Возраст", value=self.name_age.value, inline=True)
        embed.add_field(name="Часов", value=self.hours.value, inline=True)
        embed.add_field(name="Роль", value=self.role.value, inline=True)
        embed.add_field(name="Steam", value=self.steam.value, inline=False)
        if self.about.value:
            embed.add_field(name="О себе", value=self.about.value, inline=False)
        
        view = TicketControlView()
        msg = await thread.send(
            content=f"{interaction.user.mention} {' '.join(staff_mentions)}", 
            embed=embed, 
            view=view
        )
        await msg.pin()

        await interaction.followup.send(f"Тикет создан: {thread.mention}", ephemeral=True)


class TicketControlView(ui.View):
    def __init__(self):
        super().__init__(timeout=None) 

    @ui.button(label="Вызвать на проверку", style=discord.ButtonStyle.secondary, custom_id="ticket:check")
    async def check_ticket(self, interaction: discord.Interaction, button: ui.Button):
        guild = interaction.guild
        target_voice = None
        

        ticket_author_mention = "автора" 
        async for msg in interaction.channel.history(limit=5, oldest_first=True):
            if msg.author == guild.me and msg.mentions:
                ticket_author_mention = msg.mentions[0].mention
                break

        if interaction.user.voice and interaction.user.voice.channel.id in config.TICKET_VOICE_ID:
            target_voice = interaction.user.voice.channel
        
        if not target_voice:
            for voice_id in config.TICKET_VOICE_ID:
                vc = guild.get_channel(voice_id)
                if vc and len(vc.members) == 0:
                    target_voice = vc
                    break

        if target_voice:
            await interaction.response.send_message(
                f"{interaction.user.mention} вызывает {ticket_author_mention} на проверку!\n"
                f"Зайдите в канал: {target_voice.mention}", 
            )
        else:
            await interaction.response.send_message(
                "Нет свободных голосовых каналов для проверки или вы не в спец. канале!", ephemeral=True
            )

    @ui.button(label="Одобрить", style=discord.ButtonStyle.success, custom_id="ticket:approve")
    async def approve_ticket(self, interaction: discord.Interaction, button: ui.Button):
        await self.close_ticket(interaction, "Одобрено", discord.Color.green())

    @ui.button(label="Отклонить", style=discord.ButtonStyle.danger, custom_id="ticket:reject")
    async def reject_ticket(self, interaction: discord.Interaction, button: ui.Button):
        await self.close_ticket(interaction, "Отклонено", discord.Color.red())

    async def close_ticket(self, interaction: discord.Interaction, status: str, color):
        await interaction.response.defer()
        thread = interaction.channel
        
        transcript_file = await create_transcript(thread)

        original_embed = None
        async for msg in thread.history(limit=5, oldest_first=True):
            if msg.author == interaction.guild.me and msg.embeds:
                original_embed = msg.embeds[0]
                break
        
        if not original_embed:
    
            original_embed = discord.Embed(description="Данные не найдены", color=color)


        original_embed.color = color
        original_embed.title = f"{original_embed.title} | {status} (Закрыл: {interaction.user.display_name})"


        archive_channel = interaction.guild.get_channel(config.TICKET_ARCHIVE_ID)
        if archive_channel:
            await archive_channel.send(embed=original_embed, file=transcript_file)
        
        await thread.delete()


class TicketLauncherView(ui.View):
    def __init__(self):
        super().__init__(timeout=None) 

    @ui.button(label="Создать тикет", style=discord.ButtonStyle.green, emoji="📩", custom_id="ticket:create_btn")
    async def create_ticket(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(TicketModal())

class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.bot.add_view(TicketLauncherView())
        self.bot.add_view(TicketControlView())
        print(f"[{self.bot.bot_name}] Вьюхи тикетов зарегистрированы.")
        
    @commands.command(name="ticket_byclan_send")
    @commands.has_permissions(administrator=True)
    async def setup_tickets(self, ctx):
        await ctx.message.delete()

        embed = discord.Embed(
            title="Создание заявки на вступление в клан!",
            description="Чтобы подать заявку в клан нажмите на кнопку ниже!",
            color=discord.Color.from_rgb(47, 49, 54) 
        )

        await ctx.send(embed=embed, view=TicketLauncherView())

async def setup(bot):
    await bot.add_cog(Tickets(bot))