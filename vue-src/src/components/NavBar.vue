<template>
  <nav class="navbar">
    <div class="nav-container">
      <div class="nav-brand">
        <div class="brand-logo">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/>
          </svg>
        </div>
        <div class="brand-info">
          <h1 class="brand-title">CMDB</h1>
          <span class="brand-subtitle">主机资产管理系统</span>
        </div>
      </div>
      <div class="nav-menu">
        <a href="#" class="nav-item active">🖥️ 主机列表</a>
        <a href="#" class="nav-item">📊 统计分析</a>
        <a href="#" class="nav-item">🏷️ 标签管理</a>
      </div>
      <div class="nav-right">
        <button class="btn-icon" @click="$emit('toggle-theme')" :title="darkMode ? '浅色模式' : '深色模式'">
          {{ darkMode ? '☀️' : '🌙' }}
        </button>
        <div class="user-info">
          <span class="user-avatar">👨‍💻</span>
          <span class="user-name">管理员</span>
        </div>
      </div>
    </div>
  </nav>
</template>

<script setup>
defineProps({ darkMode: Boolean })
defineEmits(['toggle-theme'])
</script>

<style scoped>
.navbar {
  background: linear-gradient(135deg, var(--primary) 0%, var(--primary-hover) 100%);
  color: white;
  box-shadow: var(--shadow-md);
  position: sticky;
  top: 0;
  z-index: 100;
}
.nav-container {
  max-width: 1440px;
  margin: 0 auto;
  padding: 0 24px;
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.nav-brand { display: flex; align-items: center; gap: 12px; }
.brand-logo {
  width: 40px; height: 40px;
  background: rgba(255,255,255,0.2);
  border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
}
.brand-title { font-size: 20px; font-weight: 700; }
.brand-subtitle { font-size: 11px; opacity: 0.85; }
.nav-menu { display: flex; gap: 4px; }
.nav-item {
  padding: 10px 16px;
  color: rgba(255,255,255,0.85);
  text-decoration: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
}
.nav-item:hover, .nav-item.active { background: rgba(255,255,255,0.2); color: white; }
.nav-right { display: flex; align-items: center; gap: 16px; }
.btn-icon {
  width: 36px; height: 36px;
  border: none; background: rgba(255,255,255,0.15);
  border-radius: 8px;
  cursor: pointer; font-size: 18px;
}
.user-info {
  display: flex; align-items: center; gap: 8px;
  padding: 6px 12px;
  background: rgba(255,255,255,0.15);
  border-radius: 20px;
}
</style>
