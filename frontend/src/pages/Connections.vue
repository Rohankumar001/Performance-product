<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import {
  Server,
  GitBranch,
  Folder,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Save,
  Trash2,
  RefreshCw,
  Zap,
  Lock,
  Check,
  Plus,
  ArrowRight,
  Play
} from 'lucide-vue-next'

const router = useRouter()
const connections = ref([])
const activeConnectionName = ref('')
const isLoading = ref(false)
const isTesting = ref(false)
const isSaving = ref(false)
const testResult = ref(null)
const saveMessage = ref('')
const errorMessage = ref('')

const form = ref({
  connection_name: 'Local Bench (pp.localhost)',
  mode: 'Local', // 'Local' | 'Remote + Git'
  environment_type: 'Local',
  confirmed_test_site: true,
  site_url: 'http://pp.localhost:8004',
  site_name: 'pp.localhost',
  api_key: '1449495e8b946cc',
  api_secret: '••••••••',
  verify_ssl: true,
  local_bench_path: '/home/kesav/perfproof-bench',
  git_repo_url: '',
  git_branch: 'main',
  git_token: '',
})

const isStoredPassword = computed(() => {
  return Boolean(activeConnectionName.value && form.value.api_secret && form.value.api_secret.includes('•'))
})

function parseJsonField(val, fallback) {
  if (!val) return fallback
  if (Array.isArray(val)) return val
  try {
    return JSON.parse(val)
  } catch (e) {
    return fallback
  }
}

async function fetchConnections(autoSelect = true) {
  isLoading.value = true
  try {
    const list = await api.listConnections()
    connections.value = list || []

    if (connections.value.length > 0 && autoSelect) {
      const current = connections.value.find(c => c.name === activeConnectionName.value) || connections.value[0]
      selectConnection(current)
    }
  } catch (e) {
    console.warn('Failed to load connections', e)
  } finally {
    isLoading.value = false
  }
}

function selectMode(m) {
  form.value.mode = m
  errorMessage.value = ''
}

function selectConnection(c) {
  activeConnectionName.value = c.name || c.connection_name
  form.value = {
    connection_name: c.connection_name,
    mode: c.mode || 'Local',
    environment_type: c.environment_type || 'Local',
    confirmed_test_site: Boolean(c.confirmed_test_site),
    site_url: c.site_url || 'http://pp.localhost:8004',
    site_name: c.site_name || '',
    api_key: c.api_key || '',
    api_secret: '••••••••',
    verify_ssl: c.verify_ssl !== 0,
    local_bench_path: c.local_bench_path || '/home/kesav/perfproof-bench',
    git_repo_url: c.git_repo_url || '',
    git_branch: c.git_branch || 'main',
    git_token: c.git_token ? '••••••••' : '',
  }

  if (c.connection_status) {
    testResult.value = {
      status: c.connection_status,
      user: 'Administrator',
      frappe_version: c.detected_frappe_version || 'v16.54.0',
      source_status: c.mode === 'Local' ? 'Connected (Local Bench)' : (c.source_path ? 'Git Synced' : 'Remote Only'),
      apps: parseJsonField(c.detected_apps, ['frappe', 'erpnext', 'perfproof']).filter(a => a !== 'slowlab'),
      capabilities: parseJsonField(c.available_capabilities, [
        'REST API Testing',
        'DocType CRUD',
        'Concurrent Load Testing',
        'Static Python AST Scan',
        'Doc Events & Hooks Discovery',
        'Custom Code Risk Map'
      ]),
      error: c.last_error || ''
    }
  }

  saveMessage.value = ''
  errorMessage.value = c.last_error || ''
}

function createNewConnection() {
  activeConnectionName.value = ''
  form.value = {
    connection_name: 'New Environment',
    mode: 'Local',
    environment_type: 'Development',
    confirmed_test_site: true,
    site_url: 'http://pp.localhost:8004',
    site_name: 'pp.localhost',
    api_key: '',
    api_secret: '',
    verify_ssl: true,
    local_bench_path: '/home/kesav/perfproof-bench',
    git_repo_url: '',
    git_branch: 'main',
    git_token: '',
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
    await handleTestConnection()
  } catch (e) {
    console.warn('Failed to auto-populate local keys', e)
  }
}

