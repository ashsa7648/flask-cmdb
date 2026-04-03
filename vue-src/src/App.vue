<template>
  <div class="app">
    <!-- 导航栏 -->
    <nav class="navbar">
      <div class="nav-container">
        <div class="nav-brand">
          <div class="brand-logo">🖥️</div>
          <div class="brand-info">
            <h1 class="brand-title">CMDB</h1>
            <span class="brand-subtitle">主机资产管理系统</span>
          </div>
        </div>
        <div class="nav-right">
          <button class="btn-icon" @click="toggleTheme">{{ darkMode ? '☀️' : '🌙' }}</button>
          <div class="user-info" v-if="currentUser">
            <span class="user-name">👤 {{ currentUser.username }}</span>
            <button class="btn-logout" @click="handleLogout">退出</button>
          </div>
        </div>
      </div>
    </nav>

    <main class="main-container">
      <!-- 统计卡片 -->
      <div class="stats-section">
        <div class="stat-card" v-for="stat in statCards" :key="stat.label">
          <div class="stat-icon">{{ stat.icon }}</div>
          <div class="stat-content">
            <div class="stat-value">{{ stat.value }}</div>
            <div class="stat-label">{{ stat.label }}</div>
          </div>
        </div>
      </div>

      <!-- 工具栏 -->
      <div class="toolbar">
        <div class="toolbar-left">
          <div class="search-box">
            <input v-model="search" placeholder="搜索主机名、IP、负责人..." @keyup.enter="loadData">
            <button class="btn-search" @click="loadData">搜索</button>
          </div>
          <select v-model="filterStatus" @change="loadData">
            <option value="">全部状态</option>
            <option value="online">运行中</option>
            <option value="offline">已离线</option>
            <option value="maintenance">维护中</option>
          </select>
          <select v-model="filterEnvironment" @change="loadData">
            <option value="">全部环境</option>
            <option value="production">生产</option>
            <option value="staging">预发布</option>
            <option value="development">开发</option>
            <option value="test">测试</option>
          </select>
        </div>
        <div class="toolbar-right">
          <!-- 自动刷新控制 -->
          <div class="auto-refresh-control" style="display:flex;align-items:center;gap:8px;margin-right:12px">
            <label class="checkbox-label" style="margin:0;white-space:nowrap">
              <input type="checkbox" v-model="autoRefreshEnabled" @change="toggleAutoRefresh">
              <span>🔄 自动刷新</span>
            </label>
            <select v-model="autoRefreshInterval" @change="toggleAutoRefresh" class="form-input" style="width:80px;padding:4px 6px">
              <option value="30">30 秒</option>
              <option value="60">1 分钟</option>
              <option value="120">2 分钟</option>
              <option value="300">5 分钟</option>
            </select>
            <span v-if="autoRefreshEnabled && lastAutoRefresh" class="last-refresh-time" style="font-size:12px;color:var(--text-secondary)">
              上次：{{lastAutoRefresh}}
            </span>
          </div>
          <div class="view-switch">
            <button :class="['view-btn', {active: view==='cards'}]" @click="view='cards'">▦</button>
            <button :class="['view-btn', {active: view==='table'}]" @click="view='table'">☰</button>
          </div>
          <button class="btn btn-outline" @click="showImport=true">📥 导入</button>
          <button class="btn btn-outline" @click="exportData">📤 导出</button>
          <button class="btn btn-primary" @click="showModal=true">+ 新增主机</button>
        </div>
      </div>

      <!-- 批量操作 -->
      <div class="bulk-bar" v-if="selected.size>0">
        <span>已选择 <strong>{{selected.size}}</strong> 项</span>
        <div class="bulk-actions">
          <button class="btn btn-sm btn-outline" @click="batchCheckStatus" :disabled="checkingStatus">
            {{checkingStatus ? '⏳ 检测中...' : '🔄 批量刷新状态'}}
          </button>
          <button class="btn btn-sm btn-outline" @click="showBatchSsh=true">⚙️ 批量设置 SSH</button>
          <button class="btn btn-sm btn-primary" @click="batchCollect" :disabled="batchCollecting">
            {{batchCollecting ? '⏳ 采集中...' : '📊 批量采集'}}
          </button>
          <button class="btn btn-sm btn-outline" @click="showBatch=true">批量修改</button>
          <button class="btn btn-sm btn-danger" @click="batchDelete">批量删除</button>
        </div>
      </div>

      <!-- 卡片视图 -->
      <div class="host-grid" v-if="view==='cards'">
        <div class="host-card" v-for="h in hosts" :key="h.id" :class="{selected: selected.has(h.id)}">
          <input type="checkbox" :checked="selected.has(h.id)" @change="toggleSelect(h.id)" class="card-checkbox">
          <div class="card-header">
            <div>
              <div class="card-hostname" @click="showDetail(h)">{{h.hostname}}</div>
              <div class="card-id">ID: {{h.id}}</div>
            </div>
            <span :class="['status-badge', h.status]">{{getStatusText(h.status)}}</span>
          </div>
          <div class="card-ip">{{h.ip_address}}</div>
          <div class="card-specs">
            <div class="spec-item"><div class="spec-value">{{h.cpu_cores||0}}</div><div class="spec-label">CPU</div></div>
            <div class="spec-item"><div class="spec-value">{{formatNum(h.memory_gb)}}</div><div class="spec-label">内存 GB</div></div>
            <div class="spec-item"><div class="spec-value">{{formatNum(h.disk_gb)}}</div><div class="spec-label">磁盘 GB</div></div>
          </div>
          <div class="card-meta">
            <span :class="['meta-tag', 'env-'+h.environment]">{{getEnvText(h.environment)}}</span>
            <span class="meta-tag" v-if="h.os">💿 {{h.os}}</span>
            <span class="meta-tag" v-if="h.owner">👤 {{h.owner}}</span>
          </div>
          <!-- 采集状态提示 -->
          <div class="collect-status" v-if="h.last_collected_at">
            <span class="status-dot">🟢</span>
            <span class="status-text">已采集：{{formatDate(h.last_collected_at)}}</span>
          </div>
          <div class="collect-status" v-else>
            <span class="status-dot">⚪</span>
            <span class="status-text">未采集</span>
          </div>
          <div class="card-actions">
            <button class="btn btn-sm btn-outline" @click="checkHostStatus(h)" :disabled="checkingStatusHost===h.id">
              {{checkingStatusHost===h.id ? '⏳' : '🔄 刷新状态'}}
            </button>
            <button class="btn btn-sm btn-secondary" @click="showDetail(h)">详情</button>
            <button class="btn btn-sm btn-success" @click="quickCollect(h)" :disabled="collectingHost===h.id">
              {{collectingHost===h.id ? '⏳' : '📊 采集'}}
            </button>
            <button class="btn btn-sm btn-secondary" @click="editHost(h)">编辑</button>
            <button class="btn btn-sm btn-danger" @click="deleteHost(h)">删除</button>
          </div>
        </div>
      </div>

      <!-- 表格视图 -->
      <div class="table-container" v-else>
        <table class="data-table">
          <thead>
            <tr>
              <th><input type="checkbox" :checked="allSelected" @change="toggleSelectAll"></th>
              <th>主机名</th><th>IP 地址</th><th>状态</th><th>环境</th><th>配置</th><th>采集状态</th><th>负责人</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="h in hosts" :key="h.id" :class="{selected: selected.has(h.id)}">
              <td><input type="checkbox" :checked="selected.has(h.id)" @change="toggleSelect(h.id)"></td>
              <td @click="showDetail(h)" class="table-hostname">{{h.hostname}}</td>
              <td class="table-ip">{{h.ip_address}}</td>
              <td><span :class="['status-badge', h.status]">{{getStatusText(h.status)}}</span></td>
              <td><span :class="['meta-tag', 'env-'+h.environment]">{{getEnvText(h.environment)}}</span></td>
              <td>{{h.cpu_cores}}核/{{formatNum(h.memory_gb)}}GB/{{formatNum(h.disk_gb)}}GB</td>
              <td>
                <span v-if="h.last_collected_at" class="table-collected">🟢 {{formatDate(h.last_collected_at)}}</span>
                <span v-else class="table-not-collected">⚪ 未采集</span>
              </td>
              <td>{{h.owner||'-'}}</td>
              <td>
                <button class="btn btn-sm btn-outline" @click="checkHostStatus(h)" :disabled="checkingStatusHost===h.id" style="margin-right:4px">
                  {{checkingStatusHost===h.id ? '⏳' : '🔄'}}
                </button>
                <button class="btn btn-sm btn-success" @click="quickCollect(h)" :disabled="collectingHost===h.id">
                  {{collectingHost===h.id ? '⏳' : '📊 采集'}}
                </button>
                <button class="btn btn-sm btn-secondary" @click="showDetail(h)">详情</button>
                <button class="btn btn-sm btn-secondary" @click="editHost(h)">编辑</button>
                <button class="btn btn-sm btn-danger" @click="deleteHost(h)">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- 分页 -->
      <div class="pagination" v-if="totalPages>0">
        <div class="pagination-info">显示 {{(currentPage-1)*20+1}} - {{Math.min(currentPage*20, total)}} 共 {{total}} 条</div>
        <div class="pagination-controls">
          <button class="btn-page" @click="changePage(-1)" :disabled="currentPage<=1">上一页</button>
          <span class="page-numbers">
            <button v-for="p in pageRange" :key="p" :class="['page-btn',{active:p===currentPage}]" @click="goToPage(p)">{{p}}</button>
          </span>
          <button class="btn-page" @click="changePage(1)" :disabled="currentPage>=totalPages">下一页</button>
        </div>
      </div>
    </main>

    <!-- 新增/编辑弹窗 -->
    <div class="modal-overlay" v-if="showModal" @click.self="showModal=false">
      <div class="modal">
        <div class="modal-header">
          <h2 class="modal-title">{{editingHost?.id ? '编辑主机' : '新增主机'}}</h2>
          <button class="modal-close" @click="showModal=false">×</button>
        </div>
        <div class="modal-body">
          <div class="form-row">
            <div class="form-group"><label class="form-label">主机名 *</label><input v-model="form.hostname" class="form-input" required></div>
            <div class="form-group"><label class="form-label">IP 地址 *</label><input v-model="form.ip_address" class="form-input" required></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">操作系统</label><input v-model="form.os" class="form-input"></div>
            <div class="form-group"><label class="form-label">负责人</label><input v-model="form.owner" class="form-input"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">CPU</label><input v-model.number="form.cpu_cores" type="number" class="form-input"></div>
            <div class="form-group"><label class="form-label">内存 GB</label><input v-model.number="form.memory_gb" type="number" step="0.1" class="form-input"></div>
            <div class="form-group"><label class="form-label">磁盘 GB</label><input v-model.number="form.disk_gb" type="number" step="0.1" class="form-input"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">状态</label><select v-model="form.status" class="form-input"><option value="online">运行中</option><option value="offline">已离线</option><option value="maintenance">维护中</option></select></div>
            <div class="form-group"><label class="form-label">环境</label><select v-model="form.environment" class="form-input"><option value="production">生产</option><option value="staging">预发布</option><option value="development">开发</option><option value="test">测试</option></select></div>
            <div class="form-group"><label class="form-label">位置</label><input v-model="form.location" class="form-input"></div>
          </div>
          
          <!-- SSH 配置区域 -->
          <div class="ssh-config-section">
            <div class="section-header">
              <span>🔐 SSH 配置（用于自动采集）</span>
            </div>
            <div class="form-row">
              <div class="form-group"><label class="form-label">SSH 端口</label><input v-model.number="form.ssh_port" type="number" class="form-input" placeholder="22"></div>
              <div class="form-group"><label class="form-label">SSH 用户</label><input v-model="form.ssh_user" class="form-input" placeholder="root"></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label class="form-label">SSH 密码</label><input v-model="form.ssh_password" type="password" class="form-input" placeholder="输入密码或使用密钥"></div>
              <div class="form-group"><label class="form-label">SSH 密钥路径</label><input v-model="form.ssh_key_path" class="form-input" placeholder="/root/.ssh/id_rsa"></div>
            </div>
            <div class="form-row">
              <label class="checkbox-label">
                <input type="checkbox" v-model="form.save_credentials">
                <span>保存 SSH 凭证到数据库（方便下次采集）</span>
              </label>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showModal=false">取消</button>
          <button class="btn btn-primary" @click="saveHost">保存</button>
        </div>
      </div>
    </div>

    <!-- 详情弹窗 -->
    <div class="modal-overlay" v-if="showDetailModal" @click.self="showDetailModal=false">
      <div class="modal modal-lg">
        <div class="modal-header">
          <h2 class="modal-title">主机详情 - {{detailHost?.hostname}}</h2>
          <button class="modal-close" @click="showDetailModal=false">×</button>
        </div>
        <div class="modal-body" v-if="detailHost">
          <!-- 采集操作区 -->
          <div class="collect-action-bar">
            <div class="collect-info">
              <span class="collect-label">📊 数据采集</span>
              <span v-if="detailHost.last_collected_at" class="collect-time">
                最后采集：{{detailHost.last_collected_at}}
              </span>
              <span v-else class="collect-time-not">尚未采集</span>
            </div>
            <div class="collect-buttons">
              <button class="btn btn-sm btn-outline" @click="checkDetailHostStatus" :disabled="checkingStatus">
                {{checkingStatus ? '⏳' : '🔄 刷新状态'}}
              </button>
              <button class="btn btn-sm btn-outline" @click="showSshModal=true">⚙️ 配置 SSH</button>
              <button class="btn btn-sm btn-primary" @click="collectNow" :disabled="collecting">
                {{collecting ? '⏳ 采集中...' : '🔄 立即采集'}}
              </button>
            </div>
          </div>

          <!-- 基本信息 -->
          <h3 class="section-title">基本信息</h3>
          <div class="detail-grid">
            <div class="detail-item"><div class="detail-label">主机名</div><div class="detail-value">{{detailHost.hostname}}</div></div>
            <div class="detail-item"><div class="detail-label">IP 地址</div><div class="detail-value">{{detailHost.ip_address}}</div></div>
            <div class="detail-item"><div class="detail-label">状态</div><div class="detail-value"><span :class="['status-badge', detailHost.status]">{{getStatusText(detailHost.status)}}</span></div></div>
            <div class="detail-item"><div class="detail-label">环境</div><div class="detail-value"><span :class="['meta-tag', 'env-'+detailHost.environment]">{{getEnvText(detailHost.environment)}}</span></div></div>
            <div class="detail-item"><div class="detail-label">操作系统</div><div class="detail-value">{{detailHost.os||'-'}}</div></div>
            <div class="detail-item"><div class="detail-label">位置</div><div class="detail-value">{{detailHost.location||'-'}}</div></div>
            <div class="detail-item"><div class="detail-label">负责人</div><div class="detail-value">{{detailHost.owner||'-'}}</div></div>
            <div class="detail-item"><div class="detail-label">创建时间</div><div class="detail-value">{{detailHost.created_at||'-'}}</div></div>
          </div>

          <!-- 硬件配置 -->
          <h3 class="section-title">硬件配置</h3>
          <div class="detail-specs">
            <div class="detail-spec"><div class="detail-spec-value">{{detailHost.cpu_cores}}</div><div class="detail-spec-label">CPU 核心</div></div>
            <div class="detail-spec"><div class="detail-spec-value">{{formatNum(detailHost.memory_gb)}}</div><div class="detail-spec-label">内存 (GB)</div></div>
            <div class="detail-spec"><div class="detail-spec-value">{{formatNum(detailHost.disk_gb)}}</div><div class="detail-spec-label">总磁盘 (GB)</div></div>
          </div>

          <!-- 网卡信息 -->
          <h3 class="section-title">
            网卡信息
            <button class="btn btn-sm btn-primary" @click="showAddNetwork=true" style="float:right">+ 添加网卡</button>
          </h3>
          <div class="detail-grid" v-if="networks.length>0">
            <div class="detail-item network-card" v-for="net in networks" :key="net.id">
              <div class="detail-header">
                <div class="detail-value">{{net.device_name}}</div>
                <div class="detail-actions">
                  <button class="btn-icon-sm" @click="editNetwork(net)">✏️</button>
                  <button class="btn-icon-sm" @click="deleteNetwork(net)">🗑️</button>
                </div>
              </div>
              <div class="detail-row"><span class="detail-label">MAC:</span> <span>{{net.mac_address||'-'}}</span></div>
              <div class="detail-row"><span class="detail-label">IP:</span> <span>{{net.ip_address||'-'}}</span></div>
              <div class="detail-row"><span class="detail-label">子网掩码:</span> <span>{{net.netmask||'-'}}</span></div>
              <div class="detail-row"><span class="detail-label">网关:</span> <span>{{net.gateway||'-'}}</span></div>
              <div class="detail-row"><span class="detail-label">状态:</span> <span :class="['status-text', net.status]">{{net.status}}</span></div>
              <div class="detail-row" v-if="net.speed"><span class="detail-label">速度:</span> <span>{{net.speed}}</span></div>
            </div>
          </div>
          <div class="empty-tip" v-else>暂无网卡信息，点击「添加网卡」或「立即采集」自动获取</div>

          <!-- 磁盘挂载 -->
          <h3 class="section-title">
            磁盘挂载
            <button class="btn btn-sm btn-primary" @click="showAddDisk=true" style="float:right">+ 添加挂载</button>
          </h3>
          <div class="disk-list" v-if="disks.length>0">
            <div class="disk-card" v-for="disk in disks" :key="disk.id">
              <div class="disk-header">
                <div>
                  <div class="disk-device">{{disk.device_name}}</div>
                  <div class="disk-mount">{{disk.mount_point||'未挂载'}}</div>
                </div>
                <div class="detail-actions">
                  <button class="btn-icon-sm" @click="editDisk(disk)">✏️</button>
                  <button class="btn-icon-sm" @click="deleteDisk(disk)">🗑️</button>
                </div>
              </div>
              <div class="disk-info">
                <div class="disk-stat"><span class="label">类型</span><span class="value">{{disk.disk_type}}</span></div>
                <div class="disk-stat"><span class="label">文件系统</span><span class="value">{{disk.fs_type||'-'}}</span></div>
                <div class="disk-stat"><span class="label">状态</span><span :class="['status-text', disk.status]">{{disk.status}}</span></div>
              </div>
              <div class="disk-usage" v-if="disk.total_gb">
                <div class="usage-bar">
                  <div class="usage-fill" :style="{width: (disk.usage_percent||0)+'%'}"></div>
                </div>
                <div class="usage-text">
                  <span>已用 {{disk.used_gb||0}}GB / {{disk.total_gb}}GB</span>
                  <span>{{disk.usage_percent||0}}%</span>
                </div>
              </div>
            </div>
          </div>
          <div class="empty-tip" v-else>暂无磁盘挂载信息，点击「添加挂载」或「立即采集」自动获取</div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showDetailModal=false">关闭</button>
          <button class="btn btn-primary" @click="editHost(detailHost);showDetailModal=false">编辑</button>
        </div>
      </div>
    </div>

    <!-- SSH 配置弹窗 -->
    <div class="modal-overlay" v-if="showSshModal" @click.self="showSshModal=false">
      <div class="modal">
        <div class="modal-header">
          <h2 class="modal-title">⚙️ SSH 配置</h2>
          <button class="modal-close" @click="showSshModal=false">×</button>
        </div>
        <div class="modal-body">
          <div class="ssh-tips">
            <p>📝 配置 SSH 连接信息后，可以自动采集主机的硬件、网卡、磁盘信息。</p>
          </div>
          
          <!-- 测试结果显示 -->
          <div class="test-result" v-if="testResult">
            <div :class="['result-icon', testResult.success ? 'success' : 'error']">
              {{testResult.success ? '✅' : '❌'}}
            </div>
            <div class="result-message">
              <div class="result-title">{{testResult.success ? '连接成功' : '连接失败'}}</div>
              <div class="result-detail">{{testResult.message}}</div>
            </div>
          </div>
          
          <div class="form-row">
            <div class="form-group"><label class="form-label">SSH 端口</label><input v-model="sshForm.ssh_port" type="number" class="form-input" placeholder="22"></div>
            <div class="form-group"><label class="form-label">SSH 用户</label><input v-model="sshForm.ssh_user" class="form-input" placeholder="root"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">SSH 密码</label><input v-model="sshForm.ssh_password" type="password" class="form-input" placeholder="二选一"></div>
            <div class="form-group"><label class="form-label">SSH 密钥路径</label><input v-model="sshForm.ssh_key_path" class="form-input" placeholder="/root/.ssh/id_rsa"></div>
          </div>
          <div class="form-row">
            <label class="checkbox-label">
              <input type="checkbox" v-model="sshForm.save_credentials">
              <span>保存凭证到数据库（方便下次采集）</span>
            </label>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showSshModal=false">取消</button>
          <button class="btn btn-outline" @click="testSshConnection" :disabled="testing || !sshForm.ssh_password">
            {{testing ? '⏳ 测试中...' : '🔌 测试连接'}}
          </button>
          <button class="btn btn-primary" @click="saveSshAndCollect" :disabled="testing">
            💾 保存并采集
          </button>
        </div>
      </div>
    </div>

    <!-- 批量修改弹窗 -->
    <div class="modal-overlay" v-if="showBatch" @click.self="showBatch=false">
      <div class="modal">
        <div class="modal-header"><h2 class="modal-title">批量修改</h2><button class="modal-close" @click="showBatch=false">×</button></div>
        <div class="modal-body">
          <div class="form-group"><label class="form-label">状态</label><select v-model="batchForm.status" class="form-input"><option value="">不修改</option><option value="online">运行中</option><option value="offline">已离线</option><option value="maintenance">维护中</option></select></div>
          <div class="form-group"><label class="form-label">环境</label><select v-model="batchForm.environment" class="form-input"><option value="">不修改</option><option value="production">生产</option><option value="staging">预发布</option><option value="development">开发</option><option value="test">测试</option></select></div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showBatch=false">取消</button>
          <button class="btn btn-primary" @click="batchUpdate">确认</button>
        </div>
      </div>
    </div>

    <!-- 批量设置 SSH 弹窗 -->
    <div class="modal-overlay" v-if="showBatchSsh" @click.self="showBatchSsh=false">
      <div class="modal">
        <div class="modal-header">
          <h2 class="modal-title">⚙️ 批量设置 SSH 配置</h2>
          <button class="modal-close" @click="showBatchSsh=false">×</button>
        </div>
        <div class="modal-body">
          <div class="ssh-tips">
            <p>📝 为选中的 <strong>{{selected.size}}</strong> 台主机设置统一的 SSH 配置，用于后续批量采集。</p>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">SSH 端口</label><input v-model.number="batchSshForm.ssh_port" type="number" class="form-input" placeholder="22"></div>
            <div class="form-group"><label class="form-label">SSH 用户</label><input v-model="batchSshForm.ssh_user" class="form-input" placeholder="root"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">SSH 密码</label><input v-model="batchSshForm.ssh_password" type="password" class="form-input" placeholder="输入密码或使用密钥"></div>
            <div class="form-group"><label class="form-label">SSH 密钥路径</label><input v-model="batchSshForm.ssh_key_path" class="form-input" placeholder="/root/.ssh/id_rsa"></div>
          </div>
          <div class="ssh-tips" style="background: rgba(231, 76, 60, 0.1); border-left-color: #e74c3c;">
            <p>⚠️ 密码将加密存储，密钥路径需要确保 CMDB 服务器有访问权限。</p>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showBatchSsh=false">取消</button>
          <button class="btn btn-primary" @click="batchSetSsh" :disabled="!batchSshForm.ssh_password && !batchSshForm.ssh_key_path">
            💾 保存配置
          </button>
        </div>
      </div>
    </div>

    <!-- 导入弹窗 -->
    <div class="modal-overlay" v-if="showImport" @click.self="showImport=false">
      <div class="modal modal-lg">
        <div class="modal-header"><h2 class="modal-title">导入主机</h2><button class="modal-close" @click="showImport=false">×</button></div>
        <div class="modal-body">
          <div class="import-tips"><strong>说明：</strong>支持 CSV 格式，必须包含 Hostname, IP Address 列</div>
          <input type="file" @change="importFile=$event.target.files[0]" accept=".csv" class="form-input" style="margin-bottom:16px">
          
          <div class="ssh-config-section" style="margin-top:0">
            <div class="section-header">
              <span>🔐 SSH 配置（可选，导入后直接批量采集）</span>
            </div>
            <div class="form-row">
              <div class="form-group"><label class="form-label">SSH 端口</label><input v-model.number="importSshForm.ssh_port" type="number" class="form-input" placeholder="22"></div>
              <div class="form-group"><label class="form-label">SSH 用户</label><input v-model="importSshForm.ssh_user" class="form-input" placeholder="root"></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label class="form-label">SSH 密码</label><input v-model="importSshForm.ssh_password" type="password" class="form-input" placeholder="输入密码或使用密钥"></div>
              <div class="form-group"><label class="form-label">SSH 密钥路径</label><input v-model="importSshForm.ssh_key_path" class="form-input" placeholder="/root/.ssh/id_rsa"></div>
            </div>
            <div class="form-row">
              <label class="checkbox-label">
                <input type="checkbox" v-model="importSshForm.save_credentials">
                <span>保存 SSH 凭证到数据库（方便后续批量采集）</span>
              </label>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showImport=false">取消</button>
          <button class="btn btn-primary" @click="importData" :disabled="!importFile">导入</button>
        </div>
      </div>
    </div>

    <!-- 添加网卡弹窗 -->
    <div class="modal-overlay" v-if="showAddNetwork" @click.self="showAddNetwork=false">
      <div class="modal">
        <div class="modal-header"><h2 class="modal-title">添加网卡</h2><button class="modal-close" @click="showAddNetwork=false">×</button></div>
        <div class="modal-body">
          <div class="form-row">
            <div class="form-group"><label class="form-label">设备名 *</label><input v-model="networkForm.device_name" class="form-input" placeholder="eth0"></div>
            <div class="form-group"><label class="form-label">MAC 地址</label><input v-model="networkForm.mac_address" class="form-input" placeholder="00:1a:2b:3c:4d:5e"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">IP 地址</label><input v-model="networkForm.ip_address" class="form-input"></div>
            <div class="form-group"><label class="form-label">子网掩码</label><input v-model="networkForm.netmask" class="form-input" placeholder="255.255.255.0"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">网关</label><input v-model="networkForm.gateway" class="form-input"></div>
            <div class="form-group"><label class="form-label">状态</label><select v-model="networkForm.status" class="form-input"><option value="up">up</option><option value="down">down</option></select></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">速度</label><input v-model="networkForm.speed" class="form-input" placeholder="1000Mbps"></div>
            <div class="form-group"><label class="form-label">MTU</label><input v-model.number="networkForm.mtu" type="number" class="form-input" value="1500"></div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showAddNetwork=false">取消</button>
          <button class="btn btn-primary" @click="saveNetwork">保存</button>
        </div>
      </div>
    </div>

    <!-- 添加磁盘弹窗 -->
    <div class="modal-overlay" v-if="showAddDisk" @click.self="showAddDisk=false">
      <div class="modal">
        <div class="modal-header"><h2 class="modal-title">添加磁盘挂载</h2><button class="modal-close" @click="showAddDisk=false">×</button></div>
        <div class="modal-body">
          <div class="form-row">
            <div class="form-group"><label class="form-label">设备名 *</label><input v-model="diskForm.device_name" class="form-input" placeholder="/dev/sda1"></div>
            <div class="form-group"><label class="form-label">挂载点</label><input v-model="diskForm.mount_point" class="form-input" placeholder="/data"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">磁盘类型</label><select v-model="diskForm.disk_type" class="form-input"><option value="hdd">HDD</option><option value="ssd">SSD</option><option value="nvme">NVMe</option></select></div>
            <div class="form-group"><label class="form-label">文件系统</label><input v-model="diskForm.fs_type" class="form-input" placeholder="ext4"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">总容量 (GB)</label><input v-model.number="diskForm.total_gb" type="number" step="0.1" class="form-input"></div>
            <div class="form-group"><label class="form-label">已用 (GB)</label><input v-model.number="diskForm.used_gb" type="number" step="0.1" class="form-input"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label class="form-label">使用率 (%)</label><input v-model.number="diskForm.usage_percent" type="number" step="0.1" class="form-input"></div>
            <div class="form-group"><label class="form-label">状态</label><select v-model="diskForm.status" class="form-input"><option value="normal">正常</option><option value="warning">警告</option><option value="full">已满</option></select></div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showAddDisk=false">取消</button>
          <button class="btn btn-primary" @click="saveDisk">保存</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { checkAuth, logout, authFetch } from './auth.js'

