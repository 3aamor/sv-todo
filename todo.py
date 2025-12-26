import telebot
from telebot import types
import logging
from datetime import datetime, timedelta
import threading
import time as t
import random
import json
import os
import traceback

# =========================
# 💾 Data Files
# =========================
history_file = "history.json"
tasks_backup_file = "tasks_backup.json"
users_data_file = "users_data.json"

def safe_execute(func):
    """Decorator to catch all exceptions and prevent bot crashes"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logging.error(f"Error in {func.__name__}: {e}\n{traceback.format_exc()}")
            try:
                if args and hasattr(args[0], 'chat'):
                    bot.send_message(args[0].chat.id, "⚠️ حدث خطأ مؤقت. حاول مرة أخرى.")
                elif args and hasattr(args[0], 'message'):
                    bot.answer_callback_query(args[0].id, "⚠️ حدث خطأ")
            except:
                pass
    return wrapper

def load_json(path):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                try:
                    return json.load(f)
                except json.JSONDecodeError:
                    logging.error(f"JSON decode error in {path}")
                    return {}
        return {}
    except Exception as e:
        logging.error(f"Error loading {path}: {e}")
        return {}

def save_json(path, data):
    try:
        temp_path = path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(temp_path, path)
    except Exception as e:
        logging.error(f"Error saving {path}: {e}")

def load_history():
    return load_json(history_file)

def save_history(data):
    save_json(history_file, data)

def load_tasks():
    return load_json(tasks_backup_file)

def save_tasks():
    try:
        data = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "tasks": {str(uid): info for uid, info in user_tasks.items()},
            "usernames": {str(uid): uname for uid, uname in usernames.items()}
        }
        save_json(tasks_backup_file, data)
    except Exception as e:
        logging.error(f"Error in save_tasks: {e}")

def load_users_data():
    return load_json(users_data_file)

def save_users_data():
    save_json(users_data_file, users_data)

# =====================
# 🌍 Language Templates
# =====================
LANG = {
    "en": {
        "welcome": """
🌟 <b>Welcome to Task Management Bot!</b> 🌟

📝 <b>Available Commands:</b>

<blockquote>
📋 <b>قائمة</b> - Create a new task list
📱 <b>مهامي</b> - Manage your tasks
🏆 <b>المشاركين</b> - View leaderboard
📊 <b>تحليل</b> - View daily achievements
</blockquote>

💡 <b>Note:</b> No need to add ! before commands

⏰ <b>Alert:</b> Lists are automatically deleted after 24 hours
""",
        "create_list_help": """
⚠️ <b>Correct Usage:</b>

<blockquote>
قائمة
First task
Second task
Third task
</blockquote>

📝 <b>Example:</b>

<blockquote>
قائمة
Study Math
Solve homework
Read a book
</blockquote>

💡 Write each task on a separate line after "قائمة"
""",
        "list_created": """
✅ <b>Your list has been successfully created, @{username}!</b>

📊 Number of tasks: <b>{count}</b>
⏰ Time remaining: <b>24 hours</b>

💡 Use <b>مهامي</b> command to manage your tasks
""",
        "no_tasks": """
📭 <b>You don't have any tasks yet</b>

💡 <b>To create a new list:</b>

<blockquote>
قائمة
First task
Second task
Third task
</blockquote>

✨ Start now and achieve your goals!
""",
        "approval_question": """
🔐 <b>Admin Approval Setting</b>

<blockquote>
Do you want to require admin approval when marking tasks as complete?

✅ <b>Yes:</b> Admin must approve each completed task
❌ <b>No:</b> Mark tasks instantly without approval
</blockquote>

💡 You can change this later
""",
        "menu_header": """
📋 <b>Tasks for @{username}</b>

<blockquote>
{progress_bar}
✅ Completed: <b>{done}/{total}</b> ({percentage}%)
⏰ Time left: <b>{time_left}</b>
</blockquote>

🎯 <b>Choose an action:</b>
""",
    },
    "ar": {
        "welcome": """
🌟 <b>أهلاً بيك في بوت إدارة المهام!</b> 🌟

📝 <b>الأوامر المتاحة:</b>

<blockquote>
📋 <b>قائمة</b> - عشان تعمل قايمة مهام جديدة
📱 <b>مهامي</b> - عشان تدير مهامك
🏆 <b>المشاركين</b> - تشوف الترتيب
📊 <b>تحليل</b> - تشوف الإنجازات اليومية
</blockquote>

💡 <b>ملحوظة:</b> مش لازم تحط ! قبل الأوامر

⏰ <b>تنبيه:</b> القوائم بتتمسح أوتوماتيك بعد 24 ساعة
""",
        "create_list_help": """
⚠️ <b>الطريقة الصح:</b>

<blockquote>
قائمة
المهمة الأولى
المهمة التانية
المهمة التالتة
</blockquote>

📝 <b>مثال:</b>

<blockquote>
قائمة
مذاكرة الرياضيات
حل الواجب
قراية كتاب
</blockquote>

💡 اكتب كل مهمة في سطر لوحدها بعد كلمة "قائمة"
""",
        "list_created": """
✅ <b>اتعملت قايمتك بنجاح يا @{username}!</b>

📊 عدد المهام: <b>{count}</b>
⏰ الوقت المتبقي: <b>24 ساعة</b>

💡 استخدم أمر <b>مهامي</b> عشان تدير مهامك
""",
        "no_tasks": """
📭 <b>معندكش مهام دلوقتي</b>

💡 <b>عشان تعمل قايمة جديدة:</b>

<blockquote>
قائمة
المهمة الأولى
المهمة التانية
المهمة التالتة
</blockquote>

✨ ابدأ دلوقتي وحقق أهدافك!
""",
        "approval_question": """
🔐 <b>إعدادات موافقة الأدمن</b>

<blockquote>
عايز لما تخلص مهمة تحتاج موافقة أدمن؟

✅ <b>أيوه:</b> الأدمن لازم يوافق على كل مهمة بتخلصها
❌ <b>لأ:</b> تحدد المهام خلاص من غير موافقة
</blockquote>

💡 تقدر تغيرها بعدين
""",
        "menu_header": """
📋 <b>مهام @{username}</b>

<blockquote>
{progress_bar}
✅ المنجز: <b>{done}/{total}</b> ({percentage}%)
⏰ الوقت المتبقي: <b>{time_left}</b>
</blockquote>

