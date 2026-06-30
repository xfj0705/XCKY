#!/usr/bin/env python3
"""
新传考研网站 - Flask 后端服务
功能：静态文件服务 + RESTful API（院校/真题/专题/社区/用户/进度/收藏/笔记）
端口：8766（替代原 Python HTTP Server）
"""
import os
import json
import sqlite3
import hashlib
import uuid
import random
import string
import re
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, request, jsonify, send_from_directory, g, redirect, make_response
from flask_cors import CORS

# ========== 配置 ==========
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.dirname(BASE_DIR)  # 网站根目录（HTML 文件所在）
DB_PATH = os.path.join(BASE_DIR, "xinchuan.db")
HOST = "0.0.0.0"
PORT = 8766

app = Flask(__name__, static_folder=None)
CORS(app, supports_credentials=True)

# ========== 数据库连接 ==========
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
    return db

@app.teardown_appcontext
def close_db(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def query_db(query, args=(), one=False):
    cur = get_db().execute(query, args)
    rows = cur.fetchall()
    cur.close()
    return (rows[0] if rows else None) if one else rows

def execute_db(query, args=()):
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    result = cur.lastrowid
    cur.close()
    return result

# ========== 认证 ==========
def init_sessions_table():
    """创建会话表（如果不存在）"""
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            token       TEXT PRIMARY KEY,
            user_id     INTEGER NOT NULL,
            created_at  TEXT DEFAULT (datetime('localtime')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    db.commit()

def hash_password(pwd):
    return hashlib.sha256(pwd.encode('utf-8')).hexdigest()

def generate_token():
    return uuid.uuid4().hex

def get_current_user():
    """从请求头或 Cookie 获取当前用户，返回 dict 或 None"""
    token = None
    auth = request.headers.get('Authorization', '')
    if auth.startswith('Bearer '):
        token = auth[7:]
    if not token:
        token = request.cookies.get('xc_session')
    if not token:
        return None
    row = query_db(
        "SELECT u.id, u.username, u.nickname, u.avatar, u.role FROM sessions s JOIN users u ON s.user_id = u.id WHERE s.token = ?",
        (token,), one=True
    )
    if row:
        return dict(row)
    return None

def check_page_auth():
    """页面级登录检查，返回 True/False"""
    token = request.cookies.get('xc_session')
    if not token:
        return False
    row = query_db(
        "SELECT 1 FROM sessions WHERE token = ?",
        (token,), one=True
    )
    return row is not None

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "请先登录"}), 401
        request.current_user = user
        return f(*args, **kwargs)
    return decorated

# ========== 工具函数 ==========
def row_to_dict(row):
    return dict(row) if row else None

def parse_json_field(value):
    """安全解析 JSON 字段"""
    if not value:
        return []
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return []

# ========== API: 院校 ==========
@app.route('/api/universities', methods=['GET'])
def api_list_universities():
    """获取院校列表，支持筛选"""
    sql = "SELECT * FROM universities WHERE 1=1"
    params = []

    city = request.args.get('city')
    if city:
        sql += " AND city = ?"
        params.append(city)

    difficulty = request.args.get('difficulty')
    if difficulty:
        sql += " AND difficulty = ?"
        params.append(int(difficulty))

    level = request.args.get('level')  # 985/211/double
    if level:
        sql += " AND level LIKE ?"
        params.append(f'%"{level}"%')

    sql += " ORDER BY difficulty DESC, score_num DESC"
    rows = query_db(sql, params)
    result = []
    for r in rows:
        d = row_to_dict(r)
        d['level'] = parse_json_field(d['level'])
        d['books'] = parse_json_field(d['books'])
        result.append(d)
    return jsonify({"total": len(result), "data": result})

@app.route('/api/universities/<univ_id>', methods=['GET'])
def api_get_university(univ_id):
    """获取单个院校详情 + 该校真题"""
    univ = query_db("SELECT * FROM universities WHERE id = ?", (univ_id,), one=True)
    if not univ:
        return jsonify({"error": "院校不存在"}), 404
    d = row_to_dict(univ)
    d['level'] = parse_json_field(d['level'])
    d['books'] = parse_json_field(d['books'])

    exams = query_db(
        "SELECT * FROM exam_papers WHERE university_id = ? ORDER BY id",
        (univ_id,)
    )
    d['exams'] = [row_to_dict(e) for e in exams]
    return jsonify(d)