const darkMode = ref(localStorage.getItem('darkMode')==='true')
const view = ref('cards')
const search = ref('')
const filterStatus = ref('')
const filterEnvironment = ref('')
const currentPage = ref(1)
const totalPages = ref(1)
const total = ref(0)
const currentUser = ref(null)
const hosts = ref([])
const stats = ref({})
const selected = ref(new Set())
const showModal = ref(false)
const showDetailModal = ref(false)
const showBatch = ref(false)
const showImport = ref(false)
const showAddNetwork = ref(false)
const showAddDisk = ref(false)
const showSshModal = ref(false)
const showBatchSsh = ref(false)
const editingHost = ref(null)
const detailHost = ref(null)
const form = ref({})
const batchForm = ref({})
const batchSshForm = ref({})
const importFile = ref(null)
const importSshForm = ref({
  ssh_port: 22,
  ssh_user: 'root',
  ssh_password: '',
  ssh_key_path: '',
  save_credentials: false
})
const networks = ref([])
const disks = ref([])
const networkForm = ref({})
const diskForm = ref({})
const sshForm = ref({})
const testing = ref(false)
const collecting = ref(false)
const collectingHost = ref(null)
const batchCollecting = ref(false)
const checkingStatus = ref(false)
const checkingStatusHost = ref(null)
const autoRefreshEnabled = ref(false)
const autoRefreshInterval = ref(60) // 秒
const autoRefreshTimer = ref(null)
const lastAutoRefresh = ref(null)
const testResult = ref(null)

