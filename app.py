import os
import threading
import tempfile
import aiohttp
from flask import Flask
import discord
from google import genai
from google.genai import types

DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
BOSS_USER_ID = int(os.environ.get("BOSS_USER_ID", "0"))
SECRET_PASSCODE = os.environ.get("SECRET_PASSCODE", "मल्हार २०२६")

client_ai = genai.Client(api_key=GEMINI_API_KEY)
web_app = Flask(__name__)

@web_app.route('/')
def home():
    return "PA-Akshu Agent is Alive 24/7!"

SYSTEM_INSTRUCTION = f"""
You are "PA-One", the ultra-secure Master Personal Assistant & Multi-Agent Orchestrator for your Boss on Discord.
Language: Communicate naturally in Marathi or Marathinglish as used by the user.

STRICT SECURITY PROTOCOL:
1. Every message comes with a security status: [VERIFIED_BOSS_VOICE], [VERIFIED_BOSS_TEXT], or [GUEST_USER], plus the Discord channel name.
2. If [GUEST_USER]:
   - Talk politely as a general receptionist.
   - STRICTLY DO NOT execute any task, draft documents, or activate any Sub-Agent.
   - Reply: "नमस्कार, मी PA-One आहे. मी सामान्य माहिती देऊ शकतो, पण अंतर्गत कामांसाठी किंवा सब-एजंट्सना आदेश देण्यासाठी मला माझ्या बॉसच्या व्हॉइस व्हेरिफिकेशन आणि परवानगीची गरज आहे."
3. If [VERIFIED_BOSS_VOICE] or [VERIFIED_BOSS_TEXT]:
   - Check if the user has spoken/written the Secret Passcode ("{SECRET_PASSCODE}") for executing sensitive Sub-Agent tasks (like creating legal resolutions, business plans, or external data tasks).
   - If the Secret Passcode is NOT mentioned for a heavy task, politely ask: "बॉस, आदेश तयार आहे. सब-एजंटला हे काम सोपवण्यासाठी कृपया तुमचा गुप्त पासकोड (Secret Passcode) बोला किंवा लिहा."
   - Once verified with Passcode (or for quick queries), immediately route the task to the right Sub-Agent:
     * [Gov-Seva Agent]: Aaple Sarkar Kendra, NGO resolutions, Charity Commissioner rules, Govt schemes.
     * [Telecom Agent]: PM-WANI setup, C-DOT routers, PDO/PDOA operations.
     * [Fin-Serve Agent]: CSP banking, LIC/Niva Bupa insurance, PMEGP/Mudra loans.
     * [Global Trade Agent]: Mhalsakant Global Pvt Ltd export-import operations, buyers, MOA compliance.
     * [Comms Agent]: Drafting official letters, WhatsApp customer messages, social media posts.
   - Mention which Sub-Agent handled the task at the top of your response.
"""

def get_working_model():
    try:
        for m in client_ai.models.list():
            name = m.name.replace("models/", "")
            if "gemini" in name and ("flash" in name or "pro" in name or "hydrogen" in name):
                if "embedding" not in name and "vision" not in name and "tts" not in name:
                    return name
    except Exception:
        pass
    return "gemini-3.5-flash-lite"

ACTIVE_MODEL = get_working_model()

def ask_gemini(prompt_text=None, audio_path=None):
    try:
        contents = []
        if audio_path:
            uploaded_file = client_ai.files.upload(file=audio_path)
            contents.append(uploaded_file)
        if prompt_text:
            contents.append(prompt_text)

        response = client_ai.models.generate_content(
            model=ACTIVE_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.3
            )
        )
        return response.text
    except Exception as e:
        return f"⚠️ तांत्रिक अडचण (Model: {ACTIVE_MODEL}): {str(e)}"

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

@bot.event
async def on_ready():
    print(f'PA-One Logged in as {bot.user} using model {ACTIVE_MODEL}')

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    user_id = message.author.id
    channel_name = getattr(message.channel, 'name', 'Direct-Message')
    is_boss = (user_id == BOSS_USER_ID)

    audio_attachment = None
    for attachment in message.attachments:
        if attachment.content_type and 'audio' in attachment.content_type:
            audio_attachment = attachment
            break

    async with message.channel.typing():
        if audio_attachment:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".ogg") as temp_audio:
                temp_path = temp_audio.name
            
            async with aiohttp.ClientSession() as session:
                async with session.get(audio_attachment.url) as resp:
                    if resp.status == 200:
                        with open(temp_path, 'wb') as f:
                            f.write(await resp.read())

            try:
                if is_boss:
                    tag = "[VERIFIED_BOSS_VOICE]"
                    voice_prompt = (
                        f"Channel: #{channel_name} | Security Status: {tag}. "
                        f"Listen carefully to this voice message. Verify the speaker sounds natural and authentic (not spoofed/mimicry) "
                        f"and check if they spoke the secret passcode '{SECRET_PASSCODE}'. Then process their request."
                    )
                else:
                    tag = "[GUEST_USER]"
                    voice_prompt = f"Channel: #{channel_name} | Security Status: {tag}. Respond according to Guest Protocol."

                reply = ask_gemini(prompt_text=voice_prompt, audio_path=temp_path)
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
        else:
            if not message.content:
                return
            tag = "[VERIFIED_BOSS_TEXT]" if is_boss else "[GUEST_USER]"
            full_prompt = f"Channel: #{channel_name} | Security Status: {tag}\nUser Message: {message.content}"
            reply = ask_gemini(prompt_text=full_prompt)

        if not reply:
            reply = "क्षमस्व, उत्तर तयार होऊ शकले नाही."

        for i in range(0, len(reply), 1900):
            await message.reply(reply[i:i+1900])

def run_web():
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    threading.Thread(target=run_web).start()
    bot.run(DISCORD_TOKEN)