@app.route('/api/universities', methods=['POST'])
@login_required
def api_create_university():
    """添加院校（管理员）"""
    if request.current_user.get('role') != 'admin':
        return jsonify({"error": "需要管理员权限"}), 403
    data = request.get_json()
    execute_db("""
        INSERT INTO universities (id, name, city, level, score_subject, score_num,
        ratio, difficulty, years, fee, plan, books, feature)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data['id'], data['name'], data['city'],
        json.dumps(data.get('level', []), ensure_ascii=False),
        data.get('score_subject', ''), data.get('score_num', 0),
        data.get('ratio', ''), data.get('difficulty', 0),
        data.get('years', ''), data.get('fee', ''), data.get('plan', ''),
        json.dumps(data.get('books', []), ensure_ascii=False),
        data.get('feature', '')
    ))
    return jsonify({"message": "创建成功", "id": data['id']}), 201

@app.route('/api/universities/<univ_id>', methods=['PUT'])
@login_required
def api_update_university(univ_id):
    """更新院校信息（管理员）"""
    if request.current_user.get('role') != 'admin':
        return jsonify({"error": "需要管理员权限"}), 403
    data = request.get_json()
    fields = ['name', 'city', 'score_subject', 'score_num', 'ratio', 'difficulty',
              'years', 'fee', 'plan', 'feature']
    sets = []
    params = []
    for f in fields:
        if f in data:
            sets.append(f"{f} = ?")
            params.append(data[f])
    if 'level' in data:
        sets.append("level = ?")
        params.append(json.dumps(data['level'], ensure_ascii=False))
    if 'books' in data:
        sets.append("books = ?")
        params.append(json.dumps(data['books'], ensure_ascii=False))
    if not sets:
        return jsonify({"error": "没有要更新的字段"}), 400
    params.append(univ_id)
    execute_db(f"UPDATE universities SET {', '.join(sets)} WHERE id = ?", params)
    return jsonify({"message": "更新成功"})

@app.route('/api/universities/<univ_id>', methods=['DELETE'])
@login_required
def api_delete_university(univ_id):
    """删除院校（管理员）"""
    if request.current_user.get('role') != 'admin':
        return jsonify({"error": "需要管理员权限"}), 403
    execute_db("DELETE FROM universities WHERE id = ?", (univ_id,))
    return jsonify({"message": "删除成功"})

# ========== API: 真题 ==========
@app.route('/api/exams', methods=['GET'])
def api_list_exams():
    """获取真题列表，支持筛选"""
    sql = "SELECT e.*, u.name as university_name FROM exam_papers e LEFT JOIN universities u ON e.university_id = u.id WHERE 1=1"
    params = []

    univ_id = request.args.get('university_id')
    if univ_id:
        sql += " AND e.university_id = ?"
        params.append(univ_id)

    exam_type = request.args.get('type')
    if exam_type:
        sql += " AND e.type = ?"
        params.append(exam_type)

    keyword = request.args.get('keyword')
    if keyword:
        sql += " AND (e.question LIKE ? OR e.answer LIKE ?)"
        params.extend([f'%{keyword}%', f'%{keyword}%'])

    # 分页
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    offset = (page - 1) * per_page

    count_sql = sql.replace("SELECT e.*, u.name as university_name", "SELECT COUNT(*)")
    total = query_db(count_sql, params, one=True)[0]

    sql += " ORDER BY e.id LIMIT ? OFFSET ?"
    params.extend([per_page, offset])
    rows = query_db(sql, params)
    result = []
    for r in rows:
        d = row_to_dict(r)
        d['points'] = parse_json_field(d.get('points'))
        d['tags'] = parse_json_field(d.get('tags'))
        result.append(d)
    return jsonify({
        "total": total,
        "page": page,
        "per_page": per_page,
        "data": result
    })

@app.route('/api/exams/<int:exam_id>', methods=['GET'])
def api_get_exam(exam_id):
    """获取单道真题"""
    row = query_db(
        "SELECT e.*, u.name as university_name FROM exam_papers e LEFT JOIN universities u ON e.university_id = u.id WHERE e.id = ?",
        (exam_id,), one=True
    )
    if not row:
        return jsonify({"error": "真题不存在"}), 404
    d = row_to_dict(row)
    d['points'] = parse_json_field(d.get('points'))
    d['tags'] = parse_json_field(d.get('tags'))
    return jsonify(d)

@app.route('/api/exams', methods=['POST'])
@login_required
def api_create_exam():
    """添加真题"""
    if request.current_user.get('role') != 'admin':
        return jsonify({"error": "需要管理员权限"}), 403
    data = request.get_json()
    exam_id = execute_db("""
        INSERT INTO exam_papers (university_id, src, year, notice, type, question, answer, points, tags)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data['university_id'], data.get('src', ''), data.get('year', ''),
        data.get('notice', ''), data['type'], data['question'], data['answer'],
        json.dumps(data.get('points', []), ensure_ascii=False),
        json.dumps(data.get('tags', []), ensure_ascii=False)
    ))
    return jsonify({"message": "创建成功", "id": exam_id}), 201

