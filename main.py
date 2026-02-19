import discord
import asyncio
from discord.ext import commands
from config import BOTS_CONFIG

class MyBot(commands.Bot):
    def __init__(self, name, command_prefix, cogs_list):
        intents = discord.Intents.all()  
        super().__init__(command_prefix=command_prefix, intents=intents)
        self.bot_name = name
        self.cogs_list = cogs_list

    async def setup_hook(self):
        print(f"[{self.bot_name}] 🔄 Загрузка когов...")
        for cog in self.cogs_list:
            try:
                await self.load_extension(cog)
                print(f"[{self.bot_name}] ✅ Ког {cog} загружен.")
            except Exception as e:
                print(f"[{self.bot_name}] ❌ Ошибка в {cog}: {e}")
        
    async def on_ready(self):
        print(f"[{self.bot_name}] 🚀 Бот запущен: {self.user} (ID: {self.user.id})")

async def main():
    tasks = []
    print("--- 🏁 Запуск системы ботов (без синхронизации) ---")
    
    for name, data in BOTS_CONFIG.items():
        token = data.get('token')
        if not token:
            print(f"❌ ОШИБКА: Токен для '{name}' не найден!")
            continue
            
        bot = MyBot(name=name, command_prefix=data['prefix'], cogs_list=data['cogs'])
        
        @bot.command(name="sync")
        @commands.is_owner()
        async def sync_cmds(ctx):
            await ctx.send(f"[{bot.bot_name}] Синхронизирую команды...")
            synced = await bot.tree.sync()
            await ctx.send(f"✅ Готово! Синхронизировано: {len(synced)}")

        tasks.append(bot.start(token))

    if tasks:
        await asyncio.gather(*tasks)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nВыход...")