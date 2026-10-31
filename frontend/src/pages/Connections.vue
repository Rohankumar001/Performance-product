<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'
import {
  Server,
  GitBranch,
  Folder,
  CheckCircle,
  AlertTriangle,
  XCircle,
  Play,
  Save,
  Trash2,
  RefreshCw,
  ShieldCheck,
  Zap,
  Globe
} from 'lucide-vue-next'

const connections = ref([])
const isLoading = ref(false)
const isTesting = ref(false)
const testResult = ref(null)
const saveMessage = ref('')
const errorMessage = ref('')

const form = ref({
  connection_name: 'Local Bench (pp.localhost)',
  mode: 'Local', // 'Local' | 'Remote + Git' | 'Remote Only'
  environment_type: 'Local', // 'Local' | 'Development' | 'Staging' | 'Pre-Production' | 'Production'
  confirmed_test_site: true,
  site_url: window.location.origin.includes('localhost') ? window.location.origin : 'http://pp.localhost:8004',
  site_name: 'pp.localhost',
  api_key: '1449495e8b946cc',
  api_secret: '225cfe749bb6677',
  verify_ssl: true,
  local_bench_path: '/home/kesav/perfproof-bench',
  git_repo_url: '',
  git_branch: 'main',
  git_token: '',
})

async function fetchConnections() {
  isLoading.value = true
  try {
    const list = await api.listConnections()
    connections.value = list || []
  } catch (e) {
    console.warn('Failed to load connections', e)
  } finally {
    isLoading.value = false
  }
}

function selectMode(m) {
  form.value.mode = m
  testResult.value = null
  errorMessage.value = ''
}

function selectConnection(c) {
  form.value = {
    connection_name: c.connection_name,
    mode: c.mode || 'Local',
    environment_type: c.environment_type || 'Local',
    confirmed_test_site: Boolean(c.confirmed_test_site),
    site_url: c.site_url || '',
    site_name: c.site_name || '',
    api_key: c.api_key || '',
    api_secret: '••••••••',
    verify_ssl: c.verify_ssl !== 0,
    local_bench_path: c.local_bench_path || '/home/kesav/perfproof-bench',
    git_repo_url: c.git_repo_url || '',
    git_branch: c.git_branch || 'main',
    git_token: c.git_token ? '••••••••' : '',
  }
  testResult.value = null
  saveMessage.value = ''
  errorMessage.value = ''
}

async function useLocalDefaults() {
  try {
    const keys = await api.ensureLocalAdminKeys()
    form.value.connection_name = 'Local Bench (pp.localhost)'
    form.value.mode = 'Local'
    form.value.environment_type = 'Local'
    form.value.confirmed_test_site = true
    form.value.site_url = 'http://pp.localhost:8004'
    form.value.site_name = 'pp.localhost'
    form.value.local_bench_path = '/home/kesav/perfproof-bench'
    if (keys && keys.api_key) {
      form.value.api_key = keys.api_key
      form.value.api_secret = keys.api_secret
    }
  } catch (e) {
    console.warn('Failed to auto-populate local keys', e)
  }
}

async function handleTestConnection() {
  isTesting.value = true
  errorMessage.value = ''
  testResult.value = null
  saveMessage.value = ''

  try {
    const payload = { ...form.value }
    const res = await api.testConnectionLive(payload)
    testResult.value = res
    if (res.status === 'Failed' || res.status === 'Blocked') {
      errorMessage.value = res.error || 'Connection failed.'
    }
  } catch (e) {
    errorMessage.value = e.message || 'Error executing connection test.'
  } finally {
    isTesting.value = false
  }
}

async function handleSaveConnection() {
  saveMessage.value = ''
  errorMessage.value = ''
  try {
    const payload = { ...form.value }
    await api.saveConnection(payload)
    saveMessage.value = `Connection "${form.value.connection_name}" saved successfully!`
    await fetchConnections()
    setTimeout(() => {
      saveMessage.value = ''
    }, 4000)
  } catch (e) {
    errorMessage.value = e.message || 'Failed to save connection.'
  }
}

async function handleDeleteConnection(name) {
  if (!confirm(`Delete connection "${name}"?`)) return
  try {
    await api.deleteConnection(name)
    await fetchConnections()
  } catch (e) {
    errorMessage.value = e.message || 'Failed to delete connection.'
  }
}