🎯 <b>اختار إجراء:</b>
""",
    }
}

# =====================
# Congrats Messages
# =====================
c1 = '''@{username} يا ابني انت المفروض متبقاش معانا هنا, انت عظيم , انت عظمة بتمشي على الارض, اتعملوا منه وخلصوا مهامكم'''
c2 = '''@{username} انسى كل الي فاتوا ... انت فخر العربي الحقيقي'''
c3 = '''@{username} فناااان , فنان يجدعان بيمشي على الارض, مش طبيعي , لا لا لا , مش طبيعي'''
c4 = '''<blockquote>{username} خد ده وقع منك 👑 </blockquote>'''

# =========================
# 🔑 BOT TOKEN
# =========================
TOKEN = "7910547966:AAHbrUIzpNPmjIRQc6OiCh1f9lzcd4TLUwI"
bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

# =========================
# 📁 Logging Configuration
# =========================
logging.basicConfig(
    filename='bot.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# =========================
# 🧠 Data Storage
# =========================
user_tasks = {}
usernames = {}
users_data = {}  # {user_id: {"language": "ar/en", "require_approval": bool}}
completion_messages = [c1, c2, c3, c4]
history = load_history()
pending_removals = {}
pending_approvals = {}  # {unique_id: {user_id, task_idx, msg_id, chat_id}}

# Load backups
try:
    backup_data = load_tasks()
    if backup_data.get("tasks"):
        for uid_str, val in backup_data["tasks"].items():
            try:
                uid = int(uid_str)
                if isinstance(val, list):
                    user_tasks[uid] = {
                        'tasks': val,
                        'created_at': datetime.now().isoformat(),
                        'username': backup_data.get("usernames", {}).get(uid_str, "Unknown")
                    }
                else:
                    user_tasks[uid] = val
            except Exception as e:
                logging.error(f"Error loading user {uid_str}: {e}")
        
        usernames = {int(uid): val for uid, val in backup_data.get("usernames", {}).items()}
        logging.info("Loaded task backup from JSON.")
except Exception as e:
    logging.error(f"Error loading backups: {e}")

# Load users data
try:
    users_data = load_users_data()
    users_data = {int(k): v for k, v in users_data.items()}
except Exception as e:
    logging.error(f"Error loading users data: {e}")

# =========================
# 🕐 Auto-delete after 24h
# =========================
def check_expired_tasks():
    while True:
        try:
            t.sleep(300)
            now = datetime.now()
            expired_users = []
            
            for uid, data in list(user_tasks.items()):
                try:
                    created_str = data.get('created_at')
                    if created_str:
                        created_at = datetime.fromisoformat(created_str)
                        if now - created_at >= timedelta(hours=24):
                            tasks = data.get('tasks', [])
                            if tasks and all(t['done'] for t in tasks):
                                today = now.strftime("%d/%m/%y")
                                username = data.get('username', usernames.get(uid, 'Unknown'))
                                if today not in history:
                                    history[today] = []
                                history[today].append(f"@{username}")
                                save_history(history)
                            expired_users.append(uid)
                except Exception as e:
                    logging.error(f"Error checking expiry for user {uid}: {e}")
            
            if expired_users:
                for uid in expired_users:
                    try:
                        del user_tasks[uid]
                    except:
                        pass
                save_tasks()
                logging.info(f"Auto-deleted {len(expired_users)} expired task lists")
        except Exception as e:
            logging.error(f"Error in check_expired_tasks: {e}")

threading.Thread(target=check_expired_tasks, daemon=True).start()

# =========================
# 🧩 Helper Functions
# =========================
def get_user_lang(user_id):
    try:
        return users_data.get(int(user_id), {}).get("language", "ar")
    except:
        return "ar"

def get_text(user_id, key):
    try:
        lang = get_user_lang(user_id)
        return LANG[lang].get(key, LANG["ar"].get(key, ""))
    except:
        return LANG["ar"].get(key, "")

def is_admin(chat_id, user_id):
    try:
        member = bot.get_chat_member(chat_id, user_id)
        return member.status in ['administrator', 'creator']
    except Exception as e:
        logging.error(f"Error checking admin status: {e}")
        return False

def get_progress_bar(done, total):
    try:
        if total == 0:
            return "░░░░░░░░░░ 0%"
        percentage = done / total
        filled = int(percentage * 10)
        bar = "█" * filled + "░" * (10 - filled)
        return f"{bar} {int(percentage * 100)}%"
    except:
        return "░░░░░░░░░░ 0%"

def format_time_left(created_str):
    try:
        created_at = datetime.fromisoformat(created_str)
        time_left = timedelta(hours=24) - (datetime.now() - created_at)
        if time_left.total_seconds() <= 0:
            return "0h 0m"
        hours = int(time_left.total_seconds() // 3600)
        minutes = int((time_left.total_seconds() % 3600) // 60)
        return f"{hours}h {minutes}m"
    except:
        return "24h 0m"

def get_task_markup(user_id):
    try:
        markup = types.InlineKeyboardMarkup()
        tasks = user_tasks.get(user_id, {}).get('tasks', [])
        require_approval = users_data.get(user_id, {}).get("require_approval", False)
        
        for i, tsk in enumerate(tasks):
            if require_approval and not tsk['done']:
                text = f"🔒 {tsk['task']}"
            else:
                text = f"✅ {tsk['task']}" if tsk['done'] else tsk['task']
            markup.add(types.InlineKeyboardButton(text=text, callback_data=f"toggle:{user_id}:{i}"))
        return markup
    except Exception as e:
        logging.error(f"Error in get_task_markup: {e}")
        return types.InlineKeyboardMarkup()

def get_removal_markup(user_id):
    try:
        markup = types.InlineKeyboardMarkup()
        tasks = user_tasks.get(user_id, {}).get('tasks', [])
        for i, tsk in enumerate(tasks):
            text = f"🗑️ {tsk['task']}"
            markup.add(types.InlineKeyboardButton(text=text, callback_data=f"remove_req:{user_id}:{i}"))
        markup.add(types.InlineKeyboardButton(text="❌ إلغاء", callback_data=f"cancel:{user_id}"))
        return markup
    except Exception as e:
        logging.error(f"Error in get_removal_markup: {e}")
        return types.InlineKeyboardMarkup()

def get_menu_markup(user_id):
    try:
        lang = get_user_lang(user_id)
        markup = types.InlineKeyboardMarkup(row_width=2)
        
        if lang == "en":
            markup.add(
                types.InlineKeyboardButton(text="📋 Show", callback_data=f"menu_show:{user_id}"),
                types.InlineKeyboardButton(text="🗑️ Remove", callback_data=f"menu_remove:{user_id}")
            )
            markup.add(
                types.InlineKeyboardButton(text="🧹 Delete All", callback_data=f"menu_delete_all:{user_id}"),
                types.InlineKeyboardButton(text="📚 Help", callback_data=f"menu_help:{user_id}")
            )
            markup.add(
                types.InlineKeyboardButton(text="⚙️ Settings", callback_data=f"menu_settings:{user_id}"),
                types.InlineKeyboardButton(text="❌ Close", callback_data=f"menu_close:{user_id}")
            )
        else:
            markup.add(
                types.InlineKeyboardButton(text="📋 عرض", callback_data=f"menu_show:{user_id}"),
                types.InlineKeyboardButton(text="🗑️ ازالة", callback_data=f"menu_remove:{user_id}")
            )
            markup.add(
                types.InlineKeyboardButton(text="🧹 حذف الكل", callback_data=f"menu_delete_all:{user_id}"),
                types.InlineKeyboardButton(text="📚 مساعدة", callback_data=f"menu_help:{user_id}")
            )
            markup.add(
                types.InlineKeyboardButton(text="⚙️ إعدادات", callback_data=f"menu_settings:{user_id}"),
                types.InlineKeyboardButton(text="❌ إغلاق", callback_data=f"menu_close:{user_id}")
            )
        
        return markup
    except Exception as e:
        logging.error(f"Error in get_menu_markup: {e}")
        return types.InlineKeyboardMarkup()

def normalize_command(text):
    try:
        if not text:
            return ""
        text = text.strip()
        if text.startswith("!"):
            text = text[1:]
        return text.lower().strip()
    except:
        return ""

def check_first_time(user_id):
    return int(user_id) not in users_data

def show_language_selection(chat_id, user_id, username):
    try:
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton(text="🇪🇬 العربية", callback_data=f"lang:ar:{user_id}"),
            types.InlineKeyboardButton(text="🇬🇧 English", callback_data=f"lang:en:{user_id}")
        )
        
        text = """
🌍 <b>Choose Your Language / اختر لغتك</b>

<blockquote>
🇪🇬 <b>العربية</b> - للغة العربية (اللهجة المصرية)
🇬🇧 <b>English</b> - For English language
</blockquote>

💡 You can change this later / يمكنك تغييرها لاحقاً
"""
        bot.send_message(chat_id, text, reply_markup=markup)
    except Exception as e:
        logging.error(f"Error in show_language_selection: {e}")

# =========================
# 💬 Commands
# =========================
@bot.message_handler(commands=['start'])
@safe_execute
def start(msg):
    try:
        user_id = msg.from_user.id
        username = msg.from_user.username or msg.from_user.first_name
        usernames[user_id] = username
        
        if check_first_time(user_id):
            show_language_selection(msg.chat.id, user_id, username)
        else:
            welcome_text = get_text(user_id, "welcome")
            bot.reply_to(msg, welcome_text)
    except Exception as e:
        logging.error(f"Error in start: {e}")

@bot.callback_query_handler(func=lambda call: call.data.startswith("lang:"))
@safe_execute
def set_language(call):
    try:
        _, lang, user_str = call.data.split(":")
        user_id = int(user_str)
        
        if call.from_user.id != user_id:
            bot.answer_callback_query(call.id, "❌ This is not for you")
            return
        
        users_data[user_id] = {
            "language": lang,
            "require_approval": False
        }
        save_users_data()
        
        welcome_text = get_text(user_id, "welcome")
        bot.edit_message_text(
            welcome_text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id
        )
        
        if lang == "ar":
            bot.answer_callback_query(call.id, "✅ اتغيرت اللغة للعربية")
        else:
            bot.answer_callback_query(call.id, "✅ Language changed to English")
    except Exception as e:
        logging.error(f"Error in set_language: {e}")
        bot.answer_callback_query(call.id, "⚠️ Error")

@bot.message_handler(func=lambda m: m.text and normalize_command(m.text).startswith("قائمة"))
@safe_execute
def create_list(msg):
    try:
        user_id = msg.from_user.id
        username = msg.from_user.username or msg.from_user.first_name
        usernames[user_id] = username
        
        if check_first_time(user_id):
            show_language_selection(msg.chat.id, user_id, username)
            return
        
        lines = msg.text.split("\n")[1:]
        
        if not lines:
            help_text = get_text(user_id, "create_list_help")
            bot.reply_to(msg, help_text)
            return

        tasks = [{'task': task.strip(), 'done': False} for task in lines if task.strip()]
        
        if not tasks:
            lang = get_user_lang(user_id)
            if lang == "ar":
                bot.reply_to(msg, "⚠️ متضفتش أي مهام. تأكد إنك كاتب المهام صح.")
            else:
                bot.reply_to(msg, "⚠️ No tasks added. Make sure you write tasks correctly.")
            return
            
        user_tasks[user_id] = {
            'tasks': tasks,
            'created_at': datetime.now().isoformat(),
            'username': username
        }
        save_tasks()
        logging.info(f"{username} created a new list with {len(tasks)} tasks.")
        
        # Ask about admin approval
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton(text="✅ Yes / أيوه", callback_data=f"approval:yes:{user_id}"),
            types.InlineKeyboardButton(text="❌ No / لأ", callback_data=f"approval:no:{user_id}")
        )
        
        approval_text = get_text(user_id, "approval_question")
        bot.send_message(msg.chat.id, approval_text, reply_markup=markup)
        
    except Exception as e:
        logging.error(f"Error in create_list: {e}")
        bot.reply_to(msg, "⚠️ حدث خطأ. حاول مرة أخرى.")

@bot.callback_query_handler(func=lambda call: call.data.startswith("approval:"))
@safe_execute
def set_approval(call):
    try:
        _, choice, user_str = call.data.split(":")
        user_id = int(user_str)
        
        if call.from_user.id != user_id:
            bot.answer_callback_query(call.id, "❌ This is not yours")
            return
        
        require_approval = (choice == "yes")
        
        if user_id not in users_data:
            users_data[user_id] = {"language": "ar", "require_approval": require_approval}
        else:
            users_data[user_id]["require_approval"] = require_approval
        
        save_users_data()
        
        lang = get_user_lang(user_id)
        username = usernames.get(user_id, call.from_user.first_name)
        task_count = len(user_tasks.get(user_id, {}).get('tasks', []))
        
        if lang == "ar":
            approval_status = "محتاج موافقة أدمن ✅" if require_approval else "مش محتاج موافقة ❌"
            success_text = f"""
