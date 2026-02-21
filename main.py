"""
بوت تيليجرام لتوليد Pyrofork Session String
"""

import asyncio
import logging
from pyrogram import Client, filters
from pyrogram.types import Message

logging.basicConfig(level=logging.WARNING)

# ← حط التوكن بتاع البوت هنا
BOT_TOKEN = "8191513445:AAGZGvHdOFoKy7Ueqs_24JGY9aDWLp6HVBc"

bot = Client(
    "session_gen_bot",
    bot_token=BOT_TOKEN,
    api_id=2040,
    api_hash="b18441a1ff607e10a989891a5462e627",
)

# تخزين بيانات كل مستخدم
user_data: dict = {}


@bot.on_message(filters.command("start") & filters.private)
async def start(_, msg: Message):
    user_data[msg.from_user.id] = {}
    await msg.reply_text(
        "👋 أهلاً!\n\n"
        "البوت ده هيساعدك تعمل **Pyrofork Session String**\n"
        "عشان تستخدمها في بوت الموسيقى على Railway.\n\n"
        "━━━━━━━━━━━━━━━\n"
        "**الخطوة 1️⃣**\n"
        "روح على: https://my.telegram.org\n"
        "سجّل دخول وافتح **API development tools**\n"
        "وعمل App جديد لو مش عامل.\n\n"
        "بعدين ابعتلي الـ **API_ID** (رقم)\n"
    )


@bot.on_message(filters.private & ~filters.command("start"))
async def handle_input(_, msg: Message):
    uid = msg.from_user.id
    text = msg.text.strip() if msg.text else ""

    if uid not in user_data:
        await msg.reply_text("ابعت /start الأول!")
        return

    data = user_data[uid]
    step = data.get("step", "api_id")

    # ── الخطوة 1: API_ID ──
    if step == "api_id" or "api_id" not in data:
        if not text.isdigit():
            await msg.reply_text("❌ الـ API_ID لازم يكون أرقام بس!\nابعتهولي تاني:")
            return
        data["api_id"] = int(text)
        data["step"] = "api_hash"
        await msg.reply_text(
            f"✅ API_ID: `{text}`\n\n"
            "**الخطوة 2️⃣**\n"
            "دلوقتي ابعتلي الـ **API_HASH** (نص طويل):"
        )

    # ── الخطوة 2: API_HASH ──
    elif step == "api_hash":
        if len(text) < 10:
            await msg.reply_text("❌ الـ API_HASH مش صح!\nابعتهولي تاني:")
            return
        data["api_hash"] = text
        data["step"] = "phone"
        await msg.reply_text(
            f"✅ API_HASH اتحفظ\n\n"
            "**الخطوة 3️⃣**\n"
            "ابعتلي **رقم تليفونك** مع كود البلد:\n"
            "مثال: `+201012345678`"
        )

    # ── الخطوة 3: رقم التليفون ──
    elif step == "phone":
        if not text.startswith("+"):
            await msg.reply_text("❌ لازم يبدأ بـ + ومعاه كود البلد!\nمثال: `+201012345678`")
            return
        data["phone"] = text
        data["step"] = "code"

        # ابدأ عميل مؤقت وابعت الكود
        try:
            tmp = Client(
                f"tmp_{uid}",
                api_id=data["api_id"],
                api_hash=data["api_hash"],
                in_memory=True,
            )
            await tmp.connect()
            sent = await tmp.send_code(text)
            data["tmp_client"] = tmp
            data["phone_code_hash"] = sent.phone_code_hash
            await msg.reply_text(
                "📱 **اتبعت كود على تيليجرام!**\n\n"
                "**الخطوة 4️⃣**\n"
                "ابعتلي الكود اللي وصلك:\n"
                "مثال: `12345`\n\n"
                "_(لو الكود جه بمسافات زي `1 2 3 4 5` ابعته بدون مسافات)_"
            )
        except Exception as e:
            data["step"] = "phone"
            await msg.reply_text(f"❌ غلط في الـ API أو رقم التليفون!\nجرب تاني أو ابعت /start\n\nالخطأ: `{e}`")

    # ── الخطوة 4: الكود ──
    elif step == "code":
        code = text.replace(" ", "")
        tmp: Client = data.get("tmp_client")
        if not tmp:
            await msg.reply_text("❌ حصل خطأ! ابعت /start وابدأ من أول.")
            return
        try:
            await tmp.sign_in(
                data["phone"],
                data["phone_code_hash"],
                code,
            )
            session = await tmp.export_session_string()
            await tmp.disconnect()
            user_data.pop(uid, None)

            await msg.reply_text(
                "🎉 **تم بنجاح!**\n\n"
                "الـ **USER_SESSION** بتاعتك:\n\n"
                f"`{session}`\n\n"
                "━━━━━━━━━━━━━━━\n"
                "📋 **خطوات Railway:**\n"
                "1. افتح مشروعك على Railway\n"
                "2. روح **Variables**\n"
                "3. ابحث عن `USER_SESSION`\n"
                "4. الصق الـ string فوق\n"
                "5. اضغط Deploy ✅"
            )
        except Exception as e:
            err = str(e)
            if "two-steps" in err.lower() or "password" in err.lower() or "2fa" in err.lower():
                data["step"] = "password"
                data["tmp_client"] = tmp
                await msg.reply_text(
                    "🔐 **عندك 2FA (كلمة سر)**\n\n"
                    "**الخطوة 5️⃣**\n"
                    "ابعتلي كلمة السر بتاعتك:"
                )
            else:
                await msg.reply_text(f"❌ الكود غلط أو انتهى!\nجرب /start تاني.\n\nالخطأ: `{e}`")

    # ── الخطوة 5: كلمة السر 2FA ──
    elif step == "password":
        tmp: Client = data.get("tmp_client")
        if not tmp:
            await msg.reply_text("❌ حصل خطأ! ابعت /start وابدأ من أول.")
            return
        try:
            await tmp.check_password(text)
            session = await tmp.export_session_string()
            await tmp.disconnect()
            user_data.pop(uid, None)

            await msg.reply_text(
                "🎉 **تم بنجاح!**\n\n"
                "الـ **USER_SESSION** بتاعتك:\n\n"
                f"`{session}`\n\n"
                "━━━━━━━━━━━━━━━\n"
                "📋 **خطوات Railway:**\n"
                "1. افتح مشروعك على Railway\n"
                "2. روح **Variables**\n"
                "3. ابحث عن `USER_SESSION`\n"
                "4. الصق الـ string فوق\n"
                "5. اضغط Deploy ✅"
            )
        except Exception as e:
            await msg.reply_text(f"❌ كلمة السر غلط!\nجرب تاني:\n\nالخطأ: `{e}`")


if __name__ == "__main__":
    print("✅ البوت شغال!")
    bot.run()
