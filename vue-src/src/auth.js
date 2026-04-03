/**
 * 认证模块
 */

const API_BASE = '';

// 检查登录状态
export async function checkAuth() {
  try {
    const res = await fetch(`${API_BASE}/api/auth/me`);
    if (res.ok) {
      const data = await res.json();
      return data.success ? data.user : null;
    }
  } catch (e) {
    console.error('检查登录状态失败:', e);
  }
  return null;
}

// 登录
export async function login(username, password) {
  try {
    const res = await fetch(`${API_BASE}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });
    const data = await res.json();
    return data;
  } catch (e) {
    return { success: false, message: '网络错误' };
  }
}

// 登出
export async function logout() {
  try {
    await fetch(`${API_BASE}/api/auth/logout`, { method: 'POST' });
  } catch (e) {
    console.error('登出失败:', e);
  }
}

// 带认证的 fetch 封装
export async function authFetch(url, options = {}) {
  try {
    let res = await fetch(url, options);
    
    // 如果返回 401，说明需要登录
    if (res.status === 401) {
      const data = await res.json().catch(() => ({}));
      if (data.require_login) {
        // 跳转到登录页
        window.location.href = '/login.html';
        return null;
      }
    }
    
    return res;
  } catch (e) {
    console.error('authFetch 网络错误:', url, e);
    throw e;
  }
}