✅ <b>اتعملت قايمتك بنجاح يا @{username}!</b>

📊 عدد المهام: <b>{task_count}</b>
🔐 الموافقة: <b>{approval_status}</b>
⏰ الوقت المتبقي: <b>24 ساعة</b>

💡 استخدم أمر <b>مهامي</b> عشان تدير مهامك
"""
        else:
            approval_status = "Requires admin approval ✅" if require_approval else "No approval needed ❌"
            success_text = f"""
✅ <b>Your list has been successfully created, @{username}!</b>

📊 Number of tasks: <b>{task_count}</b>
🔐 Approval: <b>{approval_status}</b>
⏰ Time remaining: <b>24 hours</b>

💡 Use <b>مهامي</b> command to manage your tasks
"""
        
        bot.edit_message_text(
            success_text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id
        )
        
        bot.answer_callback_query(call.id, "✅ Done")
        
    except Exception as e:
        logging.error(f"Error in set_approval: {e}")
        bot.answer_callback_query(call.id, "⚠️ Error")

@bot.message_handler(func=lambda m: m.text and normalize_command(m.text).startswith("مهامي"))
@safe_execute
def my_tasks_menu(msg):
    try:
        user_id = msg.from_user.id
        
        if check_first_time(user_id):
            show_language_selection(msg.chat.id, user_id, msg.from_user.username or msg.from_user.first_name)
            return
        
        if user_id not in user_tasks or not user_tasks[user_id].get('tasks'):
            no_tasks_text = get_text(user_id, "no_tasks")
            bot.reply_to(msg, no_tasks_text)
            return
        
        username = usernames.get(user_id, msg.from_user.first_name)
        tasks = user_tasks[user_id].get('tasks', [])
        done_count = sum(1 for t in tasks if t['done'])
        total_count = len(tasks)
        percentage = int(done_count/total_count*100) if total_count > 0 else 0
        
        created_str = user_tasks[user_id].get('created_at')
        time_left = format_time_left(created_str) if created_str else "24h 0m"
        progress_bar = get_progress_bar(done_count, total_count)
        
        text = get_text(user_id, "menu_header").format(
            username=username,
            progress_bar=progress_bar,
            done=done_count,
            total=total_count,
            percentage=percentage,
            time_left=time_left
        )
        
        markup = get_menu_markup(user_id)
        bot.send_message(msg.chat.id, text, reply_markup=markup)
    except Exception as e:
        logging.error(f"Error in my_tasks_menu: {e}")
        bot.reply_to(msg, "⚠️ حدث خطأ. حاول مرة أخرى.")

# =========================
# 📱 Callback Handlers
# =========================
@bot.callback_query_handler(func=lambda call: call.data.startswith("menu_"))
@safe_execute
def handle_menu(call):
    try:
        parts = call.data.split(":")
        action = parts[0]
        owner_id = int(parts[1])
        
        if call.from_user.id != owner_id:
            bot.answer_callback_query(call.id, "❌ هذه ليست قائمتك.")
            return
        
        lang = get_user_lang(owner_id)
        
        if action == "menu_show":
            tasks = user_tasks.get(owner_id, {}).get('tasks', [])
            if not tasks:
                bot.answer_callback_query(call.id, "📭 لا توجد مهام.")
                return
            
            markup = get_task_markup(owner_id)
            username = usernames.get(owner_id, call.from_user.first_name)
            
            if lang == "ar":
                text = f"""
🗒️ <b>مهام @{username}</b>

<blockquote>
💡 اضغط على أي مهمة عشان تحددها كخلصانة ✅
🔄 اضغط تاني عشان تلغيها
</blockquote>

📝 <b>قايمة المهام:</b>
"""
            else:
                text = f"""
🗒️ <b>Tasks for @{username}</b>

<blockquote>
💡 Click any task to mark it as complete ✅
🔄 Click again to cancel
</blockquote>

📝 <b>Task List:</b>
"""
            bot.edit_message_text(
                text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=markup
            )
            bot.answer_callback_query(call.id)
            
        elif action == "menu_remove":
            tasks = user_tasks.get(owner_id, {}).get('tasks', [])
            if not tasks:
                bot.answer_callback_query(call.id, "📭 لا توجد مهام للحذف.")
                return
            
            markup = get_removal_markup(owner_id)
            
            if lang == "ar":
                text = """
🗑️ <b>حذف مهمة محددة</b>

<blockquote>
⚠️ اختار المهمة اللي عايز تحذفها
🔐 هيحتاج موافقة أدمن
</blockquote>

📝 اضغط على المهمة المراد حذفها:
"""
            else:
                text = """
🗑️ <b>Remove Specific Task</b>

<blockquote>
⚠️ Choose the task you want to remove
🔐 Requires admin approval
</blockquote>

📝 Click on the task to remove:
"""
            bot.edit_message_text(
                text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=markup
            )
            bot.answer_callback_query(call.id)
            
        elif action == "menu_delete_all":
            unique_id = f"delete_all:{owner_id}:{call.message.message_id}"
            pending_removals[unique_id] = {
                'user_id': owner_id,
                'task_idx': -1,
                'msg_id': call.message.message_id,
                'chat_id': call.message.chat.id
            }
            
            username = usernames.get(owner_id, call.from_user.first_name)
            markup = types.InlineKeyboardMarkup()
            markup.add(
                types.InlineKeyboardButton(text="✅ موافقة", callback_data=f"approve:{unique_id}"),
                types.InlineKeyboardButton(text="❌ رفض", callback_data=f"reject:{unique_id}")
            )
            
            if lang == "ar":
                text = f"""
⚠️ <b>طلب حذف قائمة كاملة</b>

<blockquote>
👤 المستخدم: @{username}
📋 الإجراء: حذف القائمة بالكامل
🔐 يتطلب موافقة أحد المشرفين
</blockquote>

⏳ <b>بانتظار موافقة المشرف...</b>
"""
            else:
                text = f"""
⚠️ <b>Request to Delete Entire List</b>

<blockquote>
👤 User: @{username}
📋 Action: Delete entire list
🔐 Requires admin approval
</blockquote>

⏳ <b>Waiting for admin approval...</b>
"""
            
            bot.edit_message_text(
                text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=markup
            )
            bot.answer_callback_query(call.id, "⏳ تم إرسال الطلب")
            
        elif action == "menu_help":
            if lang == "ar":
                help_text = """
📚 <b>دليل الاستخدام الشامل</b>

━━━━━━━━━━━━━━━━━━━

📋 <b>1. إنشاء قائمة مهام:</b>

<blockquote>
الأمر: <b>قائمة</b>

مثال:
قائمة
مذاكرة الرياضيات
حل الواجب
قراءة كتاب

💡 اكتب كل مهمة في سطر منفصل
</blockquote>

━━━━━━━━━━━━━━━━━━━

📱 <b>2. عرض المهام:</b>

