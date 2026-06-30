/**
 * auth.js — 全站共享认证脚本
 * 功能：获取当前登录用户 → 在导航栏注入用户名+退出按钮 → 退出时清除会话
 */
(function () {
    'use strict';

    async function initAuth() {
        try {
            const resp = await fetch('/api/auth/check', { credentials: 'include' });
            const data = await resp.json();
            if (data.user) {
                injectUserBadge(data.user);
            }
        } catch (e) {
            // 静默失败，后端会处理重定向
        }
    }

    function injectUserBadge(user) {
        // 查找导航栏
        const nav = document.querySelector('.topnav') || document.querySelector('nav');
        if (!nav) return;

        // 避免重复注入
        if (document.getElementById('authBadge')) return;

        const badge = document.createElement('div');
        badge.id = 'authBadge';
        badge.style.cssText = `
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 0.35rem 0.7rem;
            background: linear-gradient(135deg, #e8f4f8, #eef9f4);
            border-radius: 20px;
            border: 1px solid #d0e6ec;
            font-size: 0.8rem;
            white-space: nowrap;
        `;

        // 头像 / 图标
        const avatar = document.createElement('span');
        avatar.style.cssText = `
            width: 26px; height: 26px;
            border-radius: 50%;
            background: linear-gradient(135deg, #1f6e8c, #2c9e6e);
            color: white;
            display: flex; align-items: center; justify-content: center;
            font-size: 0.75rem; font-weight: 700;
            flex-shrink: 0;
        `;
        const displayName = user.nickname || user.username || '用户';
        avatar.textContent = displayName.charAt(0).toUpperCase();

        // 用户名
        const nameSpan = document.createElement('span');
        nameSpan.style.cssText = 'color:#1f6e8c;font-weight:600;max-width:100px;overflow:hidden;text-overflow:ellipsis;';
        nameSpan.textContent = displayName;
        nameSpan.title = displayName;

        // 退出按钮
        const logoutBtn = document.createElement('button');
        logoutBtn.innerHTML = '<i class="fas fa-sign-out-alt"></i>';
        logoutBtn.style.cssText = `
            border: none;
            background: transparent;
            color: #c0392b;
            cursor: pointer;
            font-size: 0.85rem;
            padding: 2px 6px;
            border-radius: 6px;
            transition: background 0.2s;
        `;
        logoutBtn.title = '退出登录';
        logoutBtn.onmouseover = function () { this.style.background = '#fdeaea'; };
        logoutBtn.onmouseout = function () { this.style.background = 'transparent'; };
        logoutBtn.onclick = doLogout;

        badge.appendChild(avatar);
        badge.appendChild(nameSpan);
        badge.appendChild(logoutBtn);

        // 插入到 nav 的末尾（但在 hamburger 按钮之前，如果有）
        const hamburger = nav.querySelector('.nav-hamburger');
        if (hamburger) {
            nav.insertBefore(badge, hamburger);
        } else {
            nav.appendChild(badge);
        }
    }

    async function doLogout() {
        try {
            await fetch('/api/auth/logout', {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json' },
                body: '{}'
            });
        } catch (e) { /* ignore */ }
        window.location.href = '/login.html';
    }

    // DOM 就绪后初始化
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initAuth);
    } else {
        initAuth();
    }
})();