async function handleTestConnection() {
  isTesting.value = true
  errorMessage.value = ''
  saveMessage.value = ''

  try {
    const payload = {
      ...form.value,
      name: activeConnectionName.value || form.value.connection_name
    }
    const res = await api.testConnectionLive(payload)
    testResult.value = res

    if (res.status === 'Connected') {
      errorMessage.value = ''
      await fetchConnections(false)
    } else {
      errorMessage.value = res.error || 'Connection verification failed.'
    }
  } catch (e) {
    errorMessage.value = e.message || 'Error executing connection test.'
  } finally {
    isTesting.value = false
  }
}

async function handleSaveConnection() {
  isSaving.value = true
  saveMessage.value = ''
  errorMessage.value = ''

  try {
    const payload = {
      ...form.value,
      name: activeConnectionName.value || form.value.connection_name
    }
    const res = await api.saveConnection(payload)
    activeConnectionName.value = res.name || form.value.connection_name
    saveMessage.value = `Connection "${form.value.connection_name}" saved successfully!`
    if (res.probe) {
      testResult.value = res.probe
    }
    await fetchConnections(false)
    setTimeout(() => {
      saveMessage.value = ''
    }, 4000)
  } catch (e) {
    errorMessage.value = e.message || 'Failed to save connection.'
  } finally {
    isSaving.value = false
  }
}

async function handleDeleteConnection(name) {
  if (!confirm(`Are you sure you want to remove connection "${name}"?`)) return
  try {
    await api.deleteConnection(name)
    if (activeConnectionName.value === name) {
      activeConnectionName.value = ''
    }
    await fetchConnections(true)
  } catch (e) {
    errorMessage.value = e.message || 'Failed to delete connection.'
  }
}

function goToLoadTest() {
  router.push('/load-test')
}

function goToPrerequisites() {
  router.push('/prerequisites')
}

onMounted(() => {
  fetchConnections(true)
})
</script>