<blockquote>
📋 <b>عرض</b>: يعرض جميع مهامك كأزرار
✅ اضغط على أي مهمة لتحديدها كمنجزة
🔄 اضغط مرة أخرى لإلغاء التحديد
🔒 إذا فعّلت موافقة الأدمن، هتحتاج موافقته
</blockquote>

━━━━━━━━━━━━━━━━━━━

🗑️ <b>3. حذف مهمة واحدة:</b>

<blockquote>
🗑️ <b>ازالة</b>: لحذف مهمة محددة
🔐 يتطلب موافقة المشرف
⚠️ لا يمكن التراجع بعد الموافقة
</blockquote>

━━━━━━━━━━━━━━━━━━━

🧹 <b>4. حذف القائمة بالكامل:</b>

<blockquote>
🧹 <b>حذف الكل</b>: لمسح القائمة كاملة
🔐 يتطلب موافقة المشرف
⚠️ سيتم حذف جميع المهام نهائياً
</blockquote>

━━━━━━━━━━━━━━━━━━━

🏆 <b>5. أوامر إضافية:</b>

<blockquote>
🏆 <b>المشاركين</b>: ترتيب جميع المستخدمين
📊 <b>تحليل</b>: سجل الإنجازات اليومية
</blockquote>

━━━━━━━━━━━━━━━━━━━

⏰ <b>تنبيهات هامة:</b>

<blockquote>
🔴 القوائم تُحذف تلقائياً بعد 24 ساعة
🎉 عند إنهاء جميع المهام ستحصل على رسالة تهنئة
🔐 حذف المهام يتطلب موافقة مشرف المجموعة
📊 يمكنك متابعة تقدمك من خلال شريط التقدم
</blockquote>

━━━━━━━━━━━━━━━━━━━

💪 <b>نصائح للنجاح:</b>

<blockquote>
✨ ابدأ بمهام صغيرة وقابلة للتحقيق
🎯 حدد أولوياتك بوضوح
⏰ راجع قائمتك بشكل دوري
🏆 احتفل بإنجازاتك الصغيرة
</blockquote>

━━━━━━━━━━━━━━━━━━━

<b>🌟 نتمنى لك تجربة منتجة! 🌟</b>
"""
            else:
                help_text = """
📚 <b>Complete User Guide</b>

━━━━━━━━━━━━━━━━━━━

📋 <b>1. Create Task List:</b>

<blockquote>
Command: <b>قائمة</b>

Example:
قائمة
Study Math
Solve homework
Read a book

💡 Write each task on a separate line
</blockquote>

━━━━━━━━━━━━━━━━━━━

📱 <b>2. Show Tasks:</b>

<blockquote>
📋 <b>Show</b>: Displays all your tasks as buttons
✅ Click any task to mark as complete
🔄 Click again to unmark
🔒 If admin approval enabled, requires approval
</blockquote>

━━━━━━━━━━━━━━━━━━━

🗑️ <b>3. Remove Single Task:</b>

<blockquote>
🗑️ <b>Remove</b>: To delete specific task
🔐 Requires admin approval
⚠️ Cannot undo after approval
</blockquote>

━━━━━━━━━━━━━━━━━━━

🧹 <b>4. Delete Entire List:</b>

<blockquote>
🧹 <b>Delete All</b>: To delete entire list
🔐 Requires admin approval
⚠️ All tasks will be permanently deleted
</blockquote>

━━━━━━━━━━━━━━━━━━━

🏆 <b>5. Additional Commands:</b>

<blockquote>
🏆 <b>المشاركين</b>: Leaderboard of all users
📊 <b>تحليل</b>: Daily achievement history
</blockquote>

━━━━━━━━━━━━━━━━━━━

⏰ <b>Important Notes:</b>

<blockquote>
🔴 Lists auto-delete after 24 hours
🎉 Congratulations message when all tasks done
🔐 Task deletion requires admin approval
📊 Track your progress with progress bar
</blockquote>

━━━━━━━━━━━━━━━━━━━

💪 <b>Tips for Success:</b>

<blockquote>
✨ Start with small, achievable tasks
🎯 Set clear priorities
⏰ Review your list regularly
🏆 Celebrate small achievements
</blockquote>

━━━━━━━━━━━━━━━━━━━

<b>🌟 We wish you a productive experience! 🌟</b>
"""
            
            back_markup = types.InlineKeyboardMarkup()
            back_markup.add(types.InlineKeyboardButton(text="↩️ رجوع / Back", callback_data=f"back_to_menu:{owner_id}"))
            
            bot.edit_message_text(
                help_text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=back_markup
            )
            bot.answer_callback_query(call.id, "📚 Help")
            
        elif action == "menu_settings":
            # Show settings menu
            lang = get_user_lang(owner_id)
            require_approval = users_data.get(owner_id, {}).get("require_approval", False)
            
            if lang == "ar":
                approval_status = "مُفعّل ✅" if require_approval else "مُعطّل ❌"
                text = f"""
⚙️ <b>الإعدادات</b>

<blockquote>
🌍 <b>اللغة:</b> العربية 🇪🇬
🔐 <b>موافقة الأدمن:</b> {approval_status}
</blockquote>

🎯 <b>اختر إعداد للتغيير:</b>
"""
            else:
                approval_status = "Enabled ✅" if require_approval else "Disabled ❌"
                text = f"""
⚙️ <b>Settings</b>

<blockquote>
🌍 <b>Language:</b> English 🇬🇧
🔐 <b>Admin Approval:</b> {approval_status}
</blockquote>

🎯 <b>Choose a setting to change:</b>
"""
            
            settings_markup = types.InlineKeyboardMarkup()
            if lang == "ar":
                settings_markup.add(types.InlineKeyboardButton(text="🌍 تغيير اللغة", callback_data=f"settings_lang:{owner_id}"))
                settings_markup.add(types.InlineKeyboardButton(text="🔐 تبديل موافقة الأدمن", callback_data=f"settings_approval:{owner_id}"))
                settings_markup.add(types.InlineKeyboardButton(text="↩️ رجوع", callback_data=f"back_to_menu:{owner_id}"))
            else:
                settings_markup.add(types.InlineKeyboardButton(text="🌍 Change Language", callback_data=f"settings_lang:{owner_id}"))
                settings_markup.add(types.InlineKeyboardButton(text="🔐 Toggle Admin Approval", callback_data=f"settings_approval:{owner_id}"))
                settings_markup.add(types.InlineKeyboardButton(text="↩️ Back", callback_data=f"back_to_menu:{owner_id}"))
            
            bot.edit_message_text(
                text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=settings_markup
            )
            bot.answer_callback_query(call.id, "⚙️ Settings")
            
        elif action == "menu_close":
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                bot.edit_message_text("✅ تم الإغلاق / Closed", chat_id=call.message.chat.id, message_id=call.message.message_id)
            bot.answer_callback_query(call.id)
    except Exception as e:
        logging.error(f"Error in handle_menu: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ حدث خطأ")

@bot.callback_query_handler(func=lambda call: call.data.startswith("back_to_menu:"))
@safe_execute
def back_to_menu(call):
    try:
        _, owner_str = call.data.split(":", 1)
        owner_id = int(owner_str)
        
        if call.from_user.id != owner_id:
            bot.answer_callback_query(call.id, "❌ هذه ليست قائمتك.")
            return
        
        username = usernames.get(owner_id, call.from_user.first_name)
        tasks = user_tasks.get(owner_id, {}).get('tasks', [])
        done_count = sum(1 for t in tasks if t['done'])
        total_count = len(tasks)
        percentage = int(done_count/total_count*100) if total_count > 0 else 0
        
        created_str = user_tasks[owner_id].get('created_at')
        time_left = format_time_left(created_str) if created_str else "24h 0m"
        progress_bar = get_progress_bar(done_count, total_count)
        
        text = get_text(owner_id, "menu_header").format(
            username=username,
            progress_bar=progress_bar,
            done=done_count,
            total=total_count,
            percentage=percentage,
            time_left=time_left
        )
        
        markup = get_menu_markup(owner_id)
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=markup)
        bot.answer_callback_query(call.id)
    except Exception as e:
        logging.error(f"Error in back_to_menu: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ حدث خطأ")

@bot.callback_query_handler(func=lambda call: call.data.startswith("settings_"))
@safe_execute
def handle_settings(call):
    try:
        parts = call.data.split(":")
        action = parts[0]
        owner_id = int(parts[1])
        
        # IDOR Protection
        if call.from_user.id != owner_id:
            bot.answer_callback_query(call.id, "❌ هذه ليست إعداداتك / These are not your settings")
            return
        
        lang = get_user_lang(owner_id)
        
        if action == "settings_lang":
            # Show language selection
            lang_markup = types.InlineKeyboardMarkup()
            lang_markup.add(
                types.InlineKeyboardButton(text="🇪🇬 العربية", callback_data=f"change_lang:ar:{owner_id}"),
                types.InlineKeyboardButton(text="🇬🇧 English", callback_data=f"change_lang:en:{owner_id}")
            )
            lang_markup.add(types.InlineKeyboardButton(text="↩️ رجوع / Back", callback_data=f"menu_settings:{owner_id}"))
            
            if lang == "ar":
                text = """