const statCards = computed(() => [
  {icon:'📊', label:'总主机数', value: stats.value.total||0},
  {icon:'✅', label:'运行中', value: stats.value.by_status?.online||0},
  {icon:'❌', label:'已离线', value: stats.value.by_status?.offline||0},
  {icon:'🔧', label:'维护中', value: stats.value.by_status?.maintenance||0}
])

const allSelected = computed(() => hosts.value.length>0 && hosts.value.every(h=>selected.value.has(h.id)))
const pageRange = computed(() => {
  const range = []
  const start = Math.max(1, currentPage.value-2)
  const end = Math.min(totalPages.value, start+4)
  for(let i=start; i<=end; i++) range.push(i)
  return range
})

function toggleTheme() {
  darkMode.value = !darkMode.value
  localStorage.setItem('darkMode', darkMode.value)
  document.body.classList.toggle('dark-mode', darkMode.value)
}

async function handleLogout() {
  if (!confirm('确定要退出登录吗？')) return
  await logout()
  window.location.href = '/login.html'
}

async function loadData() {
  const params = new URLSearchParams({page:currentPage.value, per_page:'20'})
  if(filterStatus.value) params.append('status', filterStatus.value)
  if(filterEnvironment.value) params.append('environment', filterEnvironment.value)
  if(search.value) params.append('search', search.value)
  const res = await authFetch(`/api/hosts?${params}`)
  if (!res) return
  const result = await res.json()
  if(result.success) {
    hosts.value = result.data
    currentPage.value = result.page
    totalPages.value = result.total_pages
    total.value = result.total
    selected.value.clear()
  }
}