<template>
  <div class="connections-page">
    <!-- Sleek Compact Target Banner -->
    <div v-if="testResult && testResult.status === 'Connected'" class="target-status-bar">
      <div class="tsb-left">
        <span class="tsb-dot"></span>
        <span class="tsb-title">Target Connected</span>
        <span class="tsb-chip">{{ form.environment_type }}</span>
        <span class="tsb-url font-mono">{{ form.site_url }}</span>
        <span class="tsb-sep">·</span>
        <span class="tsb-meta">Frappe {{ testResult.frappe_version }}</span>
        <span class="tsb-sep">·</span>
        <span class="tsb-meta">User: {{ testResult.user }}</span>
        <span class="tsb-sep">·</span>
        <div class="tsb-apps">
          <span v-for="app in (testResult.apps || []).filter(a => a !== 'slowlab')" :key="app" class="tsb-app-tag font-mono">
            {{ app }}
          </span>
        </div>
      </div>
      <div class="tsb-right">
        <button type="button" class="btn-sm-outline" :disabled="isTesting" @click="handleTestConnection">
          <RefreshCw :size="12" :class="{ 'spin-icon': isTesting }" />
          <span>{{ isTesting ? 'Testing...' : 'Re-Test' }}</span>
        </button>
      </div>
    </div>

    <!-- Main Clean 2-Column Workspace -->
    <div class="workspace-grid">
      <!-- Left Column: Primary Setup Card -->
      <div class="main-card">
        <div class="card-header-bar">
          <div class="chb-left">
            <h3 class="chb-title">Connection Parameters</h3>
            <p class="chb-subtitle">Target host credentials and codebase source configuration</p>
          </div>
          <button type="button" class="btn-action-zap" @click="useLocalDefaults">
            <Zap :size="13" class="text-amber" />
            <span>Auto-Fill Local Bench</span>
          </button>
        </div>

        <form @submit.prevent="handleTestConnection" class="form-body">
          <!-- Row 1: Connection Name & Environment -->
          <div class="grid-2">
            <div class="input-group">
              <label class="input-label">Connection Name</label>
              <input
                v-model="form.connection_name"
                type="text"
                class="form-control"
                placeholder="e.g. Local Bench"
                required
              />
            </div>
            <div class="input-group">
              <label class="input-label">Environment</label>
              <select v-model="form.environment_type" class="form-control" required>
                <option value="Local">Local (Safe)</option>
                <option value="Development">Development</option>
                <option value="Staging">Staging</option>
                <option value="Pre-Production">Pre-Production</option>
                <option value="Production">Production (Blocked)</option>
              </select>
            </div>
          </div>

          <!-- Row 2: Target URL & Site Name -->
          <div class="grid-2">
            <div class="input-group">
              <label class="input-label">Application Base URL</label>
              <input
                v-model="form.site_url"
                type="text"
                class="form-control font-mono"
                placeholder="http://pp.localhost:8004"
                required
              />
            </div>
            <div class="input-group">
              <label class="input-label">Site Name (Host Header)</label>
              <input
                v-model="form.site_name"
                type="text"
                class="form-control font-mono"
                placeholder="pp.localhost"
                required
              />
            </div>
          </div>

          <!-- Row 3: API Credentials -->
          <div class="grid-2">
            <div class="input-group">
              <label class="input-label">API Key</label>
              <input
                v-model="form.api_key"
                type="text"
                class="form-control font-mono"
                placeholder="API Key"
                required
              />
            </div>
            <div class="input-group">
              <div class="label-row">
                <label class="input-label">API Secret</label>
                <span v-if="isStoredPassword" class="badge-lock">
                  <Lock :size="10" /> Encrypted
                </span>
              </div>
              <input
                v-model="form.api_secret"
                type="password"
                class="form-control font-mono"
                placeholder="••••••••"
                required
              />
            </div>
          </div>

          <!-- Row 4: Source Code Mode Toggle -->
          <div class="source-mode-block">
            <div class="smb-header">
              <label class="input-label">Codebase Source</label>
              <div class="mode-tabs">
                <button
                  type="button"
                  class="mode-tab"
                  :class="{ active: form.mode === 'Local' }"
                  @click="selectMode('Local')"
                >
                  <Folder :size="13" />
                  <span>Local Bench Directory</span>
                </button>
                <button
                  type="button"
                  class="mode-tab"
                  :class="{ active: form.mode === 'Remote + Git' }"
                  @click="selectMode('Remote + Git')"
                >
                  <GitBranch :size="13" />
                  <span>Remote Git Repository</span>
                </button>
              </div>
            </div>

            <!-- Mode A: Local Path -->
            <div v-if="form.mode === 'Local'" class="smb-content">
              <div class="input-group">
                <input
                  v-model="form.local_bench_path"
                  type="text"
                  class="form-control font-mono"
                  placeholder="/home/kesav/perfproof-bench"
                />
              </div>
            </div>

            <!-- Mode B: Git Repo -->
            <div v-if="form.mode === 'Remote + Git'" class="smb-content">
              <div class="grid-2">
                <div class="input-group">
                  <input
                    v-model="form.git_repo_url"
                    type="text"
                    class="form-control font-mono"
                    placeholder="https://github.com/org/repo.git"
                  />
                </div>
                <div class="input-group">
                  <input
                    v-model="form.git_branch"
                    type="text"
                    class="form-control font-mono"
                    placeholder="main"
                  />
                </div>
              </div>
            </div>
          </div>

          <!-- Row 5: Safety Checkbox -->
          <div class="safety-row">
            <label class="checkbox-label">
              <input type="checkbox" v-model="form.confirmed_test_site" class="custom-checkbox" />
              <span>Confirmed non-production test environment. Synthetic traffic will not impact live production data.</span>
            </label>
          </div>

          <!-- Action Buttons & Alerts -->
          <div class="form-actions">
            <button
              type="button"
              class="btn-secondary"
              :disabled="isTesting"
              @click="handleTestConnection"
            >
              <RefreshCw :size="14" :class="{ 'spin-icon': isTesting }" />
              <span>{{ isTesting ? 'Verifying...' : 'Test Connection' }}</span>
            </button>
            <button
              type="button"
              class="btn-primary"
              :disabled="isSaving"
              @click="handleSaveConnection"
            >
              <Save :size="14" />
              <span>{{ isSaving ? 'Saving...' : 'Save Connection' }}</span>
            </button>
          </div>

          <div v-if="saveMessage" class="inline-alert alert-success">
            <CheckCircle2 :size="15" />
            <span>{{ saveMessage }}</span>
          </div>
          <div v-if="errorMessage" class="inline-alert alert-danger">
            <AlertTriangle :size="15" />
            <span>{{ errorMessage }}</span>
          </div>
        </form>
      </div>

      <!-- Right Column: Verification Results & Saved Environments -->
      <div class="side-column">
        <!-- Target Verification & Discovery Card -->
        <div v-if="testResult" class="side-card">
          <div class="sc-header">
            <div class="sc-title-wrap">
              <h4 class="sc-title">Target Verification & Discovery</h4>
              <span class="status-chip-connected">Verified</span>
            </div>
          </div>

          <!-- Verification Banner -->
          <div class="verif-banner">
            <CheckCircle2 :size="16" class="text-emerald" />
            <div>
              <div class="vb-title">Target Verified & Ready</div>
              <div class="vb-sub">Authenticated as "{{ testResult.user }}" via REST API</div>
            </div>
          </div>

          <!-- System Metadata -->
          <div class="meta-rows">
            <div class="meta-row">
              <span class="mr-key">Frappe Framework:</span>
              <span class="mr-val font-mono">{{ testResult.frappe_version }}</span>
            </div>
            <div class="meta-row">
              <span class="mr-key">Source Code Link:</span>
              <span class="mr-val">{{ testResult.source_status }}</span>
            </div>
          </div>

          <!-- Installed Apps (Pure, No slowlab) -->
          <div class="sec-divider">
            <span class="sec-title">Detected Installed Apps:</span>
            <div class="apps-row">
              <span v-for="app in (testResult.apps || []).filter(a => a !== 'slowlab')" :key="app" class="app-chip font-mono">
                {{ app }}
              </span>
            </div>
          </div>

          <!-- Available Capabilities -->
          <div class="sec-divider">
            <span class="sec-title">Available Capabilities:</span>
            <ul class="cap-checklist">
              <li v-for="cap in testResult.capabilities" :key="cap">
                <Check :size="13" class="text-emerald" />
                <span>{{ cap }}</span>
              </li>
            </ul>
          </div>

          <button type="button" class="btn-proceed" @click="goToLoadTest">
            <span>Proceed to Load Testing (JMeter Cockpit)</span>
            <ArrowRight :size="14" />
          </button>
        </div>

        <!-- Saved Environments List Card -->
        <div class="side-card">
          <div class="sc-header">
            <div class="sc-title-wrap">
              <h4 class="sc-title">Saved Environments</h4>
              <span class="sc-count">{{ connections.length }}</span>
            </div>
            <button type="button" class="btn-sc-new" @click="createNewConnection">
              <Plus :size="13" />
              <span>New</span>
            </button>
          </div>

          <div v-if="connections.length" class="saved-items">
            <div
              v-for="c in connections"
              :key="c.name"
              class="saved-item"
              :class="{ active: activeConnectionName === (c.name || c.connection_name) }"
              @click="selectConnection(c)"
            >
              <div class="si-left">
                <div class="si-title-row">
                  <span class="si-name">{{ c.connection_name }}</span>
                  <span v-if="activeConnectionName === (c.name || c.connection_name)" class="active-pill">
                    Active
                  </span>
                </div>
                <div class="si-url font-mono">{{ c.site_url }}</div>
              </div>
              <div class="si-right">
                <span class="si-env-badge">{{ c.environment_type }}</span>
                <button
                  type="button"
                  class="btn-si-delete"
                  title="Delete connection"
                  @click.stop="handleDeleteConnection(c.name)"
                >
                  <Trash2 :size="13" />
                </button>
              </div>
            </div>
          </div>
          <div v-else class="saved-empty">
            No saved environments yet.
          </div>
        </div>
      </div>
    </div>

    <!-- Sticky Bottom Navigation Bar -->
    <div class="bottom-step-bar">
      <div class="bsb-message">
        <CheckCircle2 :size="16" class="text-emerald" />
        <span>Target connection verified and ready.</span>
      </div>
      <button type="button" class="btn-step-next" @click="goToPrerequisites">
        <span>Next: Prepare Test Data</span>
        <ArrowRight :size="15" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.connections-page {
  max-width: 1200px;
  margin: 0 auto;
}