🌍 <b>اختر اللغة</b>

<blockquote>
🇪🇬 <b>العربية</b> - اللهجة المصرية
🇬🇧 <b>English</b> - English language
</blockquote>

💡 كل الرسائل هتتغير للغة الجديدة
"""
            else:
                text = """
🌍 <b>Choose Language</b>

<blockquote>
🇪🇬 <b>العربية</b> - Egyptian Arabic
🇬🇧 <b>English</b> - English language
</blockquote>

💡 All messages will change to the new language
"""
            
            bot.edit_message_text(
                text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=lang_markup
            )
            bot.answer_callback_query(call.id)
            
        elif action == "settings_approval":
            # Toggle admin approval setting
            if owner_id not in users_data:
                users_data[owner_id] = {"language": lang, "require_approval": True}
            else:
                current = users_data[owner_id].get("require_approval", False)
                users_data[owner_id]["require_approval"] = not current
            
            save_users_data()
            
            require_approval = users_data[owner_id]["require_approval"]
            
            if lang == "ar":
                status = "مُفعّل ✅" if require_approval else "مُعطّل ❌"
                text = f"""
🔐 <b>تم تغيير إعداد موافقة الأدمن</b>

<blockquote>
الحالة الجديدة: <b>{status}</b>
</blockquote>

💡 {"دلوقتي لازم أدمن يوافق لما تخلص مهمة" if require_approval else "دلوقتي تقدر تخلص المهام من غير موافقة"}
"""
            else:
                status = "Enabled ✅" if require_approval else "Disabled ❌"
                text = f"""
🔐 <b>Admin Approval Setting Changed</b>

<blockquote>
New Status: <b>{status}</b>
</blockquote>

💡 {"Now admin approval required to complete tasks" if require_approval else "Now you can complete tasks without approval"}
"""
            
            settings_markup = types.InlineKeyboardMarkup()
            if lang == "ar":
                settings_markup.add(types.InlineKeyboardButton(text="↩️ رجوع للإعدادات", callback_data=f"menu_settings:{owner_id}"))
            else:
                settings_markup.add(types.InlineKeyboardButton(text="↩️ Back to Settings", callback_data=f"menu_settings:{owner_id}"))
            
            bot.edit_message_text(
                text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=settings_markup
            )
            bot.answer_callback_query(call.id, "✅ تم التغيير / Changed")
            
    except Exception as e:
        logging.error(f"Error in handle_settings: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ حدث خطأ / Error")

@bot.callback_query_handler(func=lambda call: call.data.startswith("change_lang:"))
@safe_execute
def change_language(call):
    try:
        _, new_lang, user_str = call.data.split(":")
        user_id = int(user_str)
        
        # IDOR Protection
        if call.from_user.id != user_id:
            bot.answer_callback_query(call.id, "❌ This is not for you")
            return
        
        old_lang = get_user_lang(user_id)
        
        if user_id not in users_data:
            users_data[user_id] = {"language": new_lang, "require_approval": False}
        else:
            users_data[user_id]["language"] = new_lang
        
        save_users_data()
        
        if new_lang == "ar":
            text = """
✅ <b>تم تغيير اللغة للعربية</b>

<blockquote>
🎉 دلوقتي كل الرسائل هتبقى بالعربي (اللهجة المصرية)
</blockquote>

💡 تقدر ترجع للإعدادات وتغيرها في أي وقت
"""
        else:
            text = """
✅ <b>Language Changed to English</b>

<blockquote>
🎉 All messages will now be in English
</blockquote>

💡 You can change it back anytime in settings
"""
        
        settings_markup = types.InlineKeyboardMarkup()
        if new_lang == "ar":
            settings_markup.add(types.InlineKeyboardButton(text="↩️ رجوع للإعدادات", callback_data=f"menu_settings:{user_id}"))
        else:
            settings_markup.add(types.InlineKeyboardButton(text="↩️ Back to Settings", callback_data=f"menu_settings:{user_id}"))
        
        bot.edit_message_text(
            text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=settings_markup
        )
        
        if new_lang == "ar":
            bot.answer_callback_query(call.id, "✅ اتغيرت للعربي")
        else:
            bot.answer_callback_query(call.id, "✅ Changed to English")
            
    except Exception as e:
        logging.error(f"Error in change_language: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ Error")

@bot.callback_query_handler(func=lambda call: call.data.startswith("toggle:"))
@safe_execute
def toggle_task(call):
    try:
        _, owner_str, idx_str = call.data.split(":")
        owner_id = int(owner_str)
        idx = int(idx_str)

        if call.from_user.id != owner_id:
            bot.answer_callback_query(call.id, "❌ لا يمكنك تعديل مهام غيرك.")
            return

        tasks = user_tasks.get(owner_id, {}).get('tasks', [])
        if not tasks or not (0 <= idx < len(tasks)):
            bot.answer_callback_query(call.id, "❌ مهمة غير موجودة.")
            return

        require_approval = users_data.get(owner_id, {}).get("require_approval", False)
        
        # If requires approval and task not done yet
        if require_approval and not tasks[idx]['done']:
            unique_id = f"task_approval:{owner_id}:{idx}:{call.message.message_id}"
            pending_approvals[unique_id] = {
                'user_id': owner_id,
                'task_idx': idx,
                'msg_id': call.message.message_id,
                'chat_id': call.message.chat.id
            }
            
            username = usernames.get(owner_id, call.from_user.first_name)
            task_name = tasks[idx]['task']
            markup = types.InlineKeyboardMarkup()
            markup.add(
                types.InlineKeyboardButton(text="✅ موافقة", callback_data=f"approve_task:{unique_id}"),
                types.InlineKeyboardButton(text="❌ رفض", callback_data=f"reject_task:{unique_id}")
            )
            
            lang = get_user_lang(owner_id)
            if lang == "ar":
                approval_msg = f"""
🔐 <b>طلب موافقة على إنجاز مهمة</b>

<blockquote>
👤 المستخدم: @{username}
📝 المهمة: <b>{task_name}</b>
</blockquote>

⏳ <b>بانتظار موافقة المشرف...</b>
"""
            else:
                approval_msg = f"""
🔐 <b>Task Completion Approval Request</b>

<blockquote>
👤 User: @{username}
📝 Task: <b>{task_name}</b>
</blockquote>

⏳ <b>Waiting for admin approval...</b>
"""
            
            bot.send_message(call.message.chat.id, approval_msg, reply_markup=markup)
            bot.answer_callback_query(call.id, "⏳ تم إرسال طلب الموافقة")
            return

        # Toggle task
        tasks[idx]['done'] = not tasks[idx]['done']
        save_tasks()
        logging.info(f"{usernames.get(owner_id, 'Unknown')} toggled task {idx} -> {tasks[idx]['done']}")

        try:
            bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=get_task_markup(owner_id)
            )
        except Exception as e:
            logging.error(f"Failed to update markup: {e}")

        status = "✅ تم تحديد المهمة" if tasks[idx]['done'] else "🔄 تم الإلغاء"
        bot.answer_callback_query(call.id, status)

        # Check if all done
        if all(t['done'] for t in tasks) and tasks:
            username = usernames.get(owner_id, call.from_user.first_name)
            msg = random.choice(completion_messages).format(username=username)
            bot.send_message(call.message.chat.id, msg)
            logging.info(f"{username} completed all tasks.")
    except Exception as e:
        logging.error(f"Error in toggle_task: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ حدث خطأ")

@bot.callback_query_handler(func=lambda call: call.data.startswith("approve_task:") or call.data.startswith("reject_task:"))
@safe_execute
def handle_task_approval(call):
    try:
        action, unique_id = call.data.split(":", 1)
        
        if unique_id not in pending_approvals:
            bot.answer_callback_query(call.id, "❌ انتهت صلاحية هذا الطلب")
            return
        
        if not is_admin(call.message.chat.id, call.from_user.id):
            bot.answer_callback_query(call.id, "❌ للمشرفين فقط")
            return
        
        data = pending_approvals[unique_id]
        owner_id = data['user_id']
        task_idx = data['task_idx']
        admin_username = call.from_user.username or call.from_user.first_name
        owner_username = usernames.get(owner_id, "Unknown")
        
        tasks = user_tasks.get(owner_id, {}).get('tasks', [])
        if not tasks or not (0 <= task_idx < len(tasks)):
            bot.answer_callback_query(call.id, "❌ المهمة غير موجودة")
            return
        
        task_name = tasks[task_idx]['task']
        lang = get_user_lang(owner_id)
        
        if action == "approve_task":
            tasks[task_idx]['done'] = True
            save_tasks()
            
            if lang == "ar":
                result_text = f"""