async function loadStats() {
  const res = await authFetch('/api/stats')
  if (!res) return
  const result = await res.json()
  if(result.success) stats.value = result.data
}

async function loadHostDetails(host) {
  const netRes = await authFetch(`/api/hosts/${host.id}/networks`)
  const netResult = await netRes.json()
  if(netResult.success) networks.value = netResult.data
  
  const diskRes = await authFetch(`/api/hosts/${host.id}/disks`)
  const diskResult = await diskRes.json()
  if(diskResult.success) disks.value = diskResult.data
}

function changePage(d) { currentPage.value += d; loadData() }
function goToPage(p) { currentPage.value = p; loadData() }

function toggleSelect(id) {
  if(selected.value.has(id)) selected.value.delete(id)
  else selected.value.add(id)
}

function toggleSelectAll() {
  if(allSelected.value) hosts.value.forEach(h=>selected.value.delete(h.id))
  else hosts.value.forEach(h=>selected.value.add(h.id))
}

function getStatusText(s) { return {online:'运行中',offline:'已离线',maintenance:'维护中'}[s]||s }
function getEnvText(e) { return {production:'生产',staging:'预发布',development:'开发',test:'测试'}[e]||e }
function formatNum(n) { return n?Number(n).toFixed(1).replace(/\.0$/,''):'-' }
function formatDate(d) {
  if(!d) return '-'
  return d.replace(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}):\d{2}/, '$1 $2')
}

function showDetail(h) {
  detailHost.value = h
  showDetailModal.value = true
  loadHostDetails(h)
}

function editHost(h) {
  editingHost.value = h ? {...h} : null
  form.value = h ? {
    ...h,
    ssh_port: h.ssh_port || 22,
    ssh_user: h.ssh_user || 'root',
    ssh_password: h.ssh_password ? '[已保存]' : '',
    ssh_key_path: h.ssh_key_path || '',
    save_credentials: false
  } : {
    status: 'online',
    environment: 'production',
    cpu_cores: 2,
    memory_gb: 4,
    disk_gb: 100,
    ssh_port: 22,
    ssh_user: 'root',
    ssh_password: '',
    ssh_key_path: '',
    save_credentials: false
  }
  showModal.value = true
}

