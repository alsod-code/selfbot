import discord
from discord.ext import commands
import asyncio
import os
import sys
import json
import random
from datetime import datetime
from flask import Flask
from threading import Thread
import logging

logging.getLogger('werkzeug').setLevel(logging.ERROR)
logging.getLogger('flask').setLevel(logging.ERROR)

flask_app = Flask(__name__)

@flask_app.route('/')
def home():
    return "SelfBot is alive! Discord bot is running on Render."

@flask_app.route('/health')
def health():
    return "OK", 200

def run_flask():
    try:
        port = int(os.environ['PORT'])
        print(f"Flask starting on port {port}...")
        flask_app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False, threaded=True)
    except KeyError:
        print("PORT 환경변수 없음", file=sys.stderr)
    except Exception as e:
        print(f"Flask 실패: {e}", file=sys.stderr)

Thread(target=run_flask, daemon=True).start()
print("Flask 스레드 시작 완료")

intents = discord.Intents.all()
intents.message_content = True

bot = commands.Bot(command_prefix="!", self_bot=True, help_command=None, intents=intents)

bot.launch_time = datetime.utcnow()

accounts = {}
autoresponses = {}
custom_commands = {}

def load_json(filename, default={}):
    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return default

def save_json(filename, data):
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except:
        pass

accounts = load_json("accounts.json")
autoresponses = load_json("autoresp.json")
custom_commands = load_json("custom.json")

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user} (ID: {bot.user.id})')
    print('------')

@bot.command()
async def ping(ctx):
    await ctx.send(f"핑: **{round(bot.latency * 1000)}ms**")

@bot.command()
async def uptime(ctx):
    delta = datetime.utcnow() - bot.launch_time
    days = delta.days
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    await ctx.send(f"가동 시간: **{days}일 {hours}시간 {minutes}분 {seconds}초**")

@bot.command(name="시스템")
async def system(ctx):
    info = f"Python: {sys.version.split()[0]}\ndiscord.py-self: {discord.__version__}\nOS: {os.name}"
    await ctx.send(f"```yaml\n{info}\n```")

@bot.command(name="종료")
async def shutdown(ctx):
    if ctx.author.id != 1459000167389991016:
        return
    await ctx.send("종료합니다...")
    await bot.close()

@bot.command(name="웹훅생성")
async def webhook_create(ctx):
    try:
        webhook = await ctx.channel.create_webhook(name=f"temp-{random.randint(1000,9999)}")
        msg = await ctx.send(f"웹훅 생성됨 (5초 후 자동 삭제)\n||{webhook.url}||")
        await asyncio.sleep(5)
        await webhook.delete()
        await msg.delete()
    except Exception as e:
        await ctx.send(f"오류: {e}")

@bot.command(name="웹훅전송")
async def webhook_send(ctx, url: str, *, message: str):
    try:
        hook = discord.SyncWebhook.from_url(url)
        hook.send(message)
        await ctx.send("전송 완료", delete_after=3)
    except Exception as e:
        await ctx.send(f"전송 실패: {e}")

@bot.command(name="웹훅전송임베드")
async def webhook_embed(ctx, url: str, title: str, *, desc: str):
    try:
        emb = discord.Embed(title=title, description=desc, color=0x00ff00)
        hook = discord.SyncWebhook.from_url(url)
        hook.send(embed=emb)
        await ctx.send("임베드 전송 완료", delete_after=3)
    except Exception as e:
        await ctx.send(f"실패: {e}")

@bot.command(name="웹훅목록")
async def webhook_list(ctx):
    hooks = await ctx.channel.webhooks()
    if not hooks:
        return await ctx.send("웹훅 없음")
    lines = [f"{h.name} → {h.url}" for h in hooks]
    await ctx.send("\n".join(lines))

@bot.command(name="계좌등록")
async def account_register(ctx, bank: str, account: str, owner: str):
    uid = str(ctx.author.id)
    accounts[uid] = {"은행": bank, "계좌": account, "예금주": owner}
    save_json("accounts.json", accounts)
    await ctx.send("계좌 등록 완료")