@app.route('/api/exams/<int:exam_id>', methods=['DELETE'])
@login_required
def api_delete_exam(exam_id):
    """删除真题（管理员）"""
    if request.current_user.get('role') != 'admin':
        return jsonify({"error": "需要管理员权限"}), 403
    execute_db("DELETE FROM exam_papers WHERE id = ?", (exam_id,))
    return jsonify({"message": "删除成功"})

@app.route('/api/exams/random', methods=['GET'])
def api_random_exam():
    """随机抽取真题（刷题模式）"""
    exam_type = request.args.get('type')
    univ_id = request.args.get('university_id')

    sql = "SELECT e.*, u.name as university_name FROM exam_papers e LEFT JOIN universities u ON e.university_id = u.id WHERE 1=1"
    params = []
    if exam_type:
        sql += " AND e.type = ?"
        params.append(exam_type)
    if univ_id:
        sql += " AND e.university_id = ?"
        params.append(univ_id)
    sql += " ORDER BY RANDOM() LIMIT 1"
    row = query_db(sql, params, one=True)
    if not row:
        return jsonify({"error": "没有符合条件的真题"}), 404
    d = row_to_dict(row)
    d['points'] = parse_json_field(d.get('points'))
    d['tags'] = parse_json_field(d.get('tags'))
    return jsonify(d)

# ========== API: 专题 ==========
@app.route('/api/topics', methods=['GET'])
def api_list_topics():
    """获取专题列表"""
    rows = query_db("SELECT * FROM topics ORDER BY id")
    result = []
    for r in rows:
        d = row_to_dict(r)
        d['core'] = parse_json_field(d['core'])
        d['keywords'] = parse_json_field(d['keywords'])
        d['cases'] = parse_json_field(d['cases'])
        d['method'] = parse_json_field(d['method'])
        d['reading'] = parse_json_field(d['reading'])
        result.append(d)
    return jsonify({"total": len(result), "data": result})

@app.route('/api/topics/<int:topic_id>', methods=['GET'])
def api_get_topic(topic_id):
    """获取单个专题详情"""
    row = query_db("SELECT * FROM topics WHERE id = ?", (topic_id,), one=True)
    if not row:
        return jsonify({"error": "专题不存在"}), 404
    d = row_to_dict(row)
    d['core'] = parse_json_field(d['core'])
    d['keywords'] = parse_json_field(d['keywords'])
    d['cases'] = parse_json_field(d['cases'])
    d['method'] = parse_json_field(d['method'])
    d['reading'] = parse_json_field(d['reading'])
    return jsonify(d)