✅ <b>تمت الموافقة على المهمة</b>

<blockquote>
👤 المستخدم: @{owner_username}
📝 المهمة: <b>{task_name}</b>
✅ تمت الموافقة بواسطة: @{admin_username}
</blockquote>
"""
            else:
                result_text = f"""
✅ <b>Task Approved</b>

<blockquote>
👤 User: @{owner_username}
📝 Task: <b>{task_name}</b>
✅ Approved by: @{admin_username}
</blockquote>
"""
            
            bot.edit_message_text(result_text, chat_id=call.message.chat.id, message_id=call.message.message_id)
            bot.answer_callback_query(call.id, "✅ تمت الموافقة")
            
            # Check if all tasks completed
            if all(t['done'] for t in tasks):
                msg = random.choice(completion_messages).format(username=owner_username)
                bot.send_message(call.message.chat.id, msg)
        else:
            if lang == "ar":
                result_text = f"""
❌ <b>تم رفض الطلب</b>

<blockquote>
👤 المستخدم: @{owner_username}
📝 المهمة: <b>{task_name}</b>
❌ تم الرفض بواسطة: @{admin_username}
</blockquote>
"""
            else:
                result_text = f"""
❌ <b>Request Rejected</b>

<blockquote>
👤 User: @{owner_username}
📝 Task: <b>{task_name}</b>
❌ Rejected by: @{admin_username}
</blockquote>
"""
            
            bot.edit_message_text(result_text, chat_id=call.message.chat.id, message_id=call.message.message_id)
            bot.answer_callback_query(call.id, "❌ تم الرفض")
        
        del pending_approvals[unique_id]
    except Exception as e:
        logging.error(f"Error in handle_task_approval: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ حدث خطأ")

@bot.callback_query_handler(func=lambda call: call.data.startswith("remove_req:"))
@safe_execute
def request_removal(call):
    try:
        _, owner_str, idx_str = call.data.split(":")
        owner_id = int(owner_str)
        idx = int(idx_str)

        if call.from_user.id != owner_id:
            bot.answer_callback_query(call.id, "❌ هذه ليست قائمتك.")
            return

        tasks = user_tasks.get(owner_id, {}).get('tasks', [])
        if not tasks or not (0 <= idx < len(tasks)):
            bot.answer_callback_query(call.id, "❌ مهمة غير موجودة.")
            return

        task_name = tasks[idx]['task']
        unique_id = f"remove:{owner_id}:{idx}:{call.message.message_id}"
        pending_removals[unique_id] = {
            'user_id': owner_id,
            'task_idx': idx,
            'msg_id': call.message.message_id,
            'chat_id': call.message.chat.id
        }

        username = usernames.get(owner_id, call.from_user.first_name)
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton(text="✅ موافقة", callback_data=f"approve:{unique_id}"),
            types.InlineKeyboardButton(text="❌ رفض", callback_data=f"reject:{unique_id}")
        )

        lang = get_user_lang(owner_id)
        if lang == "ar":
            text = f"""
⚠️ <b>طلب حذف مهمة</b>

<blockquote>
👤 المستخدم: @{username}
📝 المهمة: <b>{task_name}</b>
🔐 يتطلب موافقة أحد المشرفين
</blockquote>

⏳ <b>بانتظار موافقة المشرف...</b>
"""
        else:
            text = f"""
⚠️ <b>Task Removal Request</b>

<blockquote>
👤 User: @{username}
📝 Task: <b>{task_name}</b>
🔐 Requires admin approval
</blockquote>

⏳ <b>Waiting for admin approval...</b>
"""

        bot.edit_message_text(
            text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=markup
        )
        bot.answer_callback_query(call.id, "⏳ تم إرسال الطلب")
    except Exception as e:
        logging.error(f"Error in request_removal: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ حدث خطأ")

@bot.callback_query_handler(func=lambda call: call.data.startswith("approve:") or call.data.startswith("reject:"))
@safe_execute
def handle_approval(call):
    try:
        action, unique_id = call.data.split(":", 1)
        
        if unique_id not in pending_removals:
            bot.answer_callback_query(call.id, "❌ انتهت صلاحية هذا الطلب")
            return
        
        if not is_admin(call.message.chat.id, call.from_user.id):
            bot.answer_callback_query(call.id, "❌ للمشرفين فقط")
            return
        
        data = pending_removals[unique_id]
        owner_id = data['user_id']
        task_idx = data['task_idx']
        admin_username = call.from_user.username or call.from_user.first_name
        owner_username = usernames.get(owner_id, "Unknown")
        lang = get_user_lang(owner_id)
        
        if action == "approve":
            if task_idx == -1:
                if owner_id in user_tasks:
                    del user_tasks[owner_id]
                    save_tasks()
                    
                    if lang == "ar":
                        text = f"""
✅ <b>تمت الموافقة على الحذف</b>

<blockquote>
👤 المستخدم: @{owner_username}
📋 الإجراء: حذف القائمة بالكامل
✅ تمت الموافقة بواسطة: @{admin_username}
</blockquote>

🎉 <b>تم حذف القائمة بنجاح!</b>
"""
                    else:
                        text = f"""
✅ <b>Deletion Approved</b>

<blockquote>
👤 User: @{owner_username}
📋 Action: Delete entire list
✅ Approved by: @{admin_username}
</blockquote>

🎉 <b>List successfully deleted!</b>
"""
                    
                    bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id)
                    logging.info(f"Admin {admin_username} approved full deletion for {owner_username}")
            else:
                tasks = user_tasks.get(owner_id, {}).get('tasks', [])
                if tasks and 0 <= task_idx < len(tasks):
                    removed_task = tasks.pop(task_idx)
                    save_tasks()
                    
                    if lang == "ar":
                        text = f"""
✅ <b>تمت الموافقة على الحذف</b>

<blockquote>
👤 المستخدم: @{owner_username}
📝 المهمة المحذوفة: <b>{removed_task['task']}</b>
✅ تمت الموافقة بواسطة: @{admin_username}
</blockquote>

🎉 <b>تم حذف المهمة بنجاح!</b>
"""
                    else:
                        text = f"""
✅ <b>Deletion Approved</b>

<blockquote>
👤 User: @{owner_username}
📝 Deleted task: <b>{removed_task['task']}</b>
✅ Approved by: @{admin_username}
</blockquote>

🎉 <b>Task successfully deleted!</b>
"""
                    
                    bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id)
                    logging.info(f"Admin {admin_username} approved task removal for {owner_username}")
            
            bot.answer_callback_query(call.id, "✅ تمت الموافقة")
        else:
            if lang == "ar":
                text = f"""
❌ <b>تم رفض الطلب</b>

<blockquote>
👤 المستخدم: @{owner_username}
❌ تم الرفض بواسطة: @{admin_username}
</blockquote>

💡 <b>لم يتم إجراء أي تغيير</b>
"""
            else:
                text = f"""
❌ <b>Request Rejected</b>

<blockquote>
👤 User: @{owner_username}
❌ Rejected by: @{admin_username}
</blockquote>

💡 <b>No changes made</b>
"""
            
            bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id)
            bot.answer_callback_query(call.id, "❌ تم الرفض")
            logging.info(f"Admin {admin_username} rejected removal request")
        
        del pending_removals[unique_id]
    except Exception as e:
        logging.error(f"Error in handle_approval: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ حدث خطأ")

@bot.callback_query_handler(func=lambda call: call.data.startswith("cancel:"))
@safe_execute
def cancel_action(call):
    try:
        _, owner_str = call.data.split(":")
        owner_id = int(owner_str)
        
        if call.from_user.id != owner_id:
            bot.answer_callback_query(call.id, "❌ هذه ليست قائمتك")
            return
        
        username = usernames.get(owner_id, call.from_user.first_name)
        tasks = user_tasks.get(owner_id, {}).get('tasks', [])
        done_count = sum(1 for t in tasks if t['done'])
        total_count = len(tasks)
        percentage = int(done_count/total_count*100) if total_count > 0 else 0
        
        created_str = user_tasks[owner_id].get('created_at')
        time_left = format_time_left(created_str) if created_str else "24h 0m"
        progress_bar = get_progress_bar(done_count, total_count)
        
        text = get_text(owner_id, "menu_header").format(
            username=username,
            progress_bar=progress_bar,
            done=done_count,
            total=total_count,
            percentage=percentage,
            time_left=time_left
        )
        
        markup = get_menu_markup(owner_id)
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=markup)
        bot.answer_callback_query(call.id, "✅ تم الإلغاء")
    except Exception as e:
        logging.error(f"Error in cancel_action: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ حدث خطأ")

# =========================
# 🏆 Other Commands
# =========================
@bot.message_handler(func=lambda m: m.text and normalize_command(m.text).startswith("المشاركين"))
@safe_execute
def leaderboard(msg):
    try:
        user_id = msg.from_user.id
        
        if check_first_time(user_id):
            show_language_selection(msg.chat.id, user_id, msg.from_user.username or msg.from_user.first_name)
            return
        
        if not user_tasks:
            lang = get_user_lang(user_id)
            if lang == "ar":
                text = """