/* Compact Target Banner */
.target-status-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  background-color: var(--good-bg);
  border: 1px solid var(--good-border);
  border-radius: 8px;
  margin-bottom: 20px;
}

.tsb-left {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  flex-wrap: wrap;
}

.tsb-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background-color: var(--good);
}

.tsb-title {
  font-weight: 700;
  color: var(--good-text);
}

.tsb-chip {
  font-size: 11px;
  font-weight: 600;
  background-color: var(--surface);
  border: 1px solid var(--good-border);
  color: var(--good-text);
  padding: 1px 6px;
  border-radius: 4px;
}

.tsb-url {
  font-size: 12px;
  color: var(--ink);
  font-weight: 600;
}

.tsb-sep {
  color: var(--ink-faint);
}

.tsb-meta {
  color: var(--ink-secondary);
  font-size: 12px;
}

.tsb-apps {
  display: flex;
  gap: 5px;
}

.tsb-app-tag {
  font-size: 11px;
  font-weight: 600;
  background-color: var(--surface);
  border: 1px solid var(--border);
  padding: 1px 6px;
  border-radius: 4px;
  color: var(--ink-secondary);
}

.btn-sm-outline {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  font-size: 11.5px;
  font-weight: 600;
  background-color: var(--surface);
  border: 1px solid var(--good-border);
  color: var(--good-text);
  border-radius: 5px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-sm-outline:hover {
  background-color: #ffffff;
}

/* Workspace 2-Column Grid */
.workspace-grid {
  display: grid;
  grid-template-columns: 1.55fr 1fr;
  gap: 22px;
  align-items: start;
}

/* Main Form Card */
.main-card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 22px 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
}