onMounted(() => {
  fetchConnections()
})
</script>

<template>
  <div class="connections-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">Connection & Source Setup Wizard</h1>
        <p class="page-desc">Connect target Frappe/ERPNext systems via Local Bench or Git Repository for automatic discovery and testing</p>
      </div>
      <div class="header-actions">
        <button class="btn btn-secondary" @click="useLocalDefaults">
          <Zap :size="15" /> Use Local Bench Default
        </button>
      </div>
    </div>

    <!-- Main Grid -->
    <div class="wizard-grid">
      <!-- Left Column: Setup Wizard Form -->
      <div class="card wizard-form-card">
        <div class="card-header-wizard">
          <h2 class="section-title">Configure Target Connection</h2>
          <div class="mode-pills">
            <button
              class="mode-pill"
              :class="{ active: form.mode === 'Local' }"
              @click="selectMode('Local')"
            >
              <Folder :size="14" /> Option 2: Local Connection
            </button>
            <button
              class="mode-pill"
              :class="{ active: form.mode === 'Remote + Git' }"
              @click="selectMode('Remote + Git')"
            >
              <GitBranch :size="14" /> Option 1: Git Repository
            </button>
          </div>
        </div>

        <form @submit.prevent="handleTestConnection" class="form-body">
          <div class="form-row">
            <div class="form-group">
              <label>Connection Name *</label>
              <input v-model="form.connection_name" type="text" class="input" placeholder="e.g. Acme ERP Staging" required />
            </div>
            <div class="form-group">
              <label>Environment *</label>
              <select v-model="form.environment_type" class="input" required>
                <option value="Local">Local</option>
                <option value="Development">Development</option>
                <option value="Staging">Staging</option>
                <option value="Pre-Production">Pre-Production</option>
                <option value="Production">Production (Safe guarded)</option>
              </select>
            </div>
          </div>

          <div class="form-row">
            <div class="form-group flex-2">
              <label>Target Application URL *</label>
              <input v-model="form.site_url" type="text" class="input" placeholder="http://pp.localhost:8004" required />
              <span class="help-text">HTTP/HTTPS endpoint of the Frappe / ERPNext instance</span>
            </div>
            <div class="form-group flex-1">
              <label>Site Name (Optional)</label>
              <input v-model="form.site_name" type="text" class="input" placeholder="pp.localhost" />
            </div>
          </div>

          <!-- Credentials -->
          <div class="form-row">
            <div class="form-group">
              <label>API Key / Username *</label>
              <input v-model="form.api_key" type="text" class="input" placeholder="API Key or Administrator" required />
            </div>
            <div class="form-group">
              <label>API Secret / Password *</label>
              <input v-model="form.api_secret" type="password" class="input" placeholder="••••••••" required />
            </div>
          </div>

          <!-- Mode-specific source configurations -->
          <div v-if="form.mode === 'Local'" class="source-section">
            <div class="source-header">
              <Folder :size="16" class="text-blue" />
              <span>Local Source Code Access</span>
            </div>
            <div class="form-group">
              <label>Local Bench Directory Path *</label>
              <input v-model="form.local_bench_path" type="text" class="input" placeholder="/home/kesav/perfproof-bench" />
              <span class="help-text">Provides direct AST scanning, DocType mapping, and hooks inspection</span>
            </div>
          </div>

          <div v-if="form.mode === 'Remote + Git'" class="source-section">
            <div class="source-header">
              <GitBranch :size="16" class="text-purple" />
              <span>Remote Git Source Code Access</span>
            </div>
            <div class="form-row">
              <div class="form-group flex-2">
                <label>Git Repository URL *</label>
                <input v-model="form.git_repo_url" type="text" class="input" placeholder="https://github.com/company/custom_app.git" />
              </div>
              <div class="form-group flex-1">
                <label>Branch</label>
                <input v-model="form.git_branch" type="text" class="input" placeholder="main" />
              </div>
            </div>
            <div class="form-group">
              <label>Git Access Token (for private repos)</label>
              <input v-model="form.git_token" type="password" class="input" placeholder="ghp_••••••••" />
            </div>
          </div>

          <!-- Safety Confirmation Checkbox -->
          <div class="safety-checkbox-box">
            <label class="checkbox-label">
              <input type="checkbox" v-model="form.confirmed_test_site" />
              <span>Confirmed non-production test environment (Safe to execute validation and load tests)</span>
            </label>
          </div>

          <!-- Form Actions -->
          <div class="form-actions">
            <button type="button" class="btn btn-primary" :disabled="isTesting" @click="handleTestConnection">
              <RefreshCw :size="15" :class="{ 'spin-icon': isTesting }" />
              {{ isTesting ? 'Testing Connectivity...' : 'Test Connection' }}
            </button>
            <button type="button" class="btn btn-secondary" @click="handleSaveConnection">
              <Save :size="15" /> Save Connection
            </button>
          </div>

          <div v-if="saveMessage" class="alert alert-success mt-3">
            <CheckCircle :size="16" /> {{ saveMessage }}
          </div>
          <div v-if="errorMessage" class="alert alert-danger mt-3">
            <AlertTriangle :size="16" /> {{ errorMessage }}
          </div>
        </form>
      </div>

      <!-- Right Column: Verification Results & Diagnostic Details -->
      <div class="wizard-side">
        <!-- Diagnostic Status Card -->
        <div class="card diagnostic-card">
          <div class="card-title">Connection Status & Discovery</div>

          <div v-if="testResult" class="test-result-body">
            <div class="status-banner" :class="testResult.status.toLowerCase()">
              <CheckCircle v-if="testResult.status === 'Connected'" :size="20" />
              <AlertTriangle v-else-if="testResult.status === 'Blocked'" :size="20" />
              <XCircle v-else :size="20" />
              <div>
                <div class="status-title">{{ testResult.status }}</div>
                <div class="status-sub">
                  {{ testResult.status === 'Connected' ? `Verified session for user "${testResult.user}"` : (testResult.error || 'Connection check failed') }}
                </div>
              </div>
            </div>

            <div class="meta-row">
              <div class="meta-label">Frappe Framework:</div>
              <div class="meta-val font-semibold">{{ testResult.frappe_version }}</div>
            </div>

            <div class="meta-row">
              <div class="meta-label">Source Integration:</div>
              <div class="meta-val">{{ testResult.source_status }}</div>
            </div>

            <div class="meta-section">
              <div class="meta-label">Detected Installed Apps:</div>
              <div class="pill-group">
                <span v-for="app in testResult.apps" :key="app" class="app-pill">{{ app }}</span>
              </div>
            </div>

            <div class="meta-section">
              <div class="meta-label">Unlocked Testing Capabilities:</div>
              <ul class="capability-list">
                <li v-for="cap in testResult.capabilities" :key="cap">
                  <CheckCircle :size="14" class="text-green" /> {{ cap }}
                </li>
              </ul>
            </div>
          </div>

          <div v-else class="empty-diagnostic">
            <Server :size="36" class="text-gray-400" />
            <p>Click <strong>"Test Connection"</strong> to verify target credentials, Frappe version, installed apps, and source code mapping.</p>
          </div>
        </div>

        <!-- Saved Connections List Card -->
        <div class="card saved-conns-card">
          <div class="card-title">Saved Environments ({{ connections.length }})</div>
          <div v-if="connections.length" class="conns-list">
            <div
              v-for="c in connections"
              :key="c.name"
              class="conn-item"
              @click="selectConnection(c)"
            >
              <div class="conn-item-main">
                <div class="conn-name">{{ c.connection_name }}</div>
                <div class="conn-url">{{ c.site_url }} · {{ c.mode }}</div>
              </div>
              <div class="conn-badges">
                <span class="badge" :class="c.environment_type === 'Production' ? 'badge-danger' : 'badge-neutral'">
                  {{ c.environment_type }}
                </span>
                <span class="badge" :class="c.connection_status === 'Connected' ? 'badge-success' : 'badge-warning'">
                  {{ c.connection_status }}
                </span>
                <button class="btn-icon" title="Delete" @click.stop="handleDeleteConnection(c.name)">
                  <Trash2 :size="14" />
                </button>
              </div>
            </div>
          </div>
          <div v-else class="empty-sub">
            No saved connections yet. Save one using the form on the left.
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.connections-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.page-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}
.page-desc {
  color: #64748b;
  font-size: 0.875rem;
  margin-top: 4px;
}

