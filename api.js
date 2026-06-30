/**
 * 新传考研网站 - 共享 API 客户端
 * 所有页面通过此模块与后端数据库交互
 * 用法: <script src="api.js"></script> → 然后使用 XC_API.xxx()
 */
const XC_API = (function () {
    const BASE = ''; // 同源，无需配置

    // ---- Token 管理 ----
    function getToken() {
        return localStorage.getItem('xc_token') || '';
    }
    function setToken(token) {
        if (token) localStorage.setItem('xc_token', token);
        else localStorage.removeItem('xc_token');
    }
    function isLoggedIn() {
        return !!getToken();
    }

    // ---- 通用请求 ----
    async function request(method, path, body) {
        const opts = {
            method,
            headers: { 'Content-Type': 'application/json' }
        };
        const token = getToken();
        if (token) opts.headers['Authorization'] = 'Bearer ' + token;
        if (body) opts.body = JSON.stringify(body);

        const resp = await fetch(BASE + path, opts);
        const data = await resp.json();
        if (!resp.ok) {
            throw new Error(data.error || '请求失败 (' + resp.status + ')');
        }
        return data;
    }

    // ========== 院校 API ==========
    const universities = {
        list: (params) => {
            const q = params ? '?' + new URLSearchParams(params).toString() : '';
            return request('GET', '/api/universities' + q);
        },
        get: (id) => request('GET', '/api/universities/' + id),
        create: (data) => request('POST', '/api/universities', data),
        update: (id, data) => request('PUT', '/api/universities/' + id, data),
        remove: (id) => request('DELETE', '/api/universities/' + id)
    };

    // ========== 真题 API ==========
    const exams = {
        list: (params) => {
            const q = params ? '?' + new URLSearchParams(params).toString() : '';
            return request('GET', '/api/exams' + q);
        },
        get: (id) => request('GET', '/api/exams/' + id),
        create: (data) => request('POST', '/api/exams', data),
        remove: (id) => request('DELETE', '/api/exams/' + id),
        random: (params) => {
            const q = params ? '?' + new URLSearchParams(params).toString() : '';
            return request('GET', '/api/exams/random' + q);
        }
    };

    // ========== 专题 API ==========
    const topics = {
        list: () => request('GET', '/api/topics'),
        get: (id) => request('GET', '/api/topics/' + id)
    };

    // ========== 认证 API ==========
    const auth = {
        register: (username, password, nickname) =>
            request('POST', '/api/auth/register', { username, password, nickname }),
        login: (username, password) =>
            request('POST', '/api/auth/login', { username, password }),
        me: () => request('GET', '/api/auth/me'),
        logout: () => {
            setToken('');
            return request('POST', '/api/auth/logout');
        }
    };

    // ========== 社区 API ==========
    const posts = {
        list: (params) => {
            const q = params ? '?' + new URLSearchParams(params).toString() : '';
            return request('GET', '/api/posts' + q);
        },
        get: (id) => request('GET', '/api/posts/' + id),
        create: (data) => request('POST', '/api/posts', data),
        comment: (postId, content) =>
            request('POST', '/api/posts/' + postId + '/comments', { content }),
        like: (postId) => request('POST', '/api/posts/' + postId + '/like')
    };

    // ========== 学习进度 API ==========
    const progress = {
        list: () => request('GET', '/api/progress'),
        update: (topicId, progressVal) =>
            request('POST', '/api/progress', { topic_id: topicId, progress: progressVal })
    };

    // ========== 收藏 API ==========
    const favorites = {
        list: (type) => {
            const q = type ? '?type=' + type : '';
            return request('GET', '/api/favorites' + q);
        },
        add: (favType, targetId) =>
            request('POST', '/api/favorites', { fav_type: favType, target_id: targetId }),
        remove: (favType, targetId) =>
            request('DELETE', '/api/favorites/' + favType + '/' + targetId)
    };

    // ========== 刷题记录 API ==========
    const quiz = {
        records: () => request('GET', '/api/quiz-records'),
        save: (examId, isCorrect, userAnswer) =>
            request('POST', '/api/quiz-records', { exam_id: examId, is_correct: isCorrect, user_answer: userAnswer })
    };

    // ========== 笔记 API ==========
    const notes = {
        list: (topicId) => {
            const q = topicId ? '?topic_id=' + topicId : '';
            return request('GET', '/api/notes' + q);
        },
        create: (data) => request('POST', '/api/notes', data),
        like: (noteId) => request('POST', '/api/notes/' + noteId + '/like')
    };

    // ========== 统计 API ==========
    const stats = {
        get: () => request('GET', '/api/stats')
    };

    // ========== UI 组件：登录弹窗 ==========
    function showLoginModal(onSuccess) {
        // 移除已存在的弹窗
        const old = document.getElementById('xc-login-modal');
        if (old) old.remove();

        const modal = document.createElement('div');
        modal.id = 'xc-login-modal';
        modal.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);z-index:9999;display:flex;align-items:center;justify-content:center;';
        modal.innerHTML = `
            <div style="background:white;border-radius:20px;padding:32px;width:360px;max-width:90vw;box-shadow:0 20px 60px rgba(0,0,0,0.3);">
                <h2 style="margin:0 0 8px;font-size:1.3rem;background:linear-gradient(135deg,#1f6e8c,#2c9e6e);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">登录 / 注册</h2>
                <p style="color:#888;font-size:0.82rem;margin:0 0 20px;">登录后可发帖、收藏、记录学习进度</p>
                <div style="margin-bottom:12px;">
                    <input id="xc-login-user" type="text" placeholder="用户名" style="width:100%;padding:10px 14px;border:1.5px solid #e2edf2;border-radius:12px;font-size:0.9rem;outline:none;box-sizing:border-box;">
                </div>
                <div style="margin-bottom:12px;">
                    <input id="xc-login-pass" type="password" placeholder="密码（至少6位）" style="width:100%;padding:10px 14px;border:1.5px solid #e2edf2;border-radius:12px;font-size:0.9rem;outline:none;box-sizing:border-box;">
                </div>
                <div style="margin-bottom:16px;">
                    <input id="xc-login-nick" type="text" placeholder="昵称（注册时填写，登录可留空）" style="width:100%;padding:10px 14px;border:1.5px solid #e2edf2;border-radius:12px;font-size:0.9rem;outline:none;box-sizing:border-box;">
                </div>
                <div id="xc-login-error" style="color:#e74c3c;font-size:0.82rem;margin-bottom:12px;display:none;"></div>
                <div style="display:flex;gap:10px;">
                    <button id="xc-btn-login" style="flex:1;padding:10px;border:none;border-radius:12px;background:linear-gradient(135deg,#1f6e8c,#2c9e6e);color:white;font-weight:600;cursor:pointer;font-size:0.9rem;">登录</button>
                    <button id="xc-btn-register" style="flex:1;padding:10px;border:1.5px solid #1f6e8c;border-radius:12px;background:white;color:#1f6e8c;font-weight:600;cursor:pointer;font-size:0.9rem;">注册</button>
                </div>
                <button id="xc-login-close" style="width:100%;margin-top:10px;padding:8px;border:none;background:transparent;color:#999;cursor:pointer;font-size:0.82rem;">关闭</button>
            </div>
        `;
        document.body.appendChild(modal);

        const errEl = modal.querySelector('#xc-login-error');
        const showError = (msg) => { errEl.textContent = msg; errEl.style.display = 'block'; };

        modal.querySelector('#xc-btn-login').onclick = async () => {
            const u = modal.querySelector('#xc-login-user').value.trim();
            const p = modal.querySelector('#xc-login-pass').value;
            if (!u || !p) return showError('请填写用户名和密码');
            try {
                const data = await auth.login(u, p);
                setToken(data.token);
                modal.remove();
                if (onSuccess) onSuccess(data.user);
            } catch (e) { showError(e.message); }
        };

        modal.querySelector('#xc-btn-register').onclick = async () => {
            const u = modal.querySelector('#xc-login-user').value.trim();
            const p = modal.querySelector('#xc-login-pass').value;
            const n = modal.querySelector('#xc-login-nick').value.trim() || u;
            if (!u || !p) return showError('请填写用户名和密码');
            if (p.length < 6) return showError('密码至少6位');
            try {
                const data = await auth.register(u, p, n);
                setToken(data.token);
                modal.remove();
                if (onSuccess) onSuccess(data.user);
            } catch (e) { showError(e.message); }
        };

        modal.querySelector('#xc-login-close').onclick = () => modal.remove();
        modal.onclick = (e) => { if (e.target === modal) modal.remove(); };
    }

    return {
        universities, exams, topics, auth, posts, progress,
        favorites, quiz, notes, stats,
        getToken, setToken, isLoggedIn, showLoginModal
    };
})();