📭 <b>مفيش مشاركين لسه</b>

💡 كن أول واحد يبدأ! استخدم الأمر:
<blockquote>قائمة</blockquote>
"""
            else:
                text = """
📭 <b>No participants yet</b>

💡 Be the first to start! Use the command:
<blockquote>قائمة</blockquote>
"""
            bot.reply_to(msg, text)
            return

        ranking = []
        for uid, data in user_tasks.items():
            tasks = data.get('tasks', [])
            done_all = all(t['done'] for t in tasks) if tasks else False
            username = data.get('username', usernames.get(uid, 'Unknown'))
            done_count = sum(1 for t in tasks if t['done'])
            total = len(tasks)
            ranking.append((uid, username, done_all, done_count, total))
        
        ranking.sort(key=lambda x: (x[2], x[3], -x[4]), reverse=True)
        
        lang = get_user_lang(user_id)
        if lang == "ar":
            text = "🏆 <b>قائمة المشاركين</b>\n\n"
        else:
            text = "🏆 <b>Leaderboard</b>\n\n"
        
        for i, (_, username, done_all, done_count, total) in enumerate(ranking, 1):
            if i == 1 and done_all:
                medal = "🥇"
            elif i == 2 and done_all:
                medal = "🥈"
            elif i == 3 and done_all:
                medal = "🥉"
            else:
                medal = "✅" if done_all else "❌"
            
            percentage = int(done_count/total*100) if total > 0 else 0
            progress = get_progress_bar(done_count, total)
            text += f"{medal} @{username}\n{progress}\n<b>{done_count}/{total}</b> ({percentage}%)\n\n"
        
        if lang == "ar":
            text += "\n💪 <b>استمروا في التقدم!</b>"
        else:
            text += "\n💪 <b>Keep up the progress!</b>"
        
        bot.reply_to(msg, text)
    except Exception as e:
        logging.error(f"Error in leaderboard: {e}\n{traceback.format_exc()}")
        bot.reply_to(msg, "⚠️ حدث خطأ. حاول مرة أخرى.")

@bot.message_handler(func=lambda m: m.text and normalize_command(m.text).startswith("تحليل"))
@safe_execute
def analysis(msg):
    try:
        user_id = msg.from_user.id
        
        if check_first_time(user_id):
            show_language_selection(msg.chat.id, user_id, msg.from_user.username or msg.from_user.first_name)
            return
        
        # Check if user is admin
        if not is_admin(msg.chat.id, user_id):
            lang = get_user_lang(user_id)
            if lang == "ar":
                text = "🔐 <b>هذا الأمر متاح للمشرفين فقط</b>"
            else:
                text = "🔐 <b>This command is only available for admins</b>"
            bot.reply_to(msg, text)
            return
        
        if not history:
            lang = get_user_lang(user_id)
            if lang == "ar":
                text = """
📭 <b>مفيش سجل إنجازات لسه</b>

<blockquote>
💡 السجل بيتحفظ أوتوماتيك لما:
- تخلص كل المهام قبل ما تعدي الـ 24 ساعة
- تعدي 24 ساعة على قائمة مكتملة
</blockquote>

🎯 ابدأ دلوقتي وسجل إنجازك!
"""
            else:
                text = """
📭 <b>No achievement history yet</b>

<blockquote>
💡 History is saved automatically when:
- Complete all tasks before 24 hours
- 24 hours pass on a completed list
</blockquote>

🎯 Start now and record your achievement!
"""
            bot.reply_to(msg, text)
            return
        
        # Show analysis period options
        lang = get_user_lang(user_id)
        markup = types.InlineKeyboardMarkup(row_width=2)
        
        if lang == "ar":
            markup.add(
                types.InlineKeyboardButton(text="📅 اليوم", callback_data=f"analysis:today:{user_id}"),
                types.InlineKeyboardButton(text="📆 آخر أسبوع", callback_data=f"analysis:week:{user_id}")
            )
            markup.add(
                types.InlineKeyboardButton(text="🗓️ آخر شهر", callback_data=f"analysis:month:{user_id}"),
                types.InlineKeyboardButton(text="📊 كل السجل", callback_data=f"analysis:all:{user_id}")
            )
            text = """
📊 <b>تحليل الإنجاز اليومي</b>

<blockquote>
📅 <b>اليوم</b> - إنجازات اليوم فقط
📆 <b>آخر أسبوع</b> - آخر 7 أيام
🗓️ <b>آخر شهر</b> - آخر 30 يوم
📊 <b>كل السجل</b> - كل الإنجازات المسجلة
</blockquote>

🎯 <b>اختر الفترة الزمنية:</b>
"""
        else:
            markup.add(
                types.InlineKeyboardButton(text="📅 Today", callback_data=f"analysis:today:{user_id}"),
                types.InlineKeyboardButton(text="📆 Last Week", callback_data=f"analysis:week:{user_id}")
            )
            markup.add(
                types.InlineKeyboardButton(text="🗓️ Last Month", callback_data=f"analysis:month:{user_id}"),
                types.InlineKeyboardButton(text="📊 All History", callback_data=f"analysis:all:{user_id}")
            )
            text = """
📊 <b>Daily Achievement Analysis</b>

<blockquote>
📅 <b>Today</b> - Today's achievements only
📆 <b>Last Week</b> - Last 7 days
🗓️ <b>Last Month</b> - Last 30 days
📊 <b>All History</b> - All recorded achievements
</blockquote>