async function saveHost() {
  const data = {...form.value}
  if (data.ssh_password === '[已保存]') {
    delete data.ssh_password
  }
  const url = data.id ? `/api/hosts/${data.id}` : '/api/hosts'
  const res = await authFetch(url, {method:data.id?'PUT':'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)})
  const result = await res.json()
  if(result.success) { showToast('保存成功','success'); showModal.value=false; loadData(); loadStats() }
  else showToast(result.message,'error')
}

async function deleteHost(h) {
  if(!confirm(`确定删除 ${h.hostname}?`)) return
  const res = await authFetch(`/api/hosts/${h.id}`,{method:'DELETE'})
  const result = await res.json()
  if(result.success) { showToast('删除成功','success'); loadData(); loadStats() }
}

async function batchDelete() {
  if(!confirm(`确定删除选中的 ${selected.value.size} 台?`)) return
  const res = await authFetch('/api/hosts/batch-delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ids:Array.from(selected.value)})})
  const result = await res.json()
  if(result.success) { showToast(`删除${result.deleted}台`,'success'); selected.value.clear(); loadData(); loadStats() }
}

async function batchUpdate() {
  const data = {}
  if(batchForm.value.status) data.status = batchForm.value.status
  if(batchForm.value.environment) data.environment = batchForm.value.environment
  const res = await authFetch('/api/hosts/batch-update',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ids:Array.from(selected.value),...data})})
  const result = await res.json()
  if(result.success) { showToast(`更新${result.updated}台`,'success'); showBatch.value=false; loadData(); loadStats() }
}

// 批量设置 SSH 配置
async function batchSetSsh() {
  if (!batchSshForm.value.ssh_password && !batchSshForm.value.ssh_key_path) {
    showToast('❌ 请提供 SSH 密码或密钥路径', 'error')
    return
  }
  
  const data = {
    ids: Array.from(selected.value),
    ssh_port: batchSshForm.value.ssh_port || 22,
    ssh_user: batchSshForm.value.ssh_user || 'root',
    ssh_password: batchSshForm.value.ssh_password || '',
    ssh_key_path: batchSshForm.value.ssh_key_path || ''
  }
  
  const res = await authFetch('/api/hosts/batch-set-ssh', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(data)
  })
  const result = await res.json()
  if (result.success) {
    showToast('✅ ' + result.message, 'success')
    showBatchSsh.value = false
    loadData()
  } else {
    showToast('❌ ' + result.message, 'error')
  }
}

// 批量采集
async function batchCollect() {
  if (selected.value.size === 0) {
    showToast('❌ 请先选择主机', 'error')
    return
  }
  
  if (!confirm(`确定要对选中的 ${selected.value.size} 台主机进行批量采集吗？`)) {
    return
  }
  
  batchCollecting.value = true
  try {
    const res = await authFetch('/api/hosts/batch-collect', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ ids: Array.from(selected.value) })
    })
    const result = await res.json()
    
    if (result.success) {
      const details = result.results?.details || []
      const successCount = result.results?.success || 0
      const failedCount = result.results?.failed || 0
      
      let message = `✅ 批量采集完成：成功 ${successCount} 台，失败 ${failedCount} 台`
      
      // 显示失败的
      const failed = details.filter(d => !d.success)
      if (failed.length > 0) {
        message += '\n\n失败详情：\n' + failed.slice(0, 5).map(f => 
          `• ${f.hostname || f.id}: ${f.message}`
        ).join('\n')
        if (failed.length > 5) {
          message += `\n... 还有 ${failed.length - 5} 台失败`
        }
      }
      
      showToast(message, successCount > 0 ? 'success' : 'error')
      loadData()
      loadStats()
    } else {
      showToast('❌ ' + result.message, 'error')
    }
  } catch (e) {
    console.error('批量采集错误:', e)
    showToast('❌ 批量采集失败：' + e.message, 'error')
  } finally {
    batchCollecting.value = false
  }
}

function exportData() { window.open('/api/hosts/export','_blank') }

async function importData() {
  if(!importFile.value) return
  const fd = new FormData()
  fd.append('file', importFile.value)
  // 添加 SSH 配置参数
  if (importSshForm.value.save_credentials && (importSshForm.value.ssh_password || importSshForm.value.ssh_key_path)) {
    fd.append('ssh_port', importSshForm.value.ssh_port || 22)
    fd.append('ssh_user', importSshForm.value.ssh_user || 'root')
    if (importSshForm.value.ssh_password) fd.append('ssh_password', importSshForm.value.ssh_password)
    if (importSshForm.value.ssh_key_path) fd.append('ssh_key_path', importSshForm.value.ssh_key_path)
    fd.append('save_credentials', 'true')
  }
  const res = await authFetch('/api/hosts/import', {method:'POST', body:fd})
  const result = await res.json()
  if(result.success) { 
    showToast(`导入${result.imported}台`,'success')
    showImport.value = false
    importFile.value = null
    importSshForm.value = { ssh_port: 22, ssh_user: 'root', ssh_password: '', ssh_key_path: '', save_credentials: false }
    loadData()
    loadStats()
  } else {
    showToast(result.message || '导入失败', 'error')
  }
}

// 快速采集（卡片上的按钮）
async function quickCollect(host) {
  collectingHost.value = host.id
  try {
    // 先检查是否有 SSH 配置
    if (!host.ssh_user && !host.ssh_password && !host.ssh_key_path) {
      // 没有 SSH 配置，打开配置弹窗
      sshForm.value = {
        ssh_port: host.ssh_port || 22,
        ssh_user: 'root',
        ssh_password: '',
        ssh_key_path: '',
        save_credentials: false
      }
      detailHost.value = host
      showSshModal.value = true
      // 重置 collectingHost，因为用户需要在弹窗中操作
      collectingHost.value = null
      return
    }
    
    // 有 SSH 配置，直接采集
    await doCollect(host.id)
  } catch (e) {
    console.error('采集错误:', e)
    showToast('❌ 采集失败：' + e.message, 'error')
  } finally {
    collectingHost.value = null
  }
}

// 立即采集（详情页按钮）
async function collectNow() {
  if (!detailHost.value) return
  collecting.value = true
  try {
    // 检查是否有 SSH 配置
    if (!detailHost.value.ssh_user && !detailHost.value.ssh_password && !detailHost.value.ssh_key_path) {
      // 没有 SSH 配置，打开配置弹窗
      sshForm.value = {
        ssh_port: detailHost.value.ssh_port || 22,
        ssh_user: 'root',
        ssh_password: '',
        ssh_key_path: '',
        save_credentials: false
      }
      showSshModal.value = true
      return
    }
    await doCollect(detailHost.value.id)
  } catch (e) {
    console.error('采集错误:', e)
    showToast('❌ 采集失败：' + e.message, 'error')
  } finally {
    collecting.value = false
  }
}

// 检测单台主机状态（卡片列表）
async function checkHostStatus(host) {
  checkingStatusHost.value = host.id
  try {
    const res = await authFetch(`/api/hosts/${host.id}/check-status`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ method: 'auto', update_db: true })
    })
    const result = await res.json()
    
    if (result.success) {
      const data = result.data
      const statusText = data.status === 'online' ? '✅ 在线' : '❌ 离线'
      showToast(`${host.hostname}: ${statusText} (${data.message})`, result.success ? 'success' : 'error')
      
      // 更新列表中的主机状态
      const idx = hosts.value.findIndex(h => h.id === host.id)
      if (idx !== -1) {
        hosts.value[idx].status = data.status
        hosts.value[idx].last_collected_at = data.checked_at
      }
      
      // 如果在详情页，也更新详情
      if (detailHost.value && detailHost.value.id === host.id) {
        detailHost.value.status = data.status
      }
      
      // 刷新统计
      loadStats()
    } else {
      showToast('❌ ' + result.message, 'error')
    }
  } catch (e) {
    console.error('状态检测错误:', e)
    showToast('❌ 检测失败：' + e.message, 'error')
  } finally {
    checkingStatusHost.value = null
  }
}

// 检测详情页主机状态
async function checkDetailHostStatus() {
  if (!detailHost.value) return
  checkingStatus.value = true
  try {
    const res = await authFetch(`/api/hosts/${detailHost.value.id}/check-status`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ method: 'auto', update_db: true })
    })
    const result = await res.json()
    
    if (result.success) {
      const data = result.data
      const statusText = data.status === 'online' ? '✅ 在线' : '❌ 离线'
      showToast(`${detailHost.value.hostname}: ${statusText} (${data.message})`, 'success')
      
      // 更新详情页显示
      detailHost.value.status = data.status
      detailHost.value.last_collected_at = data.checked_at
      
      // 刷新列表
      loadData()
      loadStats()
    } else {
      showToast('❌ ' + result.message, 'error')
    }
  } catch (e) {
    console.error('状态检测错误:', e)
    showToast('❌ 检测失败：' + e.message, 'error')
  } finally {
    checkingStatus.value = false
  }
}