@bot.command(name="계좌")
async def account_view(ctx):
    uid = str(ctx.author.id)
    if uid not in accounts:
        return await ctx.send("등록된 계좌 없음")
    a = accounts[uid]
    await ctx.send(f"은행: {a['은행']}\n계좌: {a['계좌']}\n예금주: {a['예금주']}")

@bot.command(name="자동응답추가")
async def ar_add(ctx, scope: str, keyword: str, *, response: str):
    scope = "all" if scope.lower() == "all" else str(ctx.guild.id)
    autoresponses.setdefault(scope, {})[keyword.lower()] = response
    save_json("autoresp.json", autoresponses)
    await ctx.send(f"[{scope}] {keyword} → {response} 추가")

@bot.command(name="자동응답삭제")
async def ar_del(ctx, keyword: str):
    gid = str(ctx.guild.id)
    removed = False
    if gid in autoresponses and keyword.lower() in autoresponses[gid]:
        del autoresponses[gid][keyword.lower()]
        removed = True
    if "all" in autoresponses and keyword.lower() in autoresponses["all"]:
        del autoresponses["all"][keyword.lower()]
        removed = True
    if removed:
        save_json("autoresp.json", autoresponses)
        await ctx.send("삭제 완료")
    else:
        await ctx.send("키워드 없음")

@bot.command(name="자동응답목록")
async def ar_list(ctx):
    gid = str(ctx.guild.id)
    lines = []
    if "all" in autoresponses:
        lines.append("전체:")
        lines.extend(f"{k} → {v}" for k,v in autoresponses["all"].items())
    if gid in autoresponses:
        lines.append(f"\n서버 {ctx.guild.name}:")
        lines.extend(f"{k} → {v}" for k,v in autoresponses[gid].items())
    await ctx.send("\n".join(lines) or "없음")

@bot.command(name="커맨드추가")
async def cc_add(ctx, cmd: str, *, response: str):
    gid = str(ctx.guild.id)
    custom_commands.setdefault(gid, {})[cmd.lower()] = response
    save_json("custom.json", custom_commands)
    await ctx.send(f"{cmd} 추가")

@bot.command(name="커맨드삭제")
async def cc_del(ctx, cmd: str):
    gid = str(ctx.guild.id)
    if gid in custom_commands and cmd.lower() in custom_commands[gid]:
        del custom_commands[gid][cmd.lower()]
        save_json("custom.json", custom_commands)
        await ctx.send("삭제됨")
    else:
        await ctx.send("없음")

@bot.command(name="커맨드목록")
async def cc_list(ctx):
    gid = str(ctx.guild.id)
    if gid not in custom_commands or not custom_commands[gid]:
        return await ctx.send("없음")
    await ctx.send("커맨드 목록: " + ", ".join(custom_commands[gid].keys()))

@bot.command(name="역순")
async def reverse(ctx, *, text: str):
    await ctx.send(text[::-1])

@bot.command(name="간격")
async def spaced(ctx, *, text: str):
    await ctx.send(" ".join(text))

@bot.command(name="대문자")
async def upper(ctx, *, text: str):
    await ctx.send(text.upper())

@bot.command(name="소문자")
async def lower(ctx, *, text: str):
    await ctx.send(text.lower())

@bot.command(name="상메")
async def status(ctx, *, text: str):
    await bot.change_presence(activity=discord.Game(name=text))
    await ctx.send(f"상태 → {text}")

@bot.command(name="스트리밍")
async def streaming(ctx, *, text: str):
    await bot.change_presence(activity=discord.Streaming(name=text, url="https://twitch.tv/example"))
    await ctx.send(f"스트리밍: {text}")

@bot.command(name="듣는중")
async def listening(ctx, *, text: str):
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.listening, name=text))
    await ctx.send(f"듣는 중: {text}")

@bot.command(name="시청중")
async def watching(ctx, *, text: str):
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name=text))
    await ctx.send(f"시청 중: {text}")

@bot.command(name="상태초기화")
async def reset_status(ctx):
    await bot.change_presence(activity=None, status=discord.Status.online)
    await ctx.send("상태 초기화")

