import telebot
import logging
import requests
import json
import hashlib
import time
import sqlite3
from datetime import datetime
from telebot import types
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
import random
import string
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot Token
BOT_TOKEN = '8135470176:AAEWcloNYSjivsfaC-DZ7qngt6Kd_NrIwaU'

# Telegram Channel/Contact Info
TELEGRAM_CHANNEL = 'https://t.me/engturbo_team'
TELEGRAM_CHANNEL1 = 'https://t.me/engturbo_team'

# Admin ID for statistics
ADMIN_ID = '8102813741'

# Initialize bot
bot = telebot.TeleBot(BOT_TOKEN)

# User data storage
user_data = {}

def clean_user(user_id):
    """Clean up user data"""
    if user_id in user_data:
        del user_data[user_id]

# Create session with retry
def create_session():
    session = requests.Session()
    retry_strategy = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session

def curl_post(url, data, headers=None):
    """Function to send POST requests with retry"""
    if headers is None:
        headers = {}
    
    if 'User-Agent' not in headers:
        headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    
    session = create_session()
    try:
        response = session.post(url, data=data, headers=headers, timeout=30)
        return response.text
    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to connect to server: {str(e)}")
    finally:
        session.close()

# Initialize database
def init_database():
    conn = sqlite3.connect('bot_users.db')
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        last_name TEXT,
        phone_number TEXT,
        usage_count INTEGER DEFAULT 0,
        success_count INTEGER DEFAULT 0,
        last_used TIMESTAMP,
        registered_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS statistics (
        total_users INTEGER DEFAULT 0,
        total_requests INTEGER DEFAULT 0,
        total_success INTEGER DEFAULT 0,
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cursor.execute('SELECT COUNT(*) FROM statistics')
    if cursor.fetchone()[0] == 0:
        cursor.execute('INSERT INTO statistics (total_users, total_requests, total_success) VALUES (0, 0, 0)')
    
    conn.commit()
    conn.close()

# Add new user
def add_user(user_id, username, first_name, last_name, phone_number):
    conn = sqlite3.connect('bot_users.db')
    cursor = conn.cursor()
    
    cursor.execute('''
    INSERT OR IGNORE INTO users (user_id, username, first_name, last_name, phone_number, registered_date)
    VALUES (?, ?, ?, ?, ?, datetime('now'))
    ''', (user_id, username, first_name, last_name, phone_number))
    
    conn.commit()
    conn.close()

# Update user usage
def update_user_usage(user_id, phone_number, service_type, success=False):
    conn = sqlite3.connect('bot_users.db')
    cursor = conn.cursor()
    
    if success:
        cursor.execute('''
        UPDATE users 
        SET usage_count = usage_count + 1, 
            success_count = success_count + 1,
            last_used = datetime('now'),
            phone_number = ?
        WHERE user_id = ?
        ''', (phone_number, user_id))
        
        cursor.execute('UPDATE statistics SET total_requests = total_requests + 1, total_success = total_success + 1')
    else:
        cursor.execute('''
        UPDATE users 
        SET usage_count = usage_count + 1, 
            last_used = datetime('now'),
            phone_number = ?
        WHERE user_id = ?
        ''', (phone_number, user_id))
        
        cursor.execute('UPDATE statistics SET total_requests = total_requests + 1')
    
    conn.commit()
    conn.close()

# Get statistics
def get_statistics():
    conn = sqlite3.connect('bot_users.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM users')
    total_users = cursor.fetchone()[0]
    
    cursor.execute('SELECT total_requests, total_success FROM statistics')
    stats = cursor.fetchone()
    total_requests = stats[0]
    total_success = stats[1]
    
    cursor.execute('SELECT COUNT(*) FROM users WHERE last_used > datetime("now", "-1 day")')
    daily_active = cursor.fetchone()[0]
    
    conn.close()
    
    return total_users, total_requests, total_success, daily_active

# Send statistics to admin
def send_stats_to_admin():
    total_users, total_requests, total_success, daily_active = get_statistics()
    
    success_rate = (total_success / total_requests * 100) if total_requests > 0 else 0
    
    stats_message = f"""
📊 Bot Statistics - {datetime.now().strftime('%Y-%m-%d %H:%M')}

👥 Total Users: {total_users}
📨 Total Requests: {total_requests}
✅ Successful Requests: {total_success}
📈 Success Rate: {success_rate:.1f}%
🔥 Active Users Today: {daily_active}

🔄 Last Update: {datetime.now().strftime('%H:%M:%S')}
    """
    
    try:
        if isinstance(ADMIN_ID, list):
            for admin in ADMIN_ID:
                bot.send_message(admin, stats_message)
        else:
            bot.send_message(ADMIN_ID, stats_message)
    except Exception as e:
        print(f"Error sending stats: {e}")

# Utility functions
def generate_random_string(length=16):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

# Orange Services
def orange_500_mb(number, password):
    """Orange 500 MB service"""
    try:
        login_url = 'https://services.orange.eg/SignIn.svc/SignInUser'
        login_data = json.dumps({
            'appVersion': '7.2.0',
            'channel': {
                'ChannelName': 'MobinilAndMe',
                'Password': 'ig3yh*mk5l42@oj7QAR8yF'
            },
            'dialNumber': number,
            'isAndroid': True,
            'password': password
        })
        
        login_headers = {
            'net-msg-id': '61f91ede006159d16840827295301013',
            'x-microservice-name': 'APMS',
            'Content-Type': 'application/json; charset=UTF-8',
            'Content-Length': str(len(login_data)),
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; POCO) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.162 Mobile Safari/537.36'
        }
        
        login_response = curl_post(login_url, login_data, login_headers)
        login_result = json.loads(login_response)

        if 'SignInUserResult' not in login_result or 'UserData' not in login_result['SignInUserResult'] or 'UserID' not in login_result['SignInUserResult']['UserData']:
            return False, "Check number and password"

        user_id_val = login_result['SignInUserResult']['UserData']['UserID']

        time.sleep(1)
        token_url = 'https://services.orange.eg/GetToken.svc/GenerateToken'
        token_data = json.dumps({
            'appVersion': '2.9.8',
            'channel': {
                'ChannelName': 'MobinilAndMe',
                'Password': 'ig3yh*mk5l42@oj7QAR8yF'
            },
            'dialNumber': number,
            'isAndroid': True,
            'password': password
        })

        token_headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Content-Length': str(len(token_data)),
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; POCO X3 PRO) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.162 Mobile Safari/537.36'
        }
        
        token_response = curl_post(token_url, token_data, token_headers)
        token_result = json.loads(token_response)
        
        if 'GenerateTokenResult' not in token_result or 'Token' not in token_result['GenerateTokenResult']:
            return False, "Failed to get token"
        
        ctv = token_result['GenerateTokenResult']['Token']
        key = ',{.c][o^uecnlkijh*.iomv:QzCFRcd;drof/zx}w;ls.e85T^#ASwa?=(lk'
        htv = hashlib.sha256((ctv + key).encode()).hexdigest().upper()
        
        time.sleep(1)
        redeem_url = 'https://services.orange.eg/APIs/Promotions/api/CAF/Redeem'
        redeem_data = json.dumps({
            'Language': 'ar',
            'OSVersion': 'Android7.0',
            'PromoCode': 'رمضان كريم',
            'dial': number,
            'password': password,
            'Channelname': 'MobinilAndMe',
            'ChannelPassword': 'ig3yh*mk5l42@oj7QAR8yF'
        })
        
        redeem_headers = {
            "_ctv": ctv,
            "_htv": htv,
            "UserId": user_id_val,
            "Content-Type": "application/json; charset=UTF-8",
            "Content-Length": str(len(redeem_data)),
            'User-Agent': 'Mozilla/5.1 (Linux; Android 10; SM-G250B AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.162 Mobile Safari/537.36'
        }
        
        redeem_response = curl_post(redeem_url, redeem_data, redeem_headers)
        result = json.loads(redeem_response)
        
        if 'ErrorDescription' in result:
            if result['ErrorDescription'] == 'Success':
                return True, "تم اضافه 500 ميجا ☑️"
            elif result['ErrorDescription'] == 'User is redeemed before':
                return False, "لقد حصلت علي الهديه من قبل حاول بعد 10 ايام"
            else:
                return False, f"Error: {result['ErrorDescription']}"
        else:
            return False, "Unexpected error"
            
    except Exception as e:
        return False, f"Processing error: {str(e)}"