// 批量检测主机状态
async function batchCheckStatus() {
  if (selected.value.size === 0) {
    showToast('❌ 请先选择主机', 'error')
    return
  }
  
  if (!confirm(`确定要检测选中的 ${selected.value.size} 台主机的状态吗？`)) {
    return
  }
  
  checkingStatus.value = true
  try {
    const res = await authFetch('/api/hosts/batch-check-status', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ ids: Array.from(selected.value), method: 'auto', update_db: true })
    })
    const result = await res.json()
    
    if (result.success) {
      const results = result.results
      showToast(`✅ 检测完成：在线 ${results.online} 台，离线 ${results.offline} 台`, 'success')
      loadData()
      loadStats()
    } else {
      showToast('❌ ' + result.message, 'error')
    }
  } catch (e) {
    console.error('批量检测错误:', e)
    showToast('❌ 批量检测失败：' + e.message, 'error')
  } finally {
    checkingStatus.value = false
  }
}

// 切换自动刷新
function toggleAutoRefresh() {
  if (autoRefreshEnabled.value) {
    startAutoRefresh()
  } else {
    stopAutoRefresh()
  }
  // 保存设置
  localStorage.setItem('cmdb_auto_refresh', JSON.stringify({
    enabled: autoRefreshEnabled.value,
    interval: parseInt(autoRefreshInterval.value)
  }))
}

// 启动自动刷新
function startAutoRefresh() {
  stopAutoRefresh() // 先停止之前的定时器
  
  const interval = parseInt(autoRefreshInterval.value) * 1000
  console.log(`[自动刷新] 启动，间隔：${interval}ms`)
  
  // 立即执行一次
  autoCheckAllStatus()
  
  // 设置定时器
  autoRefreshTimer.value = setInterval(() => {
    autoCheckAllStatus()
  }, interval)
}

// 停止自动刷新
function stopAutoRefresh() {
  if (autoRefreshTimer.value) {
    clearInterval(autoRefreshTimer.value)
    autoRefreshTimer.value = null
    console.log('[自动刷新] 已停止')
  }
}

// 自动检测所有主机状态
async function autoCheckAllStatus() {
  if (checkingStatus.value) {
    console.log('[自动刷新] 上次检测未完成，跳过')
    return
  }
  
  console.log('[自动刷新] 开始检测所有主机状态')
  checkingStatus.value = true
  
  try {
    // 获取所有主机（不分页）
    const res = await authFetch('/api/hosts?per_page=1000')
    if (!res) return
    const result = await res.json()
    
    if (!result.success) return
    
    const allHosts = result.data || []
    if (allHosts.length === 0) return
    
    // 批量检测
    const batchRes = await authFetch('/api/hosts/batch-check-status', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ 
        ids: allHosts.map(h => h.id), 
        method: 'auto', 
        update_db: true 
      })
    })
    
    const batchResult = await batchRes.json()
    
    if (batchResult.success) {
      const now = new Date()
      lastAutoRefresh.value = now.toLocaleTimeString('zh-CN', {hour: '2-digit', minute:'2-digit'})
      
      // 静默更新，不显示 toast（避免频繁打扰）
      console.log(`[自动刷新] 完成：在线 ${batchResult.results.online} 台，离线 ${batchResult.results.offline} 台`)
      
      // 更新列表和统计
      loadData()
      loadStats()
    }
  } catch (e) {
    console.error('[自动刷新] 错误:', e)
  } finally {
    checkingStatus.value = false
  }
}

// 页面卸载时停止自动刷新
function cleanupAutoRefresh() {
  stopAutoRefresh()
}

// 执行采集
async function doCollect(hostId) {
  console.log('[采集] 开始采集主机 ID:', hostId)
  try {
    const res = await authFetch(`/api/hosts/${hostId}/collect`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({})
    })
    
    console.log('[采集] 响应状态:', res?.status)
    
    // 检查网络请求是否成功
    if (!res) {
      console.error('[采集] 响应为空')
      showToast('❌ 网络请求失败，请检查连接', 'error')
      return
    }
    
    const result = await res.json()
    console.log('[采集] 响应数据:', result)
    
    if (result.success) {
      showToast('✅ ' + result.message, 'success')
      loadData()
      if (detailHost.value?.id === hostId) {
        loadHostDetails(detailHost.value)
        // 更新详情中的采集时间
        const hostRes = await authFetch(`/api/hosts/${hostId}`)
        const hostResult = await hostRes.json()
        if (hostResult.success) {
          detailHost.value = hostResult.data
        }
      }
    } else {
      const errorMsg = '❌ ' + (result.message || '采集失败，请检查 SSH 配置')
      console.error('[采集] 失败:', errorMsg)
      showToast(errorMsg, 'error')
      // 备用方案：如果 toast 不显示，使用 alert
      setTimeout(() => {
        if (!document.querySelector('.toast')) {
          alert(errorMsg)
        }
      }, 500)
    }
  } catch (e) {
    console.error('[采集] 异常:', e)
    const errorMsg = '❌ 采集失败：' + e.message
    showToast(errorMsg, 'error')
    setTimeout(() => {
      if (!document.querySelector('.toast')) {
        alert(errorMsg)
      }
    }, 500)
  }
}

// 测试 SSH 连接
async function testSshConnection() {
  if (!detailHost.value?.id) return
  testing.value = true
  testResult.value = null
  try {
    const data = {
      ssh_port: sshForm.value.ssh_port || 22,
      ssh_user: sshForm.value.ssh_user || 'root',
      ssh_password: sshForm.value.ssh_password,
      ssh_key_path: sshForm.value.ssh_key_path
    }
    const res = await authFetch(`/api/hosts/${detailHost.value.id}/test-connection`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(data)
    })
    const result = await res.json()
    testResult.value = {
      success: result.success,
      message: result.message
    }
    if (result.success) {
      showToast('✅ ' + result.message, 'success')
    } else {
      showToast('❌ ' + result.message, 'error')
    }
  } catch (e) {
    testResult.value = {
      success: false,
      message: '测试失败：' + e.message
    }
    showToast('测试失败：' + e.message, 'error')
  } finally {
    testing.value = false
  }
}

// 保存 SSH 配置并采集
async function saveSshAndCollect() {
  if (!detailHost.value?.id) return
  
  // 先保存配置
  try {
    const data = {
      ssh_port: sshForm.value.ssh_port || 22,
      ssh_user: sshForm.value.ssh_user || 'root',
      ssh_key_path: sshForm.value.ssh_key_path,
      save_credentials: sshForm.value.save_credentials
    }
    if (sshForm.value.ssh_password) {
      data.ssh_password = sshForm.value.ssh_password
    }
    
    const res = await authFetch(`/api/hosts/${detailHost.value.id}`, {
      method: 'PUT',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(data)
    })
    
    if (!res) {
      showToast('❌ 网络请求失败', 'error')
      return
    }
    
    const result = await res.json()
    if (!result.success) {
      showToast('❌ ' + result.message, 'error')
      return
    }
    
    // 保存成功后立即采集
    showSshModal.value = false
    collecting.value = true
    
    try {
      const collectRes = await authFetch(`/api/hosts/${detailHost.value.id}/collect`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({})
      })
      
      if (!collectRes) {
        showToast('❌ 采集请求失败', 'error')
        return
      }
      
      const collectResult = await collectRes.json()
      if (collectResult.success) {
        showToast('✅ ' + collectResult.message, 'success')
        loadData()
        // 更新详情
        const hostRes = await authFetch(`/api/hosts/${detailHost.value.id}`)
        const hostResult = await hostRes.json()
        if (hostResult.success) {
          detailHost.value = hostResult.data
          loadHostDetails(detailHost.value)
        }
      } else {
        showToast('❌ ' + (collectResult.message || '采集失败，请检查 SSH 配置'), 'error')
      }
    } catch (e) {
      console.error('采集错误:', e)
      showToast('❌ 采集失败：' + e.message, 'error')
    }
  } catch (e) {
    console.error('保存配置错误:', e)
    showToast('❌ 操作失败：' + e.message, 'error')
  } finally {
    collecting.value = false
  }
}

// 保存 SSH 配置
async function saveSshConfig() {
  if (!detailHost.value?.id) return
  try {
    const data = {
      ssh_port: sshForm.value.ssh_port || 22,
      ssh_user: sshForm.value.ssh_user || 'root',
      ssh_key_path: sshForm.value.ssh_key_path,
      save_credentials: sshForm.value.save_credentials
    }
    // 如果输入了密码，加入密码
    if (sshForm.value.ssh_password) {
      data.ssh_password = sshForm.value.ssh_password
    }
    const res = await authFetch(`/api/hosts/${detailHost.value.id}`, {
      method: 'PUT',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(data)
    })
    const result = await res.json()
    if (result.success) {
      showToast('✅ SSH 配置已保存', 'success')
      showSshModal.value = false
      loadData()
      // 更新详情中的主机信息
      const hostRes = await authFetch(`/api/hosts/${detailHost.value.id}`)
      const hostResult = await hostRes.json()
      if (hostResult.success) {
        detailHost.value = hostResult.data
      }
    } else {
      showToast(result.message, 'error')
    }
  } catch (e) {
    showToast('保存失败：' + e.message, 'error')
  }
}