afk_mode = False
afk_msg = "지금 AFK 중입니다."

@bot.command(name="afk설정")
async def afk_on(ctx, *, msg: str = None):
    global afk_mode, afk_msg
    afk_mode = True
    if msg:
        afk_msg = msg
    await ctx.send(f"AFK ON - {afk_msg}")

@bot.command(name="afk해제")
async def afk_off(ctx):
    global afk_mode
    afk_mode = False
    await ctx.send("AFK OFF")

dope_task = None

@bot.command(name="도배")
async def start_dope(ctx, *, message: str):
    global dope_task
    if dope_task is not None and not dope_task.done():
        return await ctx.send("이미 도배 중입니다. !도배중지 먼저")
    async def dope_loop():
        while True:
            try:
                await ctx.send(message)
                await asyncio.sleep(1.5 + random.random() * 0.8)
            except:
                break
    dope_task = asyncio.create_task(dope_loop())
    await ctx.send("도배 시작됨")

@bot.command(name="도배중지")
async def stop_dope(ctx):
    global dope_task
    if dope_task is None or dope_task.done():
        return await ctx.send("도배 중인 게 없습니다.")
    dope_task.cancel()
    dope_task = None
    await ctx.send("도배 중지")

padrip_task = None

@bot.command(name="패드립")
async def start_padrip(ctx):
    global padrip_task
    if padrip_task is not None and not padrip_task.done():
        return await ctx.send("이미 패드립 중")
    async def padrip_loop():
        insults = ["ㅅㅂ", "개새끼", "병신", "지랄", "씨발놈", "좆같네"]
        while True:
            try:
                await ctx.send(random.choice(insults))
                await asyncio.sleep(1.2 + random.random() * 1.0)
            except:
                break
    padrip_task = asyncio.create_task(padrip_loop())
    await ctx.send("패드립 시작")

@bot.command(name="패드립중지")
async def stop_padrip(ctx):
    global padrip_task
    if padrip_task is None or padrip_task.done():
        return await ctx.send("패드립 중인 게 없음")
    padrip_task.cancel()
    padrip_task = None
    await ctx.send("패드립 중지")

terror_task = None

@bot.command(name="메세지테러")
async def start_terror(ctx, message: str, channel_id: int):
    global terror_task
    channel = bot.get_channel(channel_id)
    if not channel:
        return await ctx.send("채널 못 찾음")
    async def terror_loop():
        while True:
            try:
                await channel.send(message)
                await asyncio.sleep(1.0 + random.random() * 0.5)
            except:
                break
    terror_task = asyncio.create_task(terror_loop())
    await ctx.send(f"{channel.mention} 테러 시작")

@bot.command(name="테러중지")
async def stop_terror(ctx):
    global terror_task
    if terror_task is None or terror_task.done():
        return await ctx.send("테러 중인 게 없음")
    terror_task.cancel()
    terror_task = None
    await ctx.send("테러 중지")

@bot.command(name="서버복제")
async def server_clone(ctx, source_id: int, target_id: int):
    source = bot.get_guild(source_id)
    target = bot.get_guild(target_id)
    if not source or not target:
        return await ctx.send("서버 못 찾음")
    await ctx.send("서버 복제 시작 (위험하니 alt계정으로만 사용)")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if afk_mode and isinstance(message.channel, discord.DMChannel):
        await message.reply(afk_msg)

    content_lower = message.content.lower()
    guild_id = str(message.guild.id) if message.guild else None

    if guild_id and guild_id in autoresponses:
        for kw, res in autoresponses[guild_id].items():
            if kw in content_lower:
                await message.channel.send(res)
                break
    elif "all" in autoresponses:
        for kw, res in autoresponses["all"].items():
            if kw in content_lower:
                await message.channel.send(res)
                break

    await bot.process_commands(message)

if __name__ == "__main__":
    TOKEN = "MTQ1OTAwMDE2NzM4OTk5MTAxNg"
    print("Discord 로그인 시도 중...")
    bot.run(TOKEN)