.wizard-grid {
  display: grid;
  grid-template-columns: 1.25fr 1fr;
  gap: 24px;
}

.wizard-form-card {
  padding: 24px;
  background: #ffffff;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.card-header-wizard {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #f1f5f9;
}
.section-title {
  font-size: 1.125rem;
  font-weight: 600;
  color: #1e293b;
  margin: 0;
}
.mode-pills {
  display: flex;
  gap: 8px;
}
.mode-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 0.8rem;
  font-weight: 500;
  border-radius: 6px;
  border: 1px solid #cbd5e1;
  background: #f8fafc;
  color: #475569;
  cursor: pointer;
  transition: all 0.15s ease;
}
.mode-pill.active {
  background: #2563eb;
  color: #ffffff;
  border-color: #2563eb;
}

.form-body {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.form-row {
  display: flex;
  gap: 16px;
}
.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
}
.form-group.flex-2 {
  flex: 2;
}
.form-group.flex-1 {
  flex: 1;
}
.form-group label {
  font-size: 0.825rem;
  font-weight: 600;
  color: #334155;
}
.input {
  padding: 8px 12px;
  font-size: 0.875rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  background: #ffffff;
  color: #0f172a;
}
.input:focus {
  outline: none;
  border-color: #2563eb;
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.1);
}
.help-text {
  font-size: 0.75rem;
  color: #64748b;
}