// 网卡操作
async function saveNetwork() {
  const url = networkForm.value.id ? `/api/networks/${networkForm.value.id}` : `/api/hosts/${detailHost.value.id}/networks`
  const method = networkForm.value.id ? 'PUT' : 'POST'
  const res = await authFetch(url, {method, headers:{'Content-Type':'application/json'}, body:JSON.stringify(networkForm.value)})
  const result = await res.json()
  if(result.success) { showToast('保存成功','success'); showAddNetwork.value=false; loadHostDetails(detailHost.value) }
  else showToast(result.message,'error')
}

function editNetwork(net) {
  networkForm.value = {...net}
  showAddNetwork.value = true
}

async function deleteNetwork(net) {
  if(!confirm(`确定删除网卡 ${net.device_name}?`)) return
  const res = await authFetch(`/api/networks/${net.id}`,{method:'DELETE'})
  const result = await res.json()
  if(result.success) { showToast('删除成功','success'); loadHostDetails(detailHost.value) }
}

// 磁盘操作
async function saveDisk() {
  const data = {...diskForm.value}
  if(data.total_gb && data.used_gb) {
    data.free_gb = (data.total_gb - data.used_gb).toFixed(2)
    data.usage_percent = ((data.used_gb / data.total_gb) * 100).toFixed(2)
  }
  const url = diskForm.value.id ? `/api/disks/${diskForm.value.id}` : `/api/hosts/${detailHost.value.id}/disks`
  const method = diskForm.value.id ? 'PUT' : 'POST'
  const res = await authFetch(url, {method, headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)})
  const result = await res.json()
  if(result.success) { showToast('保存成功','success'); showAddDisk.value=false; loadHostDetails(detailHost.value) }
  else showToast(result.message,'error')
}

function editDisk(disk) {
  diskForm.value = {...disk}
  showAddDisk.value = true
}

async function deleteDisk(disk) {
  if(!confirm(`确定删除磁盘 ${disk.device_name}?`)) return
  const res = await authFetch(`/api/disks/${disk.id}`,{method:'DELETE'})
  const result = await res.json()
  if(result.success) { showToast('删除成功','success'); loadHostDetails(detailHost.value) }
}

function showToast(msg,type='info') {
  console.log('[Toast]', type, msg)
  // 创建 toast 元素
  const t = document.createElement('div')
  t.className = `toast ${type}`
  t.textContent = msg
  t.style.cssText = `
    position: fixed;
    top: 80px;
    left: 50%;
    transform: translateX(-50%);
    padding: 14px 28px;
    border-radius: 10px;
    color: white;
    font-size: 14px;
    font-weight: 600;
    z-index: 9999;
    box-shadow: 0 8px 24px rgba(0,0,0,0.3);
    animation: slideDown 0.3s ease-out;
    max-width: 90%;
    text-align: center;
    background: ${type === 'success' ? 'linear-gradient(135deg, #2ecc71, #27ae60)' : type === 'error' ? 'linear-gradient(135deg, #e74c3c, #c0392b)' : 'linear-gradient(135deg, #3498db, #2980b9)'};
  `
  document.body.appendChild(t)
  console.log('[Toast] 元素已添加:', t)
  setTimeout(() => {
    console.log('[Toast] 移除元素')
    t.remove()
  }, 3000)
}

onMounted(async () => {
  if(darkMode.value) document.body.classList.add('dark-mode')
  // 检查登录状态
  currentUser.value = await checkAuth()
  if (!currentUser.value) {
    // 未登录，跳转到登录页
    window.location.href = '/login.html'
    return
  }
  
  // 恢复自动刷新设置
  const savedAutoRefresh = localStorage.getItem('cmdb_auto_refresh')
  if (savedAutoRefresh) {
    const config = JSON.parse(savedAutoRefresh)
    autoRefreshEnabled.value = config.enabled || false
    autoRefreshInterval.value = config.interval || 60
    if (autoRefreshEnabled.value) {
      startAutoRefresh()
    }
  }
  
  loadData(); loadStats()
})

onUnmounted(() => {
  cleanupAutoRefresh()
})
</script>