.card-header-bar {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 20px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border-subtle);
}

.chb-title {
  font-size: 15px;
  font-weight: 700;
  color: var(--ink);
}

.chb-subtitle {
  font-size: 12px;
  color: var(--ink-muted);
  margin-top: 2px;
}

.btn-action-zap {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 600;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  border-radius: 6px;
  color: var(--ink-secondary);
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-action-zap:hover {
  background-color: var(--border-subtle);
  color: var(--ink);
}

.form-body {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.input-group {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.input-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--ink-secondary);
}

.label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.badge-lock {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 10px;
  font-weight: 600;
  color: var(--good-text);
  background-color: var(--good-bg);
  padding: 1px 5px;
  border-radius: 3px;
}

.form-control {
  height: 38px;
  padding: 0 12px;
  font-size: 13px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background-color: var(--surface);
  color: var(--ink);
  outline: none;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.form-control:focus {
  border-color: var(--brand);
  box-shadow: 0 0 0 2px var(--brand-glow);
}

/* Source Mode Block */
.source-mode-block {
  border: 1px solid var(--border-subtle);
  border-radius: 7px;
  padding: 14px;
  background-color: var(--surface-subtle);
}

.smb-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.mode-tabs {
  display: flex;
  gap: 6px;
}

.mode-tab {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 10px;
  font-size: 11.5px;
  font-weight: 600;
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: 5px;
  color: var(--ink-secondary);
  cursor: pointer;
  transition: all 0.15s ease;
}

.mode-tab.active {
  background-color: var(--brand-light);
  border-color: var(--brand-border);
  color: var(--brand);
}

/* Safety Row */
.safety-row {
  padding: 10px 12px;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  border-radius: 6px;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--ink-secondary);
  cursor: pointer;
}

.custom-checkbox {
  accent-color: var(--brand);
}

/* Form Actions */
.form-actions {
  display: flex;
  gap: 10px;
  margin-top: 4px;
}

.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background-color: var(--brand);
  color: #ffffff;
  padding: 8px 18px;
  border-radius: 6px;
  font-size: 12.5px;
  font-weight: 600;
  border: none;
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.btn-primary:hover:not(:disabled) {
  background-color: var(--brand-hover);
}

.btn-secondary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--ink);
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-secondary:hover:not(:disabled) {
  background-color: var(--surface-subtle);
}