.source-section {
  padding: 16px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.source-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 0.875rem;
  color: #1e293b;
}

.safety-checkbox-box {
  padding: 12px;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 6px;
}
.checkbox-label {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 0.825rem;
  font-weight: 500;
  color: #991b1b;
  cursor: pointer;
}

.form-actions {
  display: flex;
  gap: 12px;
  margin-top: 8px;
}

.wizard-side {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.diagnostic-card, .saved-conns-card {
  padding: 20px;
  background: #ffffff;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}
.card-title {
  font-size: 1rem;
  font-weight: 600;
  color: #1e293b;
  margin-bottom: 16px;
}

.status-banner {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  border-radius: 6px;
  margin-bottom: 16px;
}
.status-banner.connected {
  background: #f0fdf4;
  color: #166534;
  border: 1px solid #bbf7d0;
}
.status-banner.failed {
  background: #fef2f2;
  color: #991b1b;
  border: 1px solid #fecaca;
}
.status-banner.blocked {
  background: #fffbeb;
  color: #92400e;
  border: 1px solid #fde68a;
}
.status-title {
  font-size: 0.95rem;
  font-weight: 700;
}
.status-sub {
  font-size: 0.8rem;
  margin-top: 2px;
}

.meta-row {
  display: flex;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px solid #f1f5f9;
  font-size: 0.85rem;
}
.meta-label {
  color: #64748b;
  font-size: 0.825rem;
}
.meta-section {
  margin-top: 14px;
}
.pill-group {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
}
.app-pill {
  background: #f1f5f9;
  color: #334155;
  padding: 3px 8px;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 500;
}

.capability-list {
  list-style: none;
  padding: 0;
  margin: 8px 0 0 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.capability-list li {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.825rem;
  color: #1e293b;
}

.empty-diagnostic {
  text-align: center;
  padding: 32px 16px;
  color: #64748b;
  font-size: 0.875rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.conns-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.conn-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  cursor: pointer;
  transition: border-color 0.15s ease;
}
.conn-item:hover {
  border-color: #94a3b8;
}
.conn-name {
  font-weight: 600;
  font-size: 0.875rem;
  color: #0f172a;
}
.conn-url {
  font-size: 0.75rem;
  color: #64748b;
  margin-top: 2px;
}
.conn-badges {
  display: flex;
  align-items: center;
  gap: 6px;
}

.badge {
  padding: 2px 8px;
  font-size: 0.7rem;
  font-weight: 600;
  border-radius: 9999px;
}
.badge-success { background: #dcfce7; color: #15803d; }
.badge-warning { background: #fef3c7; color: #b45309; }
.badge-danger { background: #fee2e2; color: #b91c1c; }
.badge-neutral { background: #e2e8f0; color: #475569; }

.btn-icon {
  background: transparent;
  border: none;
  cursor: pointer;
  color: #94a3b8;
  padding: 4px;
  border-radius: 4px;
}
.btn-icon:hover {
  color: #ef4444;
}

.spin-icon {
  animation: spin 1s linear infinite;
}
@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>