# ========== API: 用户认证 ==========
@app.route('/api/auth/register', methods=['POST'])
def api_register():
    """用户注册"""
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')
    nickname = data.get('nickname', username)
    phone = data.get('phone', '').strip()

    # 基本验证
    if not username or not password:
        return jsonify({"error": "用户名和密码不能为空"}), 400
    if not phone:
        return jsonify({"error": "手机号不能为空"}), 400
    if len(password) < 6:
        return jsonify({"error": "密码至少 6 位"}), 400
    
    # 手机号格式验证
    if not re.match(r'^1[3-9]\d{9}$', phone):
        return jsonify({"error": "手机号格式不正确"}), 400

    existing = query_db("SELECT id FROM users WHERE username = ?", (username,), one=True)
    if existing:
        return jsonify({"error": "用户名已存在"}), 409

    user_id = execute_db(
        "INSERT INTO users (username, password_hash, nickname, phone) VALUES (?, ?, ?, ?)",
        (username, hash_password(password), nickname, phone)
    )
    token = generate_token()
    execute_db("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))
    resp = jsonify({
        "message": "注册成功",
        "token": token,
        "user": {"id": user_id, "username": username, "nickname": nickname, "phone": phone}
    })
    resp.set_cookie('xc_session', token, httponly=True, samesite='Lax', max_age=7*24*3600)
    return resp, 201

@app.route('/api/auth/login', methods=['POST'])
def api_login():
    """用户登录"""
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')

    user = query_db(
        "SELECT * FROM users WHERE username = ? AND password_hash = ?",
        (username, hash_password(password)), one=True
    )
    if not user:
        return jsonify({"error": "用户名或密码错误"}), 401

    token = generate_token()
    execute_db("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user['id']))
    resp = jsonify({
        "message": "登录成功",
        "token": token,
        "user": {
            "id": user['id'],
            "username": user['username'],
            "nickname": user['nickname'],
            "avatar": user['avatar'],
            "role": user['role']
        }
    })
    resp.set_cookie('xc_session', token, httponly=True, samesite='Lax', max_age=7*24*3600)
    return resp

@app.route('/api/auth/me', methods=['GET'])
@login_required
def api_me():
    """获取当前用户信息"""
    return jsonify(request.current_user)

@app.route('/api/auth/logout', methods=['POST'])
@login_required
def api_logout():
    """退出登录"""
    auth = request.headers.get('Authorization', '')
    if auth.startswith('Bearer '):
        token = auth[7:]
    else:
        token = request.cookies.get('xc_session', '')
    if token:
        execute_db("DELETE FROM sessions WHERE token = ?", (token,))
    resp = jsonify({"message": "已退出"})
    resp.delete_cookie('xc_session')
    return resp

@app.route('/api/auth/check', methods=['GET'])
def api_auth_check():
    """检查登录状态（Cookie 或 Token）"""
    user = get_current_user()
    if user:
        return jsonify({"user": user})
    return jsonify({"user": None}), 200

# ========== 短信验证码 API ==========
def generate_sms_code():
    """生成6位数字验证码"""
    return ''.join(random.choices(string.digits, k=6))

def send_sms_code(phone, code):
    """发送短信验证码到手机
    
    开发环境：打印到控制台（验证码: {code}）
    生产环境：需要配置短信服务商API
    
    配置方式（任选其一）：
    1. 腾讯云：设置 SMS_PROVIDER=tencent 和相关密钥
    2. 阿里云：设置 SMS_PROVIDER=aliyun 和相关密钥
    3. 云片：设置 SMS_PROVIDER=yunpian 和相关密钥
    4. 控制台模式（默认）：SMS_PROVIDER=console
    
    注意：当前为开发环境，验证码仅在控制台显示，不会真实发送到手机。
    """
    try:
        from sms_config import SMSConfig
        
        if SMSConfig.CONSOLE_MODE:
            # 开发环境：打印到控制台
            print(f"[SMS] 📱 发送验证码到 {phone}: {code}")
            print(f"[SMS] ⏰ 请在15分钟内使用此验证码完成注册")
            print(f"[SMS] ℹ️  当前为开发环境，验证码仅在控制台显示")
            print(f"[SMS] ℹ️  如需真实发送，请配置短信服务商API")
            return True
        
        elif SMSConfig.PROVIDER == 'tencent' and SMSConfig.is_configured():
            # 腾讯云短信发送
            try:
                from tencentcloud.common import credential
                from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
                from tencentcloud.sms.v20210111 import sms_client, models
                
                # 创建凭证对象
                cred = credential.Credential(
                    SMSConfig.TENCENT_SECRET_ID,
                    SMSConfig.TENCENT_SECRET_KEY
                )
                
                # 实例化客户端
                client = sms_client.SmsClient(cred, "ap-guangzhou")
                
                # 实例化请求对象
                req = models.SendSmsRequest()
                
                # 设置请求参数
                req.SmsSdkAppId = SMSConfig.TENCENT_SMS_SDK_APP_ID
                req.SignName = SMSConfig.TENCENT_SIGN_NAME
                req.TemplateId = SMSConfig.TENCENT_TEMPLATE_ID
                req.TemplateParamSet = [str(code), "15"]  # 验证码和有效期
                req.PhoneNumberSet = [f"+86{phone}"]
                req.SessionContext = "新传考研验证码"
                req.ExtendCode = ""
                req.SenderId = ""
                
                # 发送短信
                resp = client.SendSms(req)
                
                # 检查发送结果
                if resp.SendStatusSet and len(resp.SendStatusSet) > 0:
                    status = resp.SendStatusSet[0]
                    if status.Code == "Ok":
                        print(f"[SMS-TENCENT] ✅ 验证码发送成功到 {phone}")
                        print(f"[SMS-TENCENT] 请求ID: {resp.RequestId}")
                        print(f"[SMS-TENCENT] 序列号: {status.SerialNo}")
                        return True
                    else:
                        print(f"[SMS-TENCENT] ❌ 发送失败: {status.Message}")
                        print(f"[SMS-TENCENT] 错误码: {status.Code}")
                        # 失败时回退到控制台模式
                        print(f"[SMS-TENCENT] ⚠️ 回退到控制台模式，验证码: {code}")
                        return True
                else:
                    print("[SMS-TENCENT] ❌ 发送失败：无响应状态")
                    print(f"[SMS-TENCENT] ⚠️ 回退到控制台模式，验证码: {code}")
                    return True
                    
            except TencentCloudSDKException as e:
                print(f"[SMS-TENCENT] ❌ 腾讯云SDK错误: {e}")
                print(f"[SMS-TENCENT] ⚠️ 回退到控制台模式，验证码: {code}")
                return True
            except Exception as e:
                print(f"[SMS-TENCENT] ❌ 发送失败: {e}")
                print(f"[SMS-TENCENT] ⚠️ 回退到控制台模式，验证码: {code}")
                return True
        
        elif SMSConfig.PROVIDER == 'aliyun' and SMSConfig.is_configured():
            # 阿里云短信发送
            print(f"[SMS-ALIYUN] 正在发送验证码到 {phone}")
            # 这里添加阿里云短信API调用
            # 实际发送成功后返回True
            return False  # 暂时返回False，需要配置API
        
        elif SMSConfig.PROVIDER == 'yunpian' and SMSConfig.is_configured():
            # 云片短信发送
            print(f"[SMS-YUNPIAN] 正在发送验证码到 {phone}")
            # 这里添加云片短信API调用
            # 实际发送成功后返回True
            return False  # 暂时返回False，需要配置API
        
        else:
            # 配置不完整，回退到控制台模式
            print(f"[SMS] ⚠️ 短信服务配置不完整，使用控制台模式")
            print(f"[SMS] 📱 验证码到 {phone}: {code}")
            print(f"[SMS] ⚠️ 请配置短信服务商API以真实发送短信")
            return True
            
    except ImportError:
        # 没有配置文件，使用基础控制台模式
        print(f"[SMS] 📱 发送验证码到 {phone}: {code}")
        print(f"[SMS] ⏰ 请在15分钟内使用此验证码完成注册")
        print(f"[SMS] ℹ️  当前为开发环境，验证码仅在控制台显示")
        return True

def verify_sms_code(phone, code):
    """验证短信验证码"""
    if not phone or not code:
        return False
    
    # 删除过期的验证码
    execute_db("DELETE FROM sms_codes WHERE expires_at < datetime('localtime')")
    
    # 查找有效的验证码
    row = query_db(
        "SELECT id FROM sms_codes WHERE phone = ? AND code = ? AND used = 0 AND expires_at > datetime('localtime')",
        (phone, code), one=True
    )
    
    if row:
        # 标记为已使用
        execute_db("UPDATE sms_codes SET used = 1 WHERE id = ?", (row['id'],))
        return True
    return False

@app.route('/api/auth/send-sms', methods=['POST'])
def api_send_sms():
    """发送短信验证码"""
    data = request.get_json()
    phone = data.get('phone', '').strip()
    
    # 验证手机号格式
    if not phone or not phone.isdigit() or len(phone) != 11:
        return jsonify({"error": "请输入有效的11位手机号"}), 400
    
    # 检查是否已注册
    existing = query_db("SELECT id FROM users WHERE username = ?", (phone,), one=True)
    if existing:
        return jsonify({"error": "该手机号已注册，请直接登录"}), 409
    
    # 生成验证码
    code = generate_sms_code()
    expires_at = (datetime.now() + timedelta(minutes=15)).strftime('%Y-%m-%d %H:%M:%S')
    
    # 清除该手机号之前的验证码
    execute_db("DELETE FROM sms_codes WHERE phone = ?", (phone,))
    
    # 保存验证码
    execute_db(
        "INSERT INTO sms_codes (phone, code, expires_at) VALUES (?, ?, ?)",
        (phone, code, expires_at)
    )
    
    # 发送验证码（开发环境模拟）
    send_sms_code(phone, code)
    
    return jsonify({
        "message": "验证码已发送",
        "phone": phone,
        "expires_in": 900  # 15分钟，单位秒
    })

@app.route('/api/auth/verify-sms', methods=['POST'])
def api_verify_sms():
    """验证短信验证码"""
    data = request.get_json()
    phone = data.get('phone', '').strip()
    code = data.get('code', '').strip()
    
    if not phone or not code:
        return jsonify({"error": "手机号和验证码不能为空"}), 400
    
    if verify_sms_code(phone, code):
        return jsonify({"valid": True, "message": "验证码正确"})
    else:
        return jsonify({"valid": False, "error": "验证码无效或已过期"}), 400

@app.route('/api/auth/check-user', methods=['POST'])
def api_check_user():
    """检查用户名是否存在（用于忘记密码流程）"""
    data = request.get_json()
    username = data.get('username', '').strip()
    if not username:
        return jsonify({"error": "请输入用户名", "exists": False}), 400
    row = query_db("SELECT id FROM users WHERE username = ?", (username,), one=True)
    return jsonify({"exists": row is not None})

@app.route('/api/auth/reset-password', methods=['POST'])
def api_reset_password():
    """重置密码（通过用户名直接设置新密码）"""
    data = request.get_json()
    username = data.get('username', '').strip()
    new_password = data.get('new_password', '')

    if not username or not new_password:
        return jsonify({"error": "用户名和新密码不能为空"}), 400
    if len(new_password) < 6:
        return jsonify({"error": "新密码至少 6 位"}), 400

    user = query_db("SELECT id FROM users WHERE username = ?", (username,), one=True)
    if not user:
        return jsonify({"error": "用户不存在"}), 404

    execute_db(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (hash_password(new_password), user['id'])
    )
    # 清除该用户所有会话，强制重新登录
    execute_db("DELETE FROM sessions WHERE user_id = ?", (user['id'],))
    return jsonify({"message": "密码重置成功"})

# ========== API: 社区帖子 ==========
@app.route('/api/posts', methods=['GET'])
def api_list_posts():
    """获取社区帖子列表"""
    category = request.args.get('category')
    sql = """
        SELECT p.*, u.nickname, u.avatar,
               (SELECT COUNT(*) FROM comments WHERE post_id = p.id) as comment_count
        FROM posts p LEFT JOIN users u ON p.user_id = u.id
        WHERE 1=1
    """
    params = []
    if category and category != 'all':
        sql += " AND p.category = ?"
        params.append(category)
    sql += " ORDER BY p.created_at DESC"

    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    offset = (page - 1) * per_page
    sql += " LIMIT ? OFFSET ?"
    params.extend([per_page, offset])

    rows = query_db(sql, params)
    return jsonify({"data": [row_to_dict(r) for r in rows]})

@app.route('/api/posts/<int:post_id>', methods=['GET'])
def api_get_post(post_id):
    """获取单个帖子 + 评论"""
    post = query_db(
        "SELECT p.*, u.nickname, u.avatar FROM posts p LEFT JOIN users u ON p.user_id = u.id WHERE p.id = ?",
        (post_id,), one=True
    )
    if not post:
        return jsonify({"error": "帖子不存在"}), 404
    execute_db("UPDATE posts SET views = views + 1 WHERE id = ?", (post_id,))

    comments = query_db(
        "SELECT c.*, u.nickname, u.avatar FROM comments c LEFT JOIN users u ON c.user_id = u.id WHERE c.post_id = ? ORDER BY c.created_at ASC",
        (post_id,)
    )
    d = row_to_dict(post)
    d['comments'] = [row_to_dict(c) for c in comments]
    return jsonify(d)

@app.route('/api/posts', methods=['POST'])
@login_required
def api_create_post():
    """发帖"""
    data = request.get_json()
    post_id = execute_db(
        "INSERT INTO posts (user_id, title, content, category) VALUES (?, ?, ?, ?)",
        (request.current_user['id'], data['title'], data['content'],
         data.get('category', 'general'))
    )
    return jsonify({"message": "发布成功", "id": post_id}), 201

@app.route('/api/posts/<int:post_id>/comments', methods=['POST'])
@login_required
def api_add_comment(post_id):
    """评论"""
    data = request.get_json()
    comment_id = execute_db(
        "INSERT INTO comments (post_id, user_id, content) VALUES (?, ?, ?)",
        (post_id, request.current_user['id'], data['content'])
    )
    return jsonify({"message": "评论成功", "id": comment_id}), 201

@app.route('/api/posts/<int:post_id>/like', methods=['POST'])
def api_like_post(post_id):
    """点赞"""
    execute_db("UPDATE posts SET likes = likes + 1 WHERE id = ?", (post_id,))
    row = query_db("SELECT likes FROM posts WHERE id = ?", (post_id,), one=True)
    return jsonify({"likes": row['likes'] if row else 0})

# ========== API: 学习进度 ==========
@app.route('/api/progress', methods=['GET'])
@login_required
def api_get_progress():
    """获取我的学习进度"""
    rows = query_db(
        """SELECT sp.*, t.name as topic_name FROM study_progress sp
           LEFT JOIN topics t ON sp.topic_id = t.id
           WHERE sp.user_id = ? ORDER BY sp.topic_id""",
        (request.current_user['id'],)
    )
    return jsonify({"data": [row_to_dict(r) for r in rows]})

@app.route('/api/progress', methods=['POST'])
@login_required
def api_update_progress():
    """更新学习进度"""
    data = request.get_json()
    topic_id = data['topic_id']
    progress = data['progress']
    execute_db("""
        INSERT INTO study_progress (user_id, topic_id, progress, last_study_at)
        VALUES (?, ?, ?, datetime('localtime'))
        ON CONFLICT(user_id, topic_id) DO UPDATE SET
            progress = excluded.progress,
            last_study_at = datetime('localtime')
    """, (request.current_user['id'], topic_id, progress))
    return jsonify({"message": "进度已更新"})

# ========== API: 收藏夹 ==========
@app.route('/api/favorites', methods=['GET'])
@login_required
def api_get_favorites():
    """获取我的收藏"""
    fav_type = request.args.get('type')
    sql = "SELECT * FROM favorites WHERE user_id = ?"
    params = [request.current_user['id']]
    if fav_type:
        sql += " AND fav_type = ?"
        params.append(fav_type)
    sql += " ORDER BY created_at DESC"
    rows = query_db(sql, params)
    return jsonify({"data": [row_to_dict(r) for r in rows]})

@app.route('/api/favorites', methods=['POST'])
@login_required
def api_add_favorite():
    """添加收藏"""
    data = request.get_json()
    try:
        execute_db(
            "INSERT OR IGNORE INTO favorites (user_id, fav_type, target_id) VALUES (?, ?, ?)",
            (request.current_user['id'], data['fav_type'], str(data['target_id']))
        )
    except sqlite3.IntegrityError:
        pass
    return jsonify({"message": "已收藏"}), 201

@app.route('/api/favorites/<fav_type>/<target_id>', methods=['DELETE'])
@login_required
def api_remove_favorite(fav_type, target_id):
    """取消收藏"""
    execute_db(
        "DELETE FROM favorites WHERE user_id = ? AND fav_type = ? AND target_id = ?",
        (request.current_user['id'], fav_type, target_id)
    )
    return jsonify({"message": "已取消收藏"})

# ========== API: 刷题记录 ==========
@app.route('/api/quiz-records', methods=['GET'])
@login_required
def api_get_quiz_records():
    """获取我的刷题记录"""
    rows = query_db(
        """SELECT qr.*, e.type, e.question, e.university_id, u.name as university_name
           FROM quiz_records qr
           LEFT JOIN exam_papers e ON qr.exam_id = e.id
           LEFT JOIN universities u ON e.university_id = u.id
           WHERE qr.user_id = ? ORDER BY qr.created_at DESC LIMIT 100""",
        (request.current_user['id'],)
    )
    total = query_db(
        "SELECT COUNT(*) as total, SUM(is_correct) as correct FROM quiz_records WHERE user_id = ?",
        (request.current_user['id'],), one=True
    )
    return jsonify({
        "stats": {"total": total['total'] or 0, "correct": total['correct'] or 0},
        "data": [row_to_dict(r) for r in rows]
    })

@app.route('/api/quiz-records', methods=['POST'])
@login_required
def api_save_quiz_record():
    """保存刷题记录"""
    data = request.get_json()
    record_id = execute_db(
        "INSERT INTO quiz_records (user_id, exam_id, is_correct, user_answer) VALUES (?, ?, ?, ?)",
        (request.current_user['id'], data['exam_id'],
         1 if data.get('is_correct') else 0, data.get('user_answer', ''))
    )
    return jsonify({"message": "记录已保存", "id": record_id}), 201

# ========== API: 笔记 ==========
@app.route('/api/notes', methods=['GET'])
def api_list_notes():
    """获取笔记列表"""
    topic_id = request.args.get('topic_id')
    sql = """
        SELECT n.*, u.nickname, u.avatar FROM notes n
        LEFT JOIN users u ON n.user_id = u.id
    """
    params = []
    if topic_id:
        sql += " WHERE n.topic_id = ?"
        params.append(int(topic_id))
    sql += " ORDER BY n.created_at DESC"
    rows = query_db(sql, params)
    return jsonify({"data": [row_to_dict(r) for r in rows]})

@app.route('/api/notes', methods=['POST'])
@login_required
def api_create_note():
    """创建笔记"""
    data = request.get_json()
    note_id = execute_db(
        "INSERT INTO notes (user_id, title, content, topic_id) VALUES (?, ?, ?, ?)",
        (request.current_user['id'], data['title'], data['content'],
         data.get('topic_id'))
    )
    return jsonify({"message": "笔记已发布", "id": note_id}), 201

@app.route('/api/notes/<int:note_id>/like', methods=['POST'])
def api_like_note(note_id):
    """点赞笔记"""
    execute_db("UPDATE notes SET likes = likes + 1 WHERE id = ?", (note_id,))
    return jsonify({"message": "已点赞"})

# ========== API: 统计 ==========
@app.route('/api/stats', methods=['GET'])
def api_stats():
    """获取全站统计数据"""
    stats = {
        "universities": query_db("SELECT COUNT(*) as c FROM universities", one=True)['c'],
        "exams": query_db("SELECT COUNT(*) as c FROM exam_papers", one=True)['c'],
        "topics": query_db("SELECT COUNT(*) as c FROM topics", one=True)['c'],
        "posts": query_db("SELECT COUNT(*) as c FROM posts", one=True)['c'],
        "notes": query_db("SELECT COUNT(*) as c FROM notes", one=True)['c'],
        "users": query_db("SELECT COUNT(*) as c FROM users", one=True)['c'],
    }
    return jsonify(stats)

# ========== 静态文件服务（需登录） ==========
# 允许免登录访问的文件
PUBLIC_FILES = {'login.html'}

@app.route('/')
def index():
    if not check_page_auth():
        return redirect('/login.html')
    return send_from_directory(SITE_DIR, 'Index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    """服务静态文件，HTML 页面需登录"""
    # 安全检查：防止路径遍历
    safe_path = os.path.normpath(filename)
    if '..' in safe_path or safe_path.startswith('/'):
        return jsonify({"error": "Invalid path"}), 400

    full_path = os.path.join(SITE_DIR, safe_path)
    if os.path.isfile(full_path):
        # login.html 及非 HTML 文件（JS/CSS/图片/字体等）免登录
        if safe_path in PUBLIC_FILES or not safe_path.endswith('.html'):
            return send_from_directory(SITE_DIR, safe_path)
        # 其他 HTML 页面需要登录
        if not check_page_auth():
            return redirect('/login.html')
        return send_from_directory(SITE_DIR, safe_path)
    return jsonify({"error": "File not found", "path": filename}), 404

# ========== 启动 ==========
with app.app_context():
    init_sessions_table()

if __name__ == '__main__':
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'
    print(f"网站根目录: {SITE_DIR}")
    print(f"数据库路径: {DB_PATH}")
    print(f"启动地址: http://localhost:{PORT}")
    print(f"API 文档: http://localhost:{PORT}/api/stats")
    app.run(host=HOST, port=PORT, debug=debug)