🎯 <b>Choose time period:</b>
"""
        
        bot.send_message(msg.chat.id, text, reply_markup=markup)
        
    except Exception as e:
        logging.error(f"Error in analysis: {e}\n{traceback.format_exc()}")
        bot.reply_to(msg, "⚠️ حدث خطأ. حاول مرة أخرى.")

@bot.callback_query_handler(func=lambda call: call.data.startswith("analysis:"))
@safe_execute
def show_analysis(call):
    try:
        _, period, user_str = call.data.split(":")
        user_id = int(user_str)
        
        # IDOR Protection
        if call.from_user.id != user_id:
            bot.answer_callback_query(call.id, "❌ This is not for you")
            return
        
        # Double check admin status
        if not is_admin(call.message.chat.id, user_id):
            bot.answer_callback_query(call.id, "🔐 Admins only")
            return
        
        lang = get_user_lang(user_id)
        today = datetime.now().date()
        
        # Filter history based on period
        filtered_history = {}
        
        for day_str, users in history.items():
            try:
                # Parse date (format: DD/MM/YY)
                day_parts = day_str.split("/")
                day_date = datetime(2000 + int(day_parts[2]), int(day_parts[1]), int(day_parts[0])).date()
                
                if period == "today":
                    if day_date == today:
                        filtered_history[day_str] = users
                elif period == "week":
                    if (today - day_date).days <= 7:
                        filtered_history[day_str] = users
                elif period == "month":
                    if (today - day_date).days <= 30:
                        filtered_history[day_str] = users
                else:  # all
                    filtered_history[day_str] = users
            except Exception as e:
                logging.error(f"Error parsing date {day_str}: {e}")
                continue
        
        if not filtered_history:
            if lang == "ar":
                text = "📭 <b>مفيش إنجازات في الفترة دي</b>"
            else:
                text = "📭 <b>No achievements in this period</b>"
            bot.answer_callback_query(call.id, text, show_alert=True)
            return
        
        # Build report
        if lang == "ar":
            period_names = {
                "today": "اليوم",
                "week": "آخر أسبوع",
                "month": "آخر شهر",
                "all": "كل السجل"
            }
            text = f"📊 <b>تحليل الإنجاز - {period_names[period]}</b>\n\n"
        else:
            period_names = {
                "today": "Today",
                "week": "Last Week",
                "month": "Last Month",
                "all": "All History"
            }
            text = f"📊 <b>Achievement Analysis - {period_names[period]}</b>\n\n"
        
        # Count statistics
        total_completions = 0
        user_stats = {}
        
        for day in sorted(filtered_history.keys(), reverse=True):
            users = filtered_history[day]
            total_completions += len(users)
            
            text += f"📅 <b>{day}</b>\n"
            text += "<blockquote>"
            for user in users:
                text += f"✅ {user}\n"
                # Count per user
                if user not in user_stats:
                    user_stats[user] = 0
                user_stats[user] += 1
            text += "</blockquote>\n"
        
        # Add summary
        text += "\n━━━━━━━━━━━━━━━━━━━\n\n"
        
        if lang == "ar":
            text += f"📈 <b>الإحصائيات:</b>\n\n"
            text += f"📊 إجمالي الإنجازات: <b>{total_completions}</b>\n"
            text += f"👥 عدد المشاركين: <b>{len(user_stats)}</b>\n"
            text += f"📆 عدد الأيام: <b>{len(filtered_history)}</b>\n\n"
            
            if user_stats:
                text += "🏆 <b>أكثر المنجزين:</b>\n"
                top_users = sorted(user_stats.items(), key=lambda x: x[1], reverse=True)[:5]
                for i, (user, count) in enumerate(top_users, 1):
                    medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "🏅"
                    text += f"{medal} {user}: <b>{count}</b> مرة\n"
        else:
            text += f"📈 <b>Statistics:</b>\n\n"
            text += f"📊 Total Completions: <b>{total_completions}</b>\n"
            text += f"👥 Participants: <b>{len(user_stats)}</b>\n"
            text += f"📆 Days: <b>{len(filtered_history)}</b>\n\n"
            
            if user_stats:
                text += "🏆 <b>Top Achievers:</b>\n"
                top_users = sorted(user_stats.items(), key=lambda x: x[1], reverse=True)[:5]
                for i, (user, count) in enumerate(top_users, 1):
                    medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "🏅"
                    text += f"{medal} {user}: <b>{count}</b> times\n"
        
        # Add back button
        back_markup = types.InlineKeyboardMarkup()
        if lang == "ar":
            back_markup.add(types.InlineKeyboardButton(text="↩️ رجوع", callback_data=f"back_analysis:{user_id}"))
        else:
            back_markup.add(types.InlineKeyboardButton(text="↩️ Back", callback_data=f"back_analysis:{user_id}"))
        
        bot.edit_message_text(
            text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=back_markup
        )
        bot.answer_callback_query(call.id)
        
    except Exception as e:
        logging.error(f"Error in show_analysis: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ حدث خطأ / Error")

@bot.callback_query_handler(func=lambda call: call.data.startswith("back_analysis:"))
@safe_execute
def back_to_analysis_menu(call):
    try:
        _, user_str = call.data.split(":", 1)
        user_id = int(user_str)
        
        # IDOR Protection
        if call.from_user.id != user_id:
            bot.answer_callback_query(call.id, "❌ This is not for you")
            return
        
        lang = get_user_lang(user_id)
        markup = types.InlineKeyboardMarkup(row_width=2)
        
        if lang == "ar":
            markup.add(
                types.InlineKeyboardButton(text="📅 اليوم", callback_data=f"analysis:today:{user_id}"),
                types.InlineKeyboardButton(text="📆 آخر أسبوع", callback_data=f"analysis:week:{user_id}")
            )
            markup.add(
                types.InlineKeyboardButton(text="🗓️ آخر شهر", callback_data=f"analysis:month:{user_id}"),
                types.InlineKeyboardButton(text="📊 كل السجل", callback_data=f"analysis:all:{user_id}")
            )
            text = """
📊 <b>تحليل الإنجاز اليومي</b>

<blockquote>
📅 <b>اليوم</b> - إنجازات اليوم فقط
📆 <b>آخر أسبوع</b> - آخر 7 أيام
🗓️ <b>آخر شهر</b> - آخر 30 يوم
📊 <b>كل السجل</b> - كل الإنجازات المسجلة
</blockquote>

🎯 <b>اختر الفترة الزمنية:</b>
"""
        else:
            markup.add(
                types.InlineKeyboardButton(text="📅 Today", callback_data=f"analysis:today:{user_id}"),
                types.InlineKeyboardButton(text="📆 Last Week", callback_data=f"analysis:week:{user_id}")
            )
            markup.add(
                types.InlineKeyboardButton(text="🗓️ Last Month", callback_data=f"analysis:month:{user_id}"),
                types.InlineKeyboardButton(text="📊 All History", callback_data=f"analysis:all:{user_id}")
            )
            text = """
📊 <b>Daily Achievement Analysis</b>

<blockquote>
📅 <b>Today</b> - Today's achievements only
📆 <b>Last Week</b> - Last 7 days
🗓️ <b>Last Month</b> - Last 30 days
📊 <b>All History</b> - All recorded achievements
</blockquote>

🎯 <b>Choose time period:</b>
"""
        
        bot.edit_message_text(
            text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=markup
        )
        bot.answer_callback_query(call.id)
        
    except Exception as e:
        logging.error(f"Error in back_to_analysis_menu: {e}\n{traceback.format_exc()}")
        bot.answer_callback_query(call.id, "⚠️ حدث خطأ / Error")

# =========================
# ❓ Handle wrong commands
# =========================
@bot.message_handler(func=lambda m: m.text and (m.text.startswith("!") or any(cmd in normalize_command(m.text) for cmd in ["قائمه", "مهامى", "مساعده", "مساعدة"])))
@safe_execute
def handle_wrong_commands(msg):
    try:
        user_id = msg.from_user.id
        
        if check_first_time(user_id):
            show_language_selection(msg.chat.id, user_id, msg.from_user.username or msg.from_user.first_name)
            return
        
        text = normalize_command(msg.text)
        lang = get_user_lang(user_id)
        
        suggestions = {
            "قائمه": "قائمة",
            "مهامى": "مهامي",
            "مساعده": "مهامي",
            "مساعدة": "مهامي"
        }
        
        if msg.text.startswith("!"):
            if lang == "ar":
                help_text = """
⚠️ <b>مش لازم تحط علامة ! قبل الأوامر</b>

<blockquote>
✅ الطريقة الصح:
قائمة

❌ الطريقة الغلط:
!قائمة
</blockquote>

💡 اكتب اسم الأمر على طول
"""
            else:
                help_text = """
⚠️ <b>No need to add ! before commands</b>

<blockquote>
✅ Correct way:
قائمة

❌ Wrong way:
!قائمة
</blockquote>

💡 Just type the command name directly
"""
            bot.reply_to(msg, help_text)
            return
        
        for wrong, correct in suggestions.items():
            if wrong in text:
                if lang == "ar":
                    help_text = f"""
⚠️ <b>تنسيق الأمر مش صح</b>

<blockquote>
❌ كتبت: <b>{wrong}</b>
✅ الصحيح: <b>{correct}</b>
</blockquote>

💡 اتأكد إنك كاتب الأمر صح
"""
                else:
                    help_text = f"""
⚠️ <b>Command format incorrect</b>

<blockquote>
❌ You wrote: <b>{wrong}</b>
✅ Correct: <b>{correct}</b>
</blockquote>

💡 Make sure you write the command correctly
"""
                bot.reply_to(msg, help_text)
                return
    except Exception as e:
        logging.error(f"Error in handle_wrong_commands: {e}\n{traceback.format_exc()}")

# =========================
# 🔄 Catch-all error handler
# =========================
@bot.message_handler(func=lambda message: True)
@safe_execute
def catch_all(msg):
    try:
        # Silent catch-all to prevent crashes
        pass
    except:
        pass

# =========================
# 🚀 Run Bot with infinite recovery
# =========================
def run_bot():
    retry_count = 0
    max_retries = 5
    
    while True:
        try:
            logging.info(f"Bot starting... (attempt {retry_count + 1})")
            print(f"🤖 Bot is running... (attempt {retry_count + 1})")
            bot.polling(non_stop=True, timeout=60, long_polling_timeout=60)
        except KeyboardInterrupt:
            logging.info("Bot stopped by user")
            print("\n👋 Bot stopped by user")
            break
        except Exception as e:
            retry_count += 1
            logging.error(f"Bot crashed (attempt {retry_count}): {e}\n{traceback.format_exc()}")
            print(f"⚠️ Bot crashed (attempt {retry_count}), restarting in 5 seconds...")
            
            if retry_count >= max_retries:
                wait_time = 60
                print(f"⚠️ Too many failures. Waiting {wait_time} seconds before retry...")
                t.sleep(wait_time)
                retry_count = 0
            else:
                t.sleep(5)

if __name__ == "__main__":
    try:
        print("🚀 Starting Telegram Task Bot...")
        print("📝 Loading data...")
        print(f"✅ Loaded {len(user_tasks)} task lists")
        print(f"✅ Loaded {len(users_data)} user profiles")
        print(f"✅ Loaded {len(history)} history entries")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        run_bot()
    except Exception as e:
        logging.critical(f"Fatal error: {e}\n{traceback.format_exc()}")
        print(f"❌ Fatal error: {e}")
        print("Restarting in 10 seconds...")
        t.sleep(10)
        run_bot()