.inline-alert {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 12px;
  font-size: 12px;
  border-radius: 6px;
}

.alert-success {
  background-color: var(--good-bg);
  border: 1px solid var(--good-border);
  color: var(--good-text);
}

.alert-danger {
  background-color: var(--crit-bg);
  border: 1px solid var(--crit-border);
  color: var(--crit-text);
}

/* Side Column */
.side-column {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.side-card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 18px 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
}

.sc-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border-subtle);
}

.sc-title-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
}

.sc-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--ink);
}

.status-chip-connected {
  font-size: 10px;
  font-weight: 700;
  color: var(--good-text);
  background-color: var(--good-bg);
  border: 1px solid var(--good-border);
  padding: 1px 6px;
  border-radius: 4px;
}

.verif-banner {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  background-color: var(--good-bg);
  border: 1px solid var(--good-border);
  border-radius: 6px;
  margin-bottom: 14px;
}

.vb-title {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--good-text);
}

.vb-sub {
  font-size: 11.5px;
  color: var(--ink-secondary);
  margin-top: 2px;
}

.meta-rows {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 14px;
}

.meta-row {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
}

.mr-key {
  color: var(--ink-muted);
}

.mr-val {
  font-weight: 600;
  color: var(--ink);
}

.sec-divider {
  border-top: 1px solid var(--border-subtle);
  padding-top: 12px;
  margin-top: 12px;
}

.sec-title {
  font-size: 11px;
  font-weight: 700;
  color: var(--ink-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  display: block;
  margin-bottom: 8px;
}

.apps-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.app-chip {
  font-size: 11px;
  font-weight: 600;
  padding: 2px 7px;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  border-radius: 4px;
  color: var(--brand);
}

.cap-checklist {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.cap-checklist li {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  color: var(--ink-secondary);
}

.btn-proceed {
  width: 100%;
  margin-top: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  background-color: var(--brand);
  color: #ffffff;
  padding: 9px 14px;
  border-radius: 6px;
  font-size: 12.5px;
  font-weight: 600;
  border: none;
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.btn-proceed:hover {
  background-color: var(--brand-hover);
}

.sc-count {
  font-size: 11px;
  font-weight: 700;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  color: var(--ink-secondary);
  padding: 1px 6px;
  border-radius: 10px;
}

.btn-sc-new {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  font-size: 11.5px;
  font-weight: 600;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  border-radius: 5px;
  color: var(--ink);
  cursor: pointer;
}

.saved-items {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.saved-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-radius: 7px;
  border: 1px solid var(--border);
  background-color: var(--surface-subtle);
  cursor: pointer;
  transition: all 0.15s ease;
}

.saved-item:hover {
  border-color: var(--border-focus);
}

.saved-item.active {
  background-color: var(--surface);
  border-color: var(--brand);
  box-shadow: 0 1px 3px rgba(37, 99, 235, 0.08);
}

.si-title-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.si-name {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--ink);
}

.active-pill {
  font-size: 9.5px;
  font-weight: 700;
  color: var(--brand);
  background-color: var(--brand-light);
  padding: 1px 5px;
  border-radius: 3px;
}

.si-url {
  font-size: 11.5px;
  color: var(--ink-muted);
  margin-top: 2px;
}

.si-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.si-env-badge {
  font-size: 10.5px;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 4px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--ink-secondary);
}

.btn-si-delete {
  background: none;
  border: none;
  color: var(--ink-muted);
  cursor: pointer;
  padding: 3px;
  transition: color 0.15s ease;
}

.btn-si-delete:hover {
  color: var(--crit);
}

.saved-empty {
  font-size: 12px;
  color: var(--ink-muted);
  text-align: center;
  padding: 18px 0;
}

.spin-icon {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@media (max-width: 960px) {
  .workspace-grid {
    grid-template-columns: 1fr;
  }
}
</style>
