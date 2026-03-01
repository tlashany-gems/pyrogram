#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوت رمضان - Ramadan Telegram Bot
النسخة المحسّنة مع:
  ✅ Loop داخلي - بيصحى كل دقيقة بدون cron
  ✅ تذكير السحور قبل الفجر بـ 30 دقيقة
  ✅ صور متعددة مختلفة لكل صلاة
  ✅ Logging كامل في ملف + Console
  ✅ ألوان الأزرار: إفطار=أخضر | فجر+سحور=أحمر | باقي=أزرق
"""

import json
import os
import time
import random
import logging
import requests
from datetime import datetime
import pytz

# ====================== إعداد الـ Logging ======================
LOG_FILE = os.path.join(os.path.dirname(__file__), 'ramadan_bot.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)

# ====================== إعدادات البوت ======================
BOT_TOKEN  = '7987087254:AAFZrw48IanT4OV6qni2624e3OJKivBmncY'
CHANNEL_ID = '@FY_TF'
GROUP_LINK = 'https://t.me/D_7_k3'

RAMADAN_START = '2026-02-19'
RAMADAN_END   = '2026-03-21'

TIMEZONE  = pytz.timezone('Africa/Cairo')
DATA_FILE = os.path.join(os.path.dirname(__file__), 'ramadan_data.json')

# ====================== صور لكل صلاة (ضع روابط صورك هنا) ======================
PRAYER_IMAGES = {
    'Fajr': [
        'https://i.postimg.cc/cL88NXw2/images.jpg',
        # 'رابط-صورة-فجر-2',
    ],
    'Dhuhr': [
        'https://i.postimg.cc/cL88NXw2/images.jpg',
        # 'رابط-صورة-ظهر-2',
    ],
    'Asr': [
        'https://i.postimg.cc/cL88NXw2/images.jpg',
        # 'رابط-صورة-عصر-2',
    ],
    'Maghrib': [
        'https://i.postimg.cc/nVBNq6jW/1771600774558.png',
        # 'رابط-صورة-مغرب-2',
    ],
    'Isha': [
        'https://i.postimg.cc/cL88NXw2/images.jpg',
        # 'رابط-صورة-عشاء-2',
    ],
    'Suhoor': [
        'https://i.postimg.cc/cL88NXw2/images.jpg',
        # 'رابط-صورة-سحور-2',
    ],
}

# ====================== بيانات الصلوات ======================
PRAYERS = {
    'Fajr': {
        'name': 'الفجر', 'emoji': '🌅',
        'msg': "الصلاة خير من النوم 🤍\nقم وصلِّ ركعتين قبل أن يفوتك الفجر",
        'style': 'danger'       # 🔴 أحمر
    },
    'Dhuhr': {
        'name': 'الظهر', 'emoji': '🕛',
        'msg': "توقف لحظة عن مشاغل الدنيا\nوصلِّ ركعاتك لله 🤍",
        'style': 'primary'      # 🔵 أزرق
    },
    'Asr': {
        'name': 'العصر', 'emoji': '🌤️',
        'msg': "﴿حَافِظُوا عَلَى الصَّلَوَاتِ وَالصَّلَاةِ الْوُسْطَىٰ﴾\nصلاة العصر هي الصلاة الوسطى 🤍",
        'style': 'primary'      # 🔵 أزرق
    },
    'Isha': {
        'name': 'العشاء', 'emoji': '🌙',
        'msg': "اختم يومك بطاعة الله\nصلِّ العشاء وأنت في أحسن حال 🤍",
        'style': 'primary'      # 🔵 أزرق
    },
}

# ====================== نصوص الصلاة على النبي ======================
SALAWAT = [
    "🌹 *اللهم صلِّ على محمد وعلى آل محمد*\nكما صليت على إبراهيم وعلى آل إبراهيم إنك حميد مجيد 💫",
    "🌹 *صلوا على النبي* ﷺ\n«من صلى عليّ صلاةً صلى الله عليه بها عشراً»",
    "🌹 *اللهم صلِّ وسلم وبارك على سيدنا محمد* ﷺ\nأكثروا من الصلاة عليه في هذا الشهر الكريم 💛",
    "🌹 *صلِّ على النبي الآن* ﷺ\n«أولى الناس بي يوم القيامة أكثرهم عليّ صلاةً»",
    "🌹 *اللهم صلِّ على محمد* ﷺ\nلحظة .. صلِّ عليه الآن قبل ما تكمل ✨",
]

# ====================== نصوص السحور ======================
SUHOOR_MESSAGES = [
    (
        "🌙 *تذكير السحور* 🌙\n\n"
        "باقي 30 دقيقة على أذان الفجر\n"
        "«تسحروا فإن في السحور بركة» ﷺ 🍽️\n\n"
        "اللهم بارك لنا في سحورنا وأعنا على صيامنا"
    ),
    (
        "⏰ *السحور السحور!* ⏰\n\n"
        "باقي نص ساعة على الفجر\n"
        "قوموا تسحروا واشربوا ماية كتير 💧\n\n"
        "«تسحروا فإن في السحور بركة» ﷺ"
    ),
    (
        "🌟 *وقت السحور* 🌟\n\n"
        "اللهم بارك لنا في رزقنا 🤍\n"
        "باقي 30 دقيقة على الإمساك\n\n"
        "«تسحروا فإن في السحور بركة» ﷺ"
    ),
]


# ====================== تحميل/حفظ البيانات ======================
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    else:
        data = {}

    data.setdefault('sent_date',   '')
    data.setdefault('messages',    [])
    data.setdefault('prayer_sent', [])
    data.setdefault('salah_hour',  -1)
    data.setdefault('suhoor_sent', False)
    return data


def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ====================== دوال Telegram ======================
# style: 'primary'=أزرق | 'success'=أخضر | 'danger'=أحمر
def _keyboard(style='primary'):
    return json.dumps({
        'inline_keyboard': [[
            {
                'text':  'الـــــ𓆩العـصابــــه𓆪ـــــه',
                'url':   GROUP_LINK,
                'style': style
            }
        ]]
    })


def send_message(text, style='primary'):
    payload = {
        'chat_id':      CHANNEL_ID,
        'text':         text,
        'parse_mode':   'Markdown',
        'reply_markup': _keyboard(style)
    }
    try:
        resp   = requests.post(f'https://api.telegram.org/bot{BOT_TOKEN}/sendMessage', data=payload, timeout=10)
        result = resp.json()
        msg_id = result.get('result', {}).get('message_id')
        if not msg_id:
            log.error(f'sendMessage فشل: {result}')
        return msg_id
    except Exception as e:
        log.error(f'sendMessage exception: {e}')
        return None


def send_photo(photo_url, caption, style='primary'):
    payload = {
        'chat_id':      CHANNEL_ID,
        'photo':        photo_url,
        'caption':      caption,
        'parse_mode':   'Markdown',
        'reply_markup': _keyboard(style)
    }
    try:
        resp   = requests.post(f'https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto', data=payload, timeout=10)
        result = resp.json()
        msg_id = result.get('result', {}).get('message_id')
        if not msg_id:
            log.error(f'sendPhoto فشل: {result}')
        return msg_id
    except Exception as e:
        log.error(f'sendPhoto exception: {e}')
        return None


def delete_message(message_id):
    payload = {'chat_id': CHANNEL_ID, 'message_id': message_id}
    try:
        requests.post(f'https://api.telegram.org/bot{BOT_TOKEN}/deleteMessage', data=payload, timeout=10)
    except Exception as e:
        log.error(f'deleteMessage exception: {e}')


# ====================== جلب مواقيت الصلاة ======================
def get_prayer_times(date_str):
    url    = f'https://api.aladhan.com/v1/timingsByCity/{date_str}'
    params = {'city': 'Cairo', 'country': 'Egypt', 'method': 5}
    try:
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        return data['data']['timings']
    except Exception as e:
        log.error(f'get_prayer_times exception: {e}')
        return None


# ====================== تحويل وقت الصلاة لـ timestamp ======================
def prayer_to_ts(today, time_str):
    dt = datetime.strptime(f"{today} {time_str}", '%Y-%m-%d %H:%M')
    return int(TIMEZONE.localize(dt).timestamp())


# ====================== دورة عمل واحدة (تتكرر كل دقيقة) ======================
def tick():
    now        = datetime.now(TIMEZONE)
    today      = now.strftime('%Y-%m-%d')
    current_h  = now.hour
    current_ts = int(time.time())

    # تحقق من فترة رمضان - صامت مش بيطبع
    if today < RAMADAN_START or today > RAMADAN_END:
        return

    data = load_data()

    # إعادة تعيين البيانات لو يوم جديد
    if data['sent_date'] != today:
        log.info(f'📅 يوم جديد: {today} - تم إعادة تعيين البيانات')
        data.update({
            'sent_date':   today,
            'messages':    [],
            'prayer_sent': [],
            'salah_hour':  -1,
            'suhoor_sent': False
        })

    # ======= حذف الرسائل التي فات عليها 15 دقيقة =======
    for msg in data['messages']:
        if not msg['deleted'] and current_ts > msg['send_time'] + 900:
            delete_message(msg['message_id'])
            msg['deleted'] = True
            log.info(f'🗑️ تم حذف رسالة ID: {msg["message_id"]}')
    save_data(data)

    # ======= جلب مواقيت الصلاة =======
    timings = get_prayer_times(today)
    if not timings:
        log.error('❌ فشل في جلب مواقيت الصلاة')
        return

    # ======= 1. صلاة على النبي كل ساعة - أزرق =======
    if data['salah_hour'] != current_h:
        msg_id = send_message(random.choice(SALAWAT), style='primary')
        if msg_id:
            data['messages'].append({'message_id': msg_id, 'send_time': current_ts, 'deleted': False})
            log.info(f'🌹 تم إرسال صلاة على النبي - الساعة {current_h}:00')
        data['salah_hour'] = current_h
        save_data(data)

    # ======= 2. تذكير السحور - أحمر =======
    if not data['suhoor_sent']:
        suhoor_ts = prayer_to_ts(today, timings['Fajr']) - 1800
        if abs(current_ts - suhoor_ts) <= 90:
            photo_url = random.choice(PRAYER_IMAGES['Suhoor'])
            msg_id    = send_photo(photo_url, random.choice(SUHOOR_MESSAGES), style='danger')
            if msg_id:
                data['messages'].append({'message_id': msg_id, 'send_time': current_ts, 'deleted': False})
                log.info('🌙 تم إرسال تذكير السحور')
            data['suhoor_sent'] = True
            save_data(data)

    # ======= 3. تذكير مواقيت الصلوات (كل صلاة بلونها) =======
    for key, info in PRAYERS.items():
        if key in data['prayer_sent']:
            continue
        if abs(current_ts - prayer_to_ts(today, timings[key])) <= 90:
            photo_url = random.choice(PRAYER_IMAGES[key])
            caption   = (
                f"{info['emoji']} *حان الآن وقت صلاة {info['name']}* {info['emoji']}\n\n"
                f"{info['msg']}\n\n"
                "﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾"
            )
            msg_id = send_photo(photo_url, caption, style=info['style'])
            if msg_id:
                data['messages'].append({'message_id': msg_id, 'send_time': current_ts, 'deleted': False})
                log.info(f'🕌 تم إرسال تذكير صلاة {info["name"]} - style: {info["style"]}')
            data['prayer_sent'].append(key)
            save_data(data)
            break

    # ======= 4. أذان المغرب والإفطار - أخضر =======
    if 'Maghrib' not in data['prayer_sent']:
        if abs(current_ts - prayer_to_ts(today, timings['Maghrib'])) <= 90:
            photo_url = random.choice(PRAYER_IMAGES['Maghrib'])
            caption   = (
                "🕌 *أذان المغرب الآن* 🌙\n\n"
                "مبارك عليكم الإفطار في هذا الشهر الكريم رمضان ١٤٤٧\n"
                "اللهم تقبل منا الصيام والقيام واغفر لنا يا أرحم الراحمين 🍽️\n\n"
                "﴿وَكُلُوا وَاشْرَبُوا حَتَّىٰ يَتَبَيَّنَ لَكُمُ الْخَيْطُ الْأَبْيَضُ مِنَ الْخَيْطِ الْأَسْوَدِ مِنَ الْفَجْرِ﴾"
            )
            msg_id = send_photo(photo_url, caption, style='success')   # 🟢 أخضر
            if msg_id:
                data['messages'].append({'message_id': msg_id, 'send_time': current_ts, 'deleted': False})
                data['prayer_sent'].append('Maghrib')
                save_data(data)
                log.info('🌙 تم إرسال رسالة المغرب والإفطار - style: success')


# ====================== الـ Loop الرئيسي ======================
def main():
    log.info('=' * 50)
    log.info('🚀 البوت اشتغل - بيصحى كل دقيقة تلقائياً')
    log.info('=' * 50)

    # ======= رسالة تأكيد الاشتغال - أزرق =======
    startup_msg = (
        "✅ *البوت اشتغل دلوقتي* ✅\n\n"
        "🌹 *اللهم صلِّ وسلم وبارك على سيدنا محمد* ﷺ\n\n"
        "_البوت شغال وهيبعت تذكيرات رمضان تلقائياً_ 🤍"
    )
    msg_id = send_message(startup_msg, style='primary')
    if msg_id:
        log.info('✅ تم إرسال رسالة تأكيد الاشتغال')
    else:
        log.error('❌ فشل إرسال رسالة التأكيد - تحقق من التوكن والقناة')

    while True:
        try:
            tick()
        except Exception as e:
            log.error(f'❌ خطأ غير متوقع: {e}')

        time.sleep(60)


if __name__ == '__main__':
    main()
