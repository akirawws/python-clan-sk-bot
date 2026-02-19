import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import config

class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="clear", description="Удалить определенное количество сообщений")
    @app_commands.describe(amount="Количество сообщений для удаления")
    async def clear(self, interaction: discord.Interaction, amount: int):
        user_roles = [role.id for role in interaction.user.roles]
        has_permission = any(role_id in user_roles for role_id in config.MODERATION_CLEAR_ID)
        
        if not has_permission and not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message(
                "У вас нет прав для использования этой команды.", 
                ephemeral=True
            )

        if amount < 1:
            return await interaction.response.send_message(
                "Количество должно быть больше 0!", 
                ephemeral=True
            )

        await interaction.response.defer(ephemeral=True) 
        
        try:
            deleted = await interaction.channel.purge(limit=amount)
 
            status_msg = await interaction.followup.send(
                f"✅ Успешно удалено сообщений: **{len(deleted)}**", 
                ephemeral=False 
            )
            
            await asyncio.sleep(5)
            await status_msg.delete()

        except discord.Forbidden:
            await interaction.followup.send("У бота недостаточно прав для удаления сообщений (нужно право 'Manage Messages').")
        except Exception as e:
            await interaction.followup.send(f"Произошла ошибка: {e}")

async def setup(bot):
    await bot.add_cog(Moderation(bot))