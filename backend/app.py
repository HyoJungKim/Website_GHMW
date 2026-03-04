import os
import re
import secrets
import threading

from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS

from database import init_db, insert_registration, get_all_registrations, \
    get_day2_count, insert_conf_registration, get_all_conf_registrations

app = Flask(__name__)
CORS(app)

PORT = int(os.environ.get('PORT', 3000))
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontend')

# ============================================================
# 관리자 비밀번호 설정 (원하는 비밀번호로 변경하세요)
ADMIN_PASSWORD = 'ghmw2026admin'
# ============================================================

# 간단한 토큰 저장소 (서버 메모리)
valid_tokens = set()


def generate_token():
    return secrets.token_hex(32)


def expire_token(token, delay):
    """delay초 후에 토큰 만료"""
    def remove():
        valid_tokens.discard(token)
    timer = threading.Timer(delay, remove)
    timer.daemon = True
    timer.start()


def require_admin():
    """관리자 인증 확인"""
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return jsonify(success=False, message='인증이 필요합니다.'), 401
    token = auth_header.split(' ', 1)[1]
    if token not in valid_tokens:
        return jsonify(success=False, message='유효하지 않은 인증입니다. 다시 로그인해주세요.'), 401
    return None


# === 정적 파일 서빙 ===

@app.route('/admin.html')
def serve_admin():
    return send_file(os.path.join(FRONTEND_DIR, 'admin.html'))


@app.route('/')
def serve_index():
    return send_file(os.path.join(FRONTEND_DIR, 'index.html'))


# === 관리자 로그인 API ===

@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    data = request.get_json()
    password = data.get('password', '')

    if password == ADMIN_PASSWORD:
        token = generate_token()
        valid_tokens.add(token)
        # 24시간 후 토큰 자동 만료
        expire_token(token, 24 * 60 * 60)
        return jsonify(success=True, token=token)
    else:
        return jsonify(success=False, message='비밀번호가 틀렸습니다.'), 401


# === 공개 API ===

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    phone = data.get('phone', '').strip()
    affiliation = data.get('affiliation', '').strip()
    student_status = data.get('student_status', '')
    day1 = data.get('day1', False)
    day2 = data.get('day2', False)
    day3 = data.get('day3', False)

    if not all([name, email, phone, affiliation, student_status]):
        return jsonify(success=False, message='모든 필수 항목을 입력해주세요.'), 400

    if not day1 and not day2 and not day3:
        return jsonify(success=False, message='참여 희망 일자를 최소 1개 선택해주세요.'), 400

    email_regex = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
    if not re.match(email_regex, email):
        return jsonify(success=False, message='올바른 이메일 주소를 입력해주세요.'), 400

    phone_regex = r'^[\d\-+() ]{9,}$'
    if not re.match(phone_regex, phone):
        return jsonify(success=False, message='올바른 전화번호를 입력해주세요.'), 400

    try:
        insert_registration({
            'name': name,
            'email': email,
            'phone': phone,
            'affiliation': affiliation,
            'student_status': student_status,
            'day1': 1 if day1 else 0,
            'day2': 1 if day2 else 0,
            'day3': 1 if day3 else 0,
        })
        return jsonify(success=True, message='등록이 완료되었습니다. 감사합니다!')
    except Exception as err:
        if 'UNIQUE constraint failed' in str(err):
            return jsonify(success=False, message='이미 등록된 이메일 주소입니다.'), 409
        print(f'Registration error: {err}')
        return jsonify(success=False, message='서버 오류가 발생했습니다. 다시 시도해주세요.'), 500


@app.route('/api/register-conf', methods=['POST'])
def register_conf():
    data = request.get_json()
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    phone = data.get('phone', '')
    affiliation = data.get('affiliation', '').strip()
    attend_type = data.get('attend_type', '')

    if not all([name, email, affiliation, attend_type]):
        return jsonify(success=False, message='모든 필수 항목을 입력해주세요.'), 400

    email_regex = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
    if not re.match(email_regex, email):
        return jsonify(success=False, message='올바른 이메일 주소를 입력해주세요.'), 400

    if attend_type not in ('online', 'offline'):
        return jsonify(success=False, message='참여 방식을 선택해주세요.'), 400

    # Phone validation only if provided
    if phone and phone.strip():
        phone = phone.strip()
        phone_regex = r'^[\d\-+() ]{9,}$'
        if not re.match(phone_regex, phone):
            return jsonify(success=False, message='올바른 전화번호를 입력해주세요.'), 400
    else:
        phone = ''

    try:
        insert_conf_registration({
            'name': name,
            'email': email,
            'phone': phone,
            'affiliation': affiliation,
            'attend_type': attend_type,
        })
        return jsonify(success=True, message='등록이 완료되었습니다. 감사합니다!')
    except Exception as err:
        if 'UNIQUE constraint failed' in str(err):
            return jsonify(success=False, message='이미 등록된 이메일 주소입니다.'), 409
        print(f'Conference registration error: {err}')
        return jsonify(success=False, message='서버 오류가 발생했습니다. 다시 시도해주세요.'), 500


# === 관리자 전용 API (인증 필요) ===

@app.route('/api/registrations')
def get_registrations():
    auth_error = require_admin()
    if auth_error:
        return auth_error
    try:
        rows = get_all_registrations()
        return jsonify(success=True, data=rows)
    except Exception as err:
        print(f'Fetch error: {err}')
        return jsonify(success=False, message='데이터를 불러오는 데 실패했습니다.'), 500


@app.route('/api/day2-count')
def day2_count():
    auth_error = require_admin()
    if auth_error:
        return auth_error
    try:
        count = get_day2_count()
        return jsonify(success=True, count=count)
    except Exception as err:
        print(f'Count error: {err}')
        return jsonify(success=False, message='데이터를 불러오는 데 실패했습니다.'), 500


@app.route('/api/conf-registrations')
def get_conf_registrations():
    auth_error = require_admin()
    if auth_error:
        return auth_error
    try:
        rows = get_all_conf_registrations()
        return jsonify(success=True, data=rows)
    except Exception as err:
        print(f'Conf fetch error: {err}')
        return jsonify(success=False, message='데이터를 불러오는 데 실패했습니다.'), 500


# === 정적 파일 서빙 (CSS, JS, images 등) ===

@app.route('/<path:filename>')
def serve_static(filename):
    # API 경로가 아닌 경우 정적 파일 서빙
    if filename.startswith('api/'):
        return jsonify(success=False, message='Not found'), 404
    file_path = os.path.join(FRONTEND_DIR, filename)
    if os.path.isfile(file_path):
        return send_file(file_path)
    # Fallback: index.html
    return send_file(os.path.join(FRONTEND_DIR, 'index.html'))


if __name__ == '__main__':
    from waitress import serve
    init_db()
    print(f'Server running at http://localhost:{PORT}')
    print(f'Admin password: {ADMIN_PASSWORD}')
    serve(app, host='0.0.0.0', port=PORT)