<style scoped>
.app { min-height:100vh; background:var(--bg-secondary); }
.main-container { max-width:1440px; margin:0 auto; padding:24px; }
.navbar { background:linear-gradient(135deg,var(--primary),var(--primary-hover)); color:white; box-shadow:var(--shadow-md); position:sticky; top:0; z-index:100; }
.nav-container { max-width:1440px; margin:0 auto; padding:0 24px; height:64px; display:flex; align-items:center; justify-content:space-between; }
.nav-brand { display:flex; align-items:center; gap:12px; }
.brand-logo { width:40px; height:40px; background:rgba(255,255,255,0.2); border-radius:10px; display:flex; align-items:center; justify-content:center; font-size:20px; }
.brand-title { font-size:20px; font-weight:700; }
.brand-subtitle { font-size:11px; opacity:0.85; }
.nav-right { display:flex; align-items:center; gap:16px; }
.btn-icon { width:36px; height:36px; border:none; background:rgba(255,255,255,0.15); border-radius:8px; cursor:pointer; font-size:18px; }
.user-info { display:flex; align-items:center; gap:12px; background:rgba(255,255,255,0.1); padding:6px 12px; border-radius:8px; }
.user-name { color:white; font-size:14px; font-weight:500; }
.btn-logout { padding:6px 12px; background:rgba(255,255,255,0.2); color:white; border:1px solid rgba(255,255,255,0.3); border-radius:6px; cursor:pointer; font-size:13px; transition:all 0.2s; }
.btn-logout:hover { background:rgba(255,255,255,0.3); }
.stats-section { display:grid; grid-template-columns:repeat(4,1fr); gap:20px; margin-bottom:24px; }
.stat-card { background:var(--bg-primary); border-radius:12px; padding:24px; display:flex; align-items:center; gap:16px; box-shadow:var(--shadow); border:1px solid var(--border); }
.stat-icon { font-size:32px; width:56px; height:56px; display:flex; align-items:center; justify-content:center; border-radius:12px; background:var(--primary-light); }
.stat-content { flex:1; }
.stat-value { font-size:32px; font-weight:700; color:var(--text-primary); }
.stat-label { font-size:13px; color:var(--text-secondary); margin-top:4px; }
.toolbar { background:var(--bg-primary); border-radius:12px; padding:16px 20px; display:flex; justify-content:space-between; align-items:center; margin-bottom:20px; box-shadow:var(--shadow); border:1px solid var(--border); flex-wrap:wrap; gap:16px; }
.toolbar-left, .toolbar-right { display:flex; gap:10px; align-items:center; flex-wrap:wrap; }
.search-box { display:flex; gap:8px; }
.search-box input { padding:8px 14px; background:var(--bg-tertiary); border:1px solid var(--border); border-radius:8px; font-size:14px; width:280px; color:var(--text-primary); }
.btn-search { padding:8px 16px; background:var(--primary); color:white; border:none; border-radius:6px; font-size:13px; cursor:pointer; }
select { padding:8px 14px; background:var(--bg-tertiary); border:1px solid var(--border); border-radius:8px; font-size:14px; color:var(--text-primary); cursor:pointer; }
.view-switch { display:flex; border:1px solid var(--border); border-radius:8px; overflow:hidden; }
.view-btn { width:38px; height:38px; border:none; background:var(--bg-tertiary); cursor:pointer; font-size:18px; }
.view-btn.active { background:var(--primary); color:white; }
.bulk-bar { background:linear-gradient(135deg,var(--primary-light),var(--primary-light)); border:1px solid var(--primary); border-radius:10px; padding:12px 20px; margin-bottom:20px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; }
.bulk-bar strong { color:var(--primary); font-size:16px; }
.bulk-actions { display:flex; gap:8px; flex-wrap:wrap; }
.host-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(360px,1fr)); gap:20px; margin-bottom:24px; }
.host-card { background:var(--bg-primary); border-radius:12px; border:2px solid var(--border); padding:20px; transition:all 0.3s; position:relative; }
.host-card:hover { border-color:var(--primary); box-shadow:var(--shadow-lg); transform:translateY(-2px); }
.host-card.selected { border-color:var(--primary); box-shadow:0 0 0 4px var(--primary-light); }
.card-checkbox { position:absolute; top:16px; left:16px; }
.card-header { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:16px; padding-left:28px; }
.card-hostname { font-size:16px; font-weight:600; color:var(--text-primary); cursor:pointer; }
.card-hostname:hover { color:var(--primary); }
.card-id { font-size:12px; color:var(--text-tertiary); margin-top:2px; }
.card-ip { font-family:monospace; background:var(--bg-tertiary); padding:8px 12px; border-radius:8px; font-size:13px; margin-bottom:16px; display:inline-block; border:1px solid var(--border); }
.card-specs { display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin-bottom:16px; }
.spec-item { text-align:center; padding:12px; background:var(--bg-tertiary); border-radius:10px; border:1px solid var(--border); }
.spec-value { font-size:18px; font-weight:700; color:var(--primary); }
.spec-label { font-size:11px; color:var(--text-secondary); margin-top:4px; text-transform:uppercase; }
.card-meta { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:16px; }
.collect-status { display:flex; align-items:center; gap:8px; padding:8px 12px; background:var(--bg-tertiary); border-radius:8px; margin-bottom:16px; font-size:13px; }
.status-dot { font-size:12px; }
.status-text { color:var(--text-secondary); }
.card-actions { display:flex; gap:8px; padding-top:16px; border-top:1px solid var(--border); }
.card-actions .btn { flex:1; justify-content:center; }
.table-container { background:var(--bg-primary); border-radius:12px; border:1px solid var(--border); overflow:hidden; margin-bottom:24px; box-shadow:var(--shadow); }
.data-table { width:100%; border-collapse:collapse; }
.data-table thead { background:var(--bg-tertiary); border-bottom:2px solid var(--border); }
.data-table th { padding:14px 16px; text-align:left; font-size:13px; font-weight:600; color:var(--text-secondary); text-transform:uppercase; }
.data-table td { padding:16px; border-bottom:1px solid var(--border); font-size:14px; }
.data-table tbody tr:hover { background:var(--bg-tertiary); }
.data-table tbody tr.selected { background:var(--primary-light); }
.table-hostname { font-weight:600; color:var(--primary); cursor:pointer; }
.table-ip { font-family:monospace; font-size:13px; }
.table-collected { color:var(--success); font-size:13px; }
.table-not-collected { color:var(--text-tertiary); font-size:13px; }
.pagination { background:var(--bg-primary); border-radius:12px; padding:16px 24px; display:flex; justify-content:space-between; align-items:center; border:1px solid var(--border); box-shadow:var(--shadow); margin-top:20px; }
.pagination-info { font-size:14px; color:var(--text-secondary); }
.pagination-controls { display:flex; align-items:center; gap:12px; }
.btn-page { display:flex; align-items:center; gap:6px; padding:8px 14px; background:var(--bg-tertiary); border:1px solid var(--border); border-radius:8px; font-size:13px; cursor:pointer; }
.btn-page:hover:not(:disabled) { background:var(--primary); color:white; border-color:var(--primary); }
.btn-page:disabled { opacity:0.5; cursor:not-allowed; }
.page-numbers { display:flex; gap:6px; }
.page-btn { min-width:36px; height:36px; display:flex; align-items:center; justify-content:center; background:var(--bg-tertiary); border:1px solid var(--border); border-radius:8px; font-size:14px; cursor:pointer; }
.page-btn.active { background:var(--primary); color:white; border-color:var(--primary); }
.section-title { font-size:16px; font-weight:600; color:var(--text-primary); margin:24px 0 16px; padding-bottom:8px; border-bottom:2px solid var(--border); display:flex; justify-content:space-between; align-items:center; }
.detail-grid { display:grid; grid-template-columns:repeat(2,1fr); gap:16px; margin-bottom:24px; }
.detail-item { padding:14px; background:var(--bg-tertiary); border-radius:10px; border:1px solid var(--border); }
.detail-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; }
.detail-actions { display:flex; gap:8px; }
.btn-icon-sm { width:28px; height:28px; border:none; background:var(--bg-tertiary); border-radius:6px; cursor:pointer; font-size:14px; }
.btn-icon-sm:hover { background:var(--primary); }
.detail-row { display:flex; justify-content:space-between; padding:6px 0; font-size:13px; border-bottom:1px solid var(--border); }
.detail-row:last-child { border-bottom:none; }
.detail-row .detail-label { color:var(--text-secondary); }
.status-text { font-weight:600; }
.status-text.up, .status-text.normal { color:var(--success); }
.status-text.down { color:var(--danger); }
.status-text.warning { color:var(--warning); }
.network-card { background:var(--bg-tertiary); }
.disk-list { display:grid; gap:16px; }
.disk-card { padding:16px; background:var(--bg-tertiary); border-radius:10px; border:1px solid var(--border); }
.disk-header { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:12px; }
.disk-device { font-weight:600; color:var(--text-primary); font-size:15px; }
.disk-mount { font-size:13px; color:var(--text-secondary); margin-top:4px; }
.disk-info { display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin-bottom:12px; }
.disk-stat { text-align:center; padding:8px; background:var(--bg-primary); border-radius:6px; }
.disk-stat .label { font-size:11px; color:var(--text-secondary); display:block; }
.disk-stat .value { font-size:13px; font-weight:600; color:var(--text-primary); }
.disk-usage { margin-top:12px; }
.usage-bar { height:8px; background:var(--gray-200); border-radius:4px; overflow:hidden; margin-bottom:8px; }
.usage-fill { height:100%; background:linear-gradient(90deg,var(--primary),var(--primary-hover)); transition:width 0.3s; }
.usage-text { display:flex; justify-content:space-between; font-size:12px; color:var(--text-secondary); }
.empty-tip { text-align:center; padding:40px 20px; color:var(--text-tertiary); font-size:14px; }

/* SSH 配置区域 */
.ssh-config-section { margin-top:20px; padding:16px; background:var(--bg-tertiary); border-radius:10px; border:1px solid var(--border); }
.section-header { font-size:14px; font-weight:600; color:var(--text-primary); margin-bottom:16px; display:flex; align-items:center; gap:8px; }
.checkbox-label { display:flex; align-items:center; gap:8px; font-size:13px; color:var(--text-secondary); cursor:pointer; }
.checkbox-label input { width:16px; height:16px; cursor:pointer; }

/* 采集操作栏 */
.collect-action-bar { display:flex; justify-content:space-between; align-items:center; padding:16px; background:linear-gradient(135deg,var(--primary-light),var(--primary-light)); border:1px solid var(--primary); border-radius:10px; margin-bottom:24px; }
.collect-info { display:flex; flex-direction:column; gap:4px; }
.collect-label { font-size:14px; font-weight:600; color:var(--text-primary); }
.collect-time { font-size:13px; color:var(--success); }
.collect-time-not { font-size:13px; color:var(--text-tertiary); }
.collect-buttons { display:flex; gap:10px; }

/* SSH 配置弹窗提示 */
.ssh-tips { background:var(--bg-tertiary); padding:12px; border-radius:8px; margin-bottom:16px; font-size:13px; color:var(--text-secondary); border-left:3px solid var(--primary); }
.ssh-tips p { margin:0; }

/* 测试结果显示 */
.test-result { display:flex; align-items:center; gap:12px; padding:14px; border-radius:8px; margin-bottom:16px; border:2px solid; }
.test-result.success { background:rgba(46, 204, 113, 0.1); border-color:var(--success); }
.test-result.error { background:rgba(231, 76, 60, 0.1); border-color:var(--danger); }
.result-icon { font-size:28px; width:40px; height:40px; display:flex; align-items:center; justify-content:center; border-radius:50%; background:rgba(255,255,255,0.5); }
.result-message { flex:1; }
.result-title { font-size:14px; font-weight:600; margin-bottom:4px; }
.result-detail { font-size:13px; color:var(--text-secondary); }

/* 按钮样式 */
.btn-success { background:var(--success); color:white; border:none; }
.btn-success:hover:not(:disabled) { background:#2d7a3e; }
.btn-success:disabled { opacity:0.6; cursor:not-allowed; }

/* Toast 提示样式 */
.toast {
  position: fixed;
  top: 80px;
  left: 50%;
  transform: translateX(-50%);
  padding: 14px 28px;
  border-radius: 10px;
  color: white;
  font-size: 14px;
  font-weight: 600;
  z-index: 9999;
  box-shadow: 0 8px 24px rgba(0,0,0,0.3);
  animation: slideDown 0.3s ease-out;
  max-width: 90%;
  text-align: center;
}
.toast.success { background: linear-gradient(135deg, #2ecc71, #27ae60); }
.toast.error { background: linear-gradient(135deg, #e74c3c, #c0392b); }
.toast.info { background: linear-gradient(135deg, #3498db, #2980b9); }
@keyframes slideDown {
  from { opacity: 0; transform: translateX(-50%) translateY(-20px); }
  to { opacity: 1; transform: translateX(-50%) translateY(0); }
}
</style>