# Orange 1000 MB service
orange_headers = {
    'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    'Accept': "application/json, text/plain, */*",
    'Accept-Encoding': "gzip, deflate, br",
    'Origin': "https://speed.meridagame.com",
    'X-Requested-With': "com.orange.mobinilandmf",
    'Content-Type': "application/x-www-form-urlencoded",
    'Connection': "keep-alive"
}
orange_url = "https://api.meridagame.com/api/speedRedeemOffer"

def process_orange_response(response_text):
    """Process Orange API response"""
    response_lower = response_text.lower()
    
    if any(keyword in response_lower for keyword in ['capping capacity', 'capacity reached', 'maximum limit', 'reached limit']):
        return "لقد حصلت علي الهديه حاول بعد كم يوم ⚠️", False
    
    elif any(keyword in response_lower for keyword in ['success', 'نجاح', 'تم', 'added', 'مضاف', 'ميجا', 'mb', 'gb']):
        return "1000 MB gift added for 1 hour!", True
    
    elif any(keyword in response_lower for keyword in ['congratulations', 'مبروك', 'تهانينا', 'هدية', 'gift']):
        return "1000 MB gift added for 1 hour!", True
    
    else:
        return response_text, False

def orange_1000_mb(number):
    """Orange 1000 MB service"""
    data = {'msisdn': number, 'lang': "ar"}
    try:
        response = requests.post(orange_url, data=data, headers=orange_headers, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            error_desc = result.get("data", {}).get("redeemOutputs", {}).get("RedeemErrorDoc", {}).get("errDesc", "")
            
            if error_desc:
                message, is_success = process_orange_response(error_desc)
                return is_success, message
            else:
                return True, "1000 MB gift added for 1 hour!"
        
        return False, f"Connection error: {response.status_code}"
    
    except Exception as e:
        return False, f"Error: {e}"

# Orange Fawazeer service
def orange_fawazeer(number, password):
    """Orange Fawazeer service"""
    try:
        # First API call - SignInUser
        url = "https://services.orange.eg/SignIn.svc/SignInUser"
        payload = {
            "appVersion": "9.3.0",
            "channel": {
                "ChannelName": "MobinilAndMe",
                "Password": "ig3yh*mk5l42@oj7QAR8yF"
            },
            "dialNumber": number,
            "isAndroid": True,
            "lang": "ar",
            "password": password,
        }

        headers = {
            'User-Agent': "okhttp/4.10.0",
            'Connection': "Keep-Alive",
            'Accept-Encoding': "gzip",
            'Content-Type': "application/json; charset=UTF-8"
        }

        response = requests.post(url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Check for empty response
        if not response.text.strip():
            return False, "Empty response from server"
        
        try:
            response_data = response.json()
        except json.JSONDecodeError:
            return False, "Invalid JSON response from server"
        
        # Check if we got a valid response with access token
        if ('SignInUserResult' not in response_data or 
            'AccessToken' not in response_data['SignInUserResult']):
            return False, "Check number and password"
            
        tok = response_data['SignInUserResult']['AccessToken']
        
        # Second API call - Generate authentication token
        url = "https://services.orange.eg/APIs/Profile/api/BasicAuthentication/Generate"
        payload = {
            "ChannelName": "MobinilAndMe",
            "ChannelPassword": "ig3yh*mk5l42@oj7QAR8yF",
            "Dial": number,
            "Language": "ar",
            "Module": "0",
            "Password": password,
        }

        headers = {
            'User-Agent': "okhttp/4.10.0",
            'Connection': "Keep-Alive",
            'Accept-Encoding': "gzip",
            'Content-Type': "application/json; charset=UTF-8",
            'AppVersion': "9.3.0",
            'OsVersion': "14",
            'IsAndroid': "true",
            'IsEasyLogin': "false",
            'Token': tok,
        }

        response = requests.post(url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        
        if not response.text.strip():
            return False, "Empty response from authentication server"
        
        try:
            response_data = response.json()
        except json.JSONDecodeError:
            return False, "Invalid JSON response from authentication server"
        
        if 'Token' not in response_data:
            return False, "Failed to generate authentication token"
            
        auth_token = response_data['Token']
        
        # Third API call - Submit Fawazeer answers
        url = "https://services.orange.eg/APIs/Ramadan2024/api/RamadanOffers/Fawazeer/Submit"
        payload = {
            "Dial": number,
            "Language": "ar",
            "Token": auth_token,
            "Answers": [
                {
                    "QuestionId": 341,
                    "AnswerId": 1933
                },
                {
                    "QuestionId": 342,
                    "AnswerId": 1939
                },
                {
                    "QuestionId": 343,
                    "AnswerId": 1943
                },
                {
                    "QuestionId": 344,
                    "AnswerId": 1946
                },
                {
                    "QuestionId": 345,
                    "AnswerId": 1950
                }
            ]
        }

        headers = {
            'User-Agent': "Mozilla/5.0 (Linux; Android 14; SM-A055F) AppleWebKit/537.36",
            'Accept': "application/json, text/plain, */*",
            'Accept-Encoding': "gzip, deflate, br, zstd",
            'Content-Type': "application/json",
            'sec-ch-ua-platform': "\"Android\"",
            'sec-ch-ua': "\"Not)A;Brand\";v=\"8\", \"Chromium\";v=\"138\"",
            'sec-ch-ua-mobile': "?1",
            'Origin': "https://services.orange.eg",
            'X-Requested-With': "com.orange.mobinilandme",
            'sec-Fetch-Site': "same-origin",
            'Sec-Fetch-Mode': "cors",
            'Sec-Fetch-Dest': "empty",
            'Referer': f"https://services.orange.eg/Pages/fawazeer/game?dial={number}&language=ar&token={auth_token}",
            'Accept-Language': "ar",
        }

        response = requests.post(url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        
        if not response.text.strip():
            return False, "Empty response from Fawazeer server"
        
        try:
            result = response.json()
        except json.JSONDecodeError:
            # If JSON parsing fails, return the raw response for debugging
            return False, f"Invalid JSON response: {response.text[:100]}..."
        
        error_description = result.get('ErrorDescription', '')
        
        # Handle different responses
        if "GiftCapped" in error_description or "FawazeerUserDidntPass" in error_description:
            return False, "⚠️ لقد حصلت على الهدية بالفعل أو حاول مرة أخرى غدا"
        elif "FawazeerSucces" in error_description or "Success" in error_description:
            return True, "🎁 ألف مبروك وصلتك الهدية!"
        elif "UserNotEligible" in error_description:
            return False, "❌ المستخدم غير مؤهل لهذه الخدمة"
        elif "InvalidCredentials" in error_description:
            return False, "❌ رقم الهاتف أو كلمة المرور غير صحيحة"
        else:
            return False, f"❌ حدث خطأ أثناء المعالجة: {error_description}"
        
    except requests.exceptions.RequestException as e:
        return False, f"Network error: {str(e)}"
    except Exception as e:
        return False, f"Error: {str(e)}"
        
# Orange Watch It service
def activate_watchit(number, password):
    """Activate Watch It service"""
    url = 'https://services.orange.eg/SignIn.svc/SignInUser'
    header = {
        "net-msg-id": "61f91ede006159d16840827295301013",
        "x-microservice-name": "APMS",
        "Content-Type": "application/json; charset=UTF-8",
        "Content-Length": "166",
        "Host": "services.orange.eg",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "User-Agent": "okhttp/3.14.9",
    }

    data = '{"appVersion":"7.2.0","channel":{"ChannelName":"MobinilAndMe","Password":"ig3yh*mk5l42@oj7QAR8yF"},"dialNumber":"%s","isAndroid":true,"password":"%s"}' % (number, password)

    try:
        response = requests.post(url, headers=header, data=data).json()
        
        if 'SignInUserResult' in response and response['SignInUserResult']['ErrorCode'] == 0:
            user_id = response["SignInUserResult"]["UserData"]["UserID"]
            
            urlo = "https://services.orange.eg/GetToken.svc/GenerateToken"
            hdo = {
                "Content-type": "application/json", 
                "Content-Length": "78", 
                "Host": "services.orange.eg",
                "Connection": "Keep-Alive",
                "User-Agent": "okhttp/3.12.1"
            }
            
            datao = '{"appVersion":"2.9.8","channel":{"ChannelName":"MobinilAndMe","Password":"ig3yh*mk5l42@oj7QAR8yF"},"dialNumber":"%s","isAndroid":true,"password":"%s"}' % (number, password)
            
            ctv = requests.post(urlo, headers=hdo, data=datao).json()["GenerateTokenResult"]["Token"]
            key = ',{.c][o^uecnlkijh*.iomv:QzCFRcd;drof/zx}w;ls.e85T^#ASwa?=(lk'
            htv = (str(hashlib.sha256((ctv + key).encode('utf-8')).hexdigest()).upper())

            url2 = "https://services.orange.eg/APIs/Entertainment/api/EagleRevamp/Fulfillment"
            data2 = '{"ChannelName":"MobinilAndMe","ChannelPassword":"ig3yh*mk5l42@oj7QAR8yF","Dial":"%s","Language":"ar","Password":"%s","ServiceID":"5"}' % (number, password)

            header2 = {
                "_ctv": ctv,
                "_htv": htv,
                "net-msg-id": "c9e426a1017474d16840837286861043",
                "x-microservice-name": "APMS",
                "Content-Type": "application/json; charset=UTF-8",
                "Content-Length": "142",
                "Host": "services.orange.eg",
                "Connection": "Keep-Alive",
                "Accept-Encoding": "gzip",
                "User-Agent": "okhttp/3.14.9",
            }

            da = data2.encode('utf-8')
            r = requests.post(url2, headers=header2, data=da).json()

            if r.get('ErrorCode') == 0:
                return True, f"Watch It activated successfully for: {number}"
            else:
                return False, f"Number {number} is already subscribed to Watch It"
        else:
            return False, f"Login failed for: {number}. Check credentials"
            
    except Exception as e:
        return False, f"Error processing number {number}: {str(e)}"

# Bot handlers
@bot.message_handler(commands=['start'])
def send_welcome(message):
    """Handle start command"""
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    last_name = message.from_user.last_name
    
    add_user(user_id, username, first_name, last_name, None)
    
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    btn_orange = types.KeyboardButton('🍊 Orange')
    markup.add(btn_orange)
    
    welcome_text = """🎁 مرحباً بك في بوت عروض اورنج !

اختر أحد العروض المتاحة:

1. عرض 1000 ميجا 🎯 
   - أرسل رقمك فقط
   - الهدية لمدة ساعة
   - متجدده كل 6 ايام   

2. عرض 500 ميجا 🎯 

   -  رقمك ورمز حساب ماي اورنج
   -  الهدية متجددة كل فتره

3. فوازير أورنج 🎁

   -  رقمك ورمز حساب ماي اورنج
   - 250 الي 1000 ميجا 
   - متجدده كل يوم 

4. اشتراك واتش ات مجاني ☑️


BOT BY: @Eng_Turbo 💬

Channel Bot :@EngTurbo_Team 📢

اختار Orange من الأزرار :"""
    
    bot.send_message(message.chat.id, welcome_text, reply_markup=markup)

@bot.message_handler(func=lambda message: message.text in ['🍊 Orange'])
def handle_provider_selection(message):
    """Handle provider selection"""
    user_id = message.from_user.id
    provider = message.text
    
    if provider == '🍊 Orange':
        markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
        btn_500 = types.KeyboardButton('500 ميجا اورنج')
        btn_1000 = types.KeyboardButton('1000 ميجا اورنج')
        btn_fawazeer = types.KeyboardButton('فوازير اورنج')
        btn_watchit = types.KeyboardButton('اشتراك واتش ات')
        btn_back = types.KeyboardButton('🔙 الرجوع')
        markup.add(btn_500, btn_1000, btn_fawazeer, btn_watchit, btn_back)
        
        bot.send_message(message.chat.id, "اختر خدمة أورنج:", reply_markup=markup)
    
    user_data[user_id] = {'provider': provider}

@bot.message_handler(func=lambda message: message.text == '🔙 الرجوع')
def handle_back(message):
    """Handle back button"""
    user_id = message.from_user.id
    if user_id in user_data:
        del user_data[user_id]
    
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    btn_orange = types.KeyboardButton('🍊 Orange')
    markup.add(btn_orange)
    
    bot.send_message(message.chat.id, "اختر مزود الخدمة:", reply_markup=markup)

# Orange services handlers
@bot.message_handler(func=lambda message: message.text in ['500 ميجا اورنج', '1000 ميجا اورنج', 'فوازير اورنج', 'اشتراك واتش ات'])
def handle_orange_service(message):
    """Handle Orange service selection"""
    user_id = message.from_user.id
    service = message.text
    
    if user_id not in user_data:
        bot.send_message(message.chat.id, "يرجى اختيار مزود الخدمة أولاً")
        return
    
    user_data[user_id]['service'] = service
    
    if service == '500 ميجا اورنج':
        bot.send_message(message.chat.id, "أرسل رقم الهاتف أورنج:")
        user_data[user_id]['step'] = 'orange_500_number'
    
    elif service == '1000 ميجا اورنج':
        bot.send_message(message.chat.id, "أرسل رقم الهاتف أورنج:")
        user_data[user_id]['step'] = 'orange_1000_number'
    
    elif service == 'فوازير اورنج':
        bot.send_message(message.chat.id, "أرسل رقم الهاتف أورنج:")
        user_data[user_id]['step'] = 'orange_fawazeer_number'
    
    elif service == 'اشتراك واتش ات':
        bot.send_message(message.chat.id, "أرسل رقم الهاتف أورنج:")
        user_data[user_id]['step'] = 'orange_watchit_number'

# Handle phone number input
@bot.message_handler(func=lambda message: user_data.get(message.from_user.id, {}).get('step', '').endswith('_number'))
def handle_number_input(message):
    user_id = message.from_user.id
    phone_number = message.text.strip()
    
    if user_id not in user_data:
        bot.send_message(message.chat.id, "يرجى اختيار الخدمة أولاً")
        return
    
    # الحصول على step من user_data
    step = user_data[user_id].get('step', '')
    
    # Validate phone number
    if not (phone_number.isdigit() and len(phone_number) == 11 and phone_number.startswith('01')):
        bot.send_message(message.chat.id, "❌ رقم الهاتف غير صحيح. يجب أن يكون 11 رقماً ويبدأ بـ 01. حاول تاني:")
        bot.register_next_step_handler(message, handle_number_input)
        return
    
    user_data[user_id]['phone'] = phone_number
    
    if step == 'orange_500_number':
        bot.send_message(message.chat.id, "أرسل كلمة سر حساب My Orange:")
        user_data[user_id]['step'] = 'orange_500_password'
    
    elif step == 'orange_1000_number':
        processing_msg = bot.send_message(message.chat.id, "⏳ جاري المعالجة...")
        success, result = orange_1000_mb(phone_number)
        service = user_data[user_id]['service']
        update_user_usage(user_id, phone_number, service, success)
        bot.edit_message_text(result, message.chat.id, processing_msg.message_id)
        clean_user(user_id)
    
    elif step == 'orange_fawazeer_number':
        bot.send_message(message.chat.id, "أرسل كلمة سر حساب My Orange:")
        user_data[user_id]['step'] = 'orange_fawazeer_password'
    
    elif step == 'orange_watchit_number':
        bot.send_message(message.chat.id, "أرسل كلمة سر حساب My Orange:")
        user_data[user_id]['step'] = 'orange_watchit_password'

# Handle password input
@bot.message_handler(func=lambda message: user_data.get(message.from_user.id, {}).get('step', '').endswith('_password'))
def handle_password_input(message):
    user_id = message.from_user.id
    input_data = message.text.strip()
    
    if user_id not in user_data:
        bot.send_message(message.chat.id, "❌ جلسة العملية منتهية. يرجى البدء من جديد.")
        return
    
    step = user_data[user_id].get('step', '')
    service = user_data[user_id]['service']
    phone_number = user_data[user_id]['phone']
    
    processing_msg = bot.send_message(message.chat.id, "⏳ جاري المعالجة...")
    
    if step == 'orange_500_password':
        success, result = orange_500_mb(phone_number, input_data)
        update_user_usage(user_id, phone_number, service, success)
        bot.edit_message_text(result, message.chat.id, processing_msg.message_id)
    
    elif step == 'orange_fawazeer_password':
        success, result = orange_fawazeer(phone_number, input_data)
        update_user_usage(user_id, phone_number, service, success)
        bot.edit_message_text(result, message.chat.id, processing_msg.message_id)
    
    elif step == 'orange_watchit_password':
        success, result = activate_watchit(phone_number, input_data)
        update_user_usage(user_id, phone_number, service, success)
        bot.edit_message_text(result, message.chat.id, processing_msg.message_id)

    clean_user(user_id)

# Admin statistics command
@bot.message_handler(commands=['stats'])
def send_stats(message):
    if str(message.from_user.id) != str(ADMIN_ID) and (isinstance(ADMIN_ID, list) and message.from_user.id not in ADMIN_ID):
        bot.reply_to(message, "❌ هذا الأمر للإدمن فقط!")
        return
    
    total_users, total_requests, total_success, daily_active = get_statistics()
    success_rate = (total_success / total_requests * 100) if total_requests > 0 else 0
    
    stats_message = f"""
📊 إحصائيات البوت:

👥 إجمالي المستخدمين: {total_users}
📨 إجمالي الطلبات: {total_requests}
✅ الطلبات الناجحة: {total_success}
📈 نسبة النجاح: {success_rate:.1f}%
🔥 مستخدمين نشطين اليوم: {daily_active}
    """
    
    bot.reply_to(message, stats_message)

# Initialize database and start bot
if __name__ == "__main__":
    print("🚀 Starting Orange Services Bot...")
    init_database()
    bot.infinity_polling()
