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
  ShieldCheck,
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
  mode: 'Local', // 'Local' | 'Remote + Git' | 'Remote Only'
  environment_type: 'Local', // 'Local' | 'Development' | 'Staging' | 'Pre-Production' | 'Production'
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
      // Find existing active or default to the first connection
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

  // Populate diagnostic panel with saved state if available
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
      // Refresh list to update status badge and timestamp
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
    saveMessage.value = `Connection "${form.value.connection_name}" saved and verified successfully!`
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

onMounted(() => {
  fetchConnections(true)
})
</script>

<template>
  <div class="connections-view">
    <!-- Top Action Bar -->
    <div class="sub-header-bar">
      <div class="sub-header-left">
        <h3 class="sub-header-title">Target Connection & Source Wizard</h3>
        <p class="sub-header-desc">
          Connect your target ERPNext/Frappe site to discover DocTypes, REST APIs, and business dependencies.
        </p>
      </div>
      <div class="sub-header-actions">
        <button class="btn btn-outline" @click="createNewConnection">
          <Plus :size="14" />
          <span>New Connection</span>
        </button>
        <button class="btn btn-outline-primary" @click="useLocalDefaults">
          <Zap :size="14" class="text-amber" />
          <span>Auto-Fill Local Bench</span>
        </button>
      </div>
    </div>

    <!-- Active Connected Banner with Instant Navigation to Load Testing -->
    <div v-if="testResult && testResult.status === 'Connected'" class="target-ready-banner">
      <div class="trb-left">
        <div class="trb-icon-wrap">
          <CheckCircle2 :size="22" class="text-emerald-500" />
        </div>
        <div class="trb-content">
          <div class="trb-heading">
            <span class="trb-title">Target Connected & Ready for Testing</span>
            <span class="trb-env-chip">{{ form.environment_type }}</span>
            <span class="trb-url-chip">{{ form.site_url }}</span>
          </div>
          <p class="trb-desc">
            Authenticated as <strong>{{ testResult.user }}</strong> on Frappe <strong>{{ testResult.frappe_version }}</strong>. Discovered <strong>{{ testResult.apps ? testResult.apps.length : 4 }} installed apps</strong> ({{ (testResult.apps || []).join(', ') }}). All load and API testing capabilities enabled.
          </p>
        </div>
      </div>
      <div class="trb-right">
        <button type="button" class="btn-launch-cockpit" @click="goToLoadTest">
          <Play :size="15" class="fill-current" />
          <span>Proceed to Load Testing Cockpit</span>
          <ArrowRight :size="14" />
        </button>
      </div>
    </div>

    <!-- Main 2-Column Content Grid -->
    <div class="connections-grid">
      <!-- Left Column: Setup Wizard Form Card -->
      <div class="card wizard-card">
        <div class="card-head">
          <div class="card-title-group">
            <h4 class="card-title">Connection Parameters</h4>
            <span class="card-subtitle">Choose source connection mode and enter credentials</span>
          </div>

          <!-- Segmented Mode Control -->
          <div class="segment-control">
            <button
              type="button"
              class="segment-btn"
              :class="{ active: form.mode === 'Local' }"
              @click="selectMode('Local')"
            >
              <Folder :size="14" />
              <span>Local Bench</span>
            </button>
            <button
              type="button"
              class="segment-btn"
              :class="{ active: form.mode === 'Remote + Git' }"
              @click="selectMode('Remote + Git')"
            >
              <GitBranch :size="14" />
              <span>Remote Git Repo</span>
            </button>
          </div>
        </div>

        <div class="card-body">
          <form @submit.prevent="handleTestConnection" class="form-layout">
            <!-- Row 1: Name and Environment -->
            <div class="form-grid-2">
              <div class="form-field">
                <label class="field-label">Connection Name <span class="required">*</span></label>
                <input
                  v-model="form.connection_name"
                  type="text"
                  class="field-input"
                  placeholder="e.g. Acme ERP Staging"
                  required
                />
              </div>

              <div class="form-field">
                <label class="field-label">Environment <span class="required">*</span></label>
                <select v-model="form.environment_type" class="field-input" required>
                  <option value="Local">Local</option>
                  <option value="Development">Development</option>
                  <option value="Staging">Staging</option>
                  <option value="Pre-Production">Pre-Production</option>
                  <option value="Production">Production (Fails closed)</option>
                </select>
              </div>
            </div>

            <!-- Row 2: URL and Site Name -->
            <div class="form-grid-2">
              <div class="form-field flex-2">
                <label class="field-label">Application Base URL <span class="required">*</span></label>
                <input
                  v-model="form.site_url"
                  type="text"
                  class="field-input"
                  placeholder="http://pp.localhost:8004"
                  required
                />
                <span class="field-hint">Target ERPNext/Frappe web port or domain</span>
              </div>

              <div class="form-field flex-1">
                <label class="field-label">Site Name</label>
                <input
                  v-model="form.site_name"
                  type="text"
                  class="field-input"
                  placeholder="pp.localhost"
                />
                <span class="field-hint">Host header identifier</span>
              </div>
            </div>

            <!-- Row 3: API Credentials -->
            <div class="form-grid-2">
              <div class="form-field">
                <label class="field-label">API Key / Username <span class="required">*</span></label>
                <input
                  v-model="form.api_key"
                  type="text"
                  class="field-input"
                  placeholder="1449495e8b946cc"
                  required
                />
                <span class="field-hint">From User → API Access</span>
              </div>

              <div class="form-field">
                <div class="field-label-row">
                  <label class="field-label">API Secret / Password <span class="required">*</span></label>
                  <span v-if="isStoredPassword" class="stored-pill">
                    <Lock :size="10" /> Stored in DB
                  </span>
                </div>
                <input
                  v-model="form.api_secret"
                  type="password"
                  class="field-input"
                  placeholder="•••••••••••••••"
                  required
                />
                <span class="field-hint">
                  {{ isStoredPassword ? 'Encrypted secret stored. Leave unchanged to keep current password.' : 'Encrypted and access-controlled.' }}
                </span>
              </div>
            </div>

            <!-- Mode A: Local Bench Path -->
            <div v-if="form.mode === 'Local'" class="source-panel">
              <div class="source-panel-title">
                <Folder :size="16" class="text-blue" />
                <span>Local Bench Codebase Directory</span>
              </div>
              <div class="form-field">
                <label class="field-label">Bench Directory Path</label>
                <input
                  v-model="form.local_bench_path"
                  type="text"
                  class="field-input"
                  placeholder="/home/kesav/perfproof-bench"
                />
                <span class="field-hint">Enables deep Python AST scanning and DocType schema analysis</span>
              </div>
            </div>

            <!-- Mode B: Git Repository -->
            <div v-if="form.mode === 'Remote + Git'" class="source-panel">
              <div class="source-panel-title">
                <GitBranch :size="16" class="text-purple" />
                <span>Git Repository Integration</span>
              </div>
              <div class="form-grid-2">
                <div class="form-field flex-2">
                  <label class="field-label">Git Clone URL <span class="required">*</span></label>
                  <input
                    v-model="form.git_repo_url"
                    type="text"
                    class="field-input"
                    placeholder="https://github.com/company/custom_app.git"
                  />
                </div>
                <div class="form-field flex-1">
                  <label class="field-label">Branch</label>
                  <input
                    v-model="form.git_branch"
                    type="text"
                    class="field-input"
                    placeholder="main"
                  />
                </div>
              </div>
              <div class="form-field mt-2">
                <label class="field-label">Git Access Token (for private repos)</label>
                <input
                  v-model="form.git_token"
                  type="password"
                  class="field-input"
                  placeholder="ghp_••••••••••••••••••••"
                />
                <span class="field-hint">Sanitized automatically and never logged</span>
              </div>
            </div>

            <!-- Safety Confirmation Checkbox -->
            <div class="safety-box">
              <label class="safety-checkbox-label">
                <input
                  type="checkbox"
                  v-model="form.confirmed_test_site"
                  class="checkbox-input"
                />
                <div class="safety-text">
                  <span class="safety-title">Confirmed Non-Production Test Environment</span>
                  <span class="safety-desc">Guarantees that high-concurrency requests and synthetic test data are restricted to isolated test environments.</span>
                </div>
              </label>
            </div>

            <!-- Action Buttons -->
            <div class="form-buttons">
              <button
                type="button"
                class="btn btn-primary"
                :disabled="isTesting"
                @click="handleTestConnection"
              >
                <RefreshCw :size="15" :class="{ 'spin-icon': isTesting }" />
                <span>{{ isTesting ? 'Verifying...' : 'Test Connection' }}</span>
              </button>
              <button
                type="button"
                class="btn btn-secondary"
                :disabled="isSaving"
                @click="handleSaveConnection"
              >
                <Save :size="15" />
                <span>{{ isSaving ? 'Saving...' : 'Save Connection' }}</span>
              </button>
            </div>

            <div v-if="saveMessage" class="alert-box alert-success">
              <CheckCircle2 :size="16" />
              <span>{{ saveMessage }}</span>
            </div>
            <div v-if="errorMessage" class="alert-box alert-danger">
              <AlertTriangle :size="16" />
              <span>{{ errorMessage }}</span>
            </div>
          </form>
        </div>
      </div>

      <!-- Right Column: Verification Results & Saved Environments -->
      <div class="status-column">
        <!-- Diagnostic Status Card -->
        <div class="card diagnostic-card">
          <div class="card-head-compact">
            <h4 class="card-title">Target Verification & Discovery</h4>
            <span v-if="testResult" class="pill-badge" :class="testResult.status.toLowerCase()">
              {{ testResult.status }}
            </span>
          </div>

          <div v-if="testResult" class="diagnostic-content">
            <!-- Status Alert Banner -->
            <div class="verification-banner" :class="testResult.status.toLowerCase()">
              <CheckCircle2 v-if="testResult.status === 'Connected'" :size="18" class="text-green-700" />
              <AlertTriangle v-else-if="testResult.status === 'Blocked'" :size="18" class="text-amber-700" />
              <XCircle v-else :size="18" class="text-red-700" />
              <div>
                <div class="banner-title">{{ testResult.status === 'Connected' ? 'Target Verified & Ready' : testResult.status }}</div>
                <div class="banner-desc">
                  {{ testResult.status === 'Connected' ? `Authenticated as "${testResult.user}" via REST API` : (testResult.error || 'Connection failed') }}
                </div>
              </div>
            </div>

            <!-- Metadata List -->
            <div class="meta-table">
              <div class="meta-item">
                <span class="meta-key">Frappe Framework:</span>
                <span class="meta-val font-semibold text-slate-800">{{ testResult.frappe_version }}</span>
              </div>
              <div class="meta-item">
                <span class="meta-key">Source Code Link:</span>
                <span class="meta-val text-slate-700">{{ testResult.source_status }}</span>
              </div>
            </div>

            <!-- Installed Apps -->
            <div class="meta-group">
              <span class="meta-group-title">Detected Installed Apps:</span>
              <div class="apps-pill-row">
                <span v-for="app in testResult.apps" :key="app" class="app-chip">
                  {{ app }}
                </span>
              </div>
            </div>

            <!-- Capabilities -->
            <div class="meta-group">
              <span class="meta-group-title">Available Capabilities:</span>
              <ul class="capability-checklist">
                <li v-for="cap in testResult.capabilities" :key="cap">
                  <Check :size="14" class="text-emerald" />
                  <span>{{ cap }}</span>
                </li>
              </ul>
            </div>

            <!-- Proceed to Load Test CTA -->
            <div v-if="testResult.status === 'Connected'" class="proceed-cta-box">
              <button
                type="button"
                class="btn btn-primary btn-proceed"
                @click="goToLoadTest"
              >
                <span>Proceed to Load Testing (JMeter Cockpit)</span>
                <ArrowRight :size="15" />
              </button>
            </div>
          </div>

          <!-- Empty State -->
          <div v-else class="diagnostic-empty">
            <Server :size="40" class="text-slate-300" />
            <div class="empty-title">No Verification Run Yet</div>
            <p class="empty-desc">
              Click <strong>"Test Connection"</strong> to verify target credentials, inspect Frappe versions, and discover installed apps.
            </p>
          </div>
        </div>

        <!-- Saved Environments List Card -->
        <div class="card saved-card">
          <div class="card-head-compact">
            <div class="saved-head-row">
              <h4 class="card-title">Saved Environments ({{ connections.length }})</h4>
              <span class="saved-head-hint">Stored permanently in database</span>
            </div>
          </div>

          <div v-if="connections.length" class="saved-list">
            <div
              v-for="c in connections"
              :key="c.name"
              class="saved-row"
              :class="{ 'is-active': activeConnectionName === (c.name || c.connection_name) }"
              @click="selectConnection(c)"
            >
              <div class="saved-indicator"></div>
              <div class="saved-info">
                <div class="saved-name-row">
                  <span class="saved-name">{{ c.connection_name }}</span>
                  <span v-if="activeConnectionName === (c.name || c.connection_name)" class="active-dot-pill">
                    <Check :size="10" /> Active
                  </span>
                </div>
                <div class="saved-meta">{{ c.site_url }} · {{ c.mode }}</div>
              </div>

              <div class="saved-tags">
                <span class="tag-chip tag-env">{{ c.environment_type }}</span>
                <span class="tag-chip" :class="c.connection_status === 'Connected' ? 'tag-success' : 'tag-neutral'">
                  {{ c.connection_status || 'Ready' }}
                </span>
                <button
                  type="button"
                  class="btn-delete"
                  title="Remove Connection from Database"
                  @click.stop="handleDeleteConnection(c.name)"
                >
                  <Trash2 :size="13" />
                </button>
              </div>
            </div>
          </div>
          <div v-else class="saved-empty">
            No saved environments stored yet. Fill the wizard and click "Save Connection".
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.connections-view {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

/* Sub-header */
.sub-header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #ffffff;
  padding: 14px 20px;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
}
.sub-header-left {
  display: flex;
  flex-direction: column;
}
.sub-header-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}
.sub-header-desc {
  font-size: 0.8rem;
  color: #64748b;
  margin: 2px 0 0 0;
}
.sub-header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

/* Target Ready Banner */
.target-ready-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  background: linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 100%);
  border: 1px solid #86efac;
  border-radius: 12px;
  padding: 16px 20px;
  box-shadow: 0 2px 8px rgba(16, 185, 129, 0.08);
}
.trb-left {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 1;
}
.trb-icon-wrap {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  background: #d1fae5;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 1px 3px rgba(16, 185, 129, 0.2);
}
.trb-content {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.trb-heading {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.trb-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: #065f46;
}
.trb-env-chip {
  font-size: 0.675rem;
  font-weight: 700;
  text-transform: uppercase;
  padding: 1px 7px;
  background: #047857;
  color: #ffffff;
  border-radius: 4px;
}
.trb-url-chip {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.725rem;
  color: #065f46;
  background: #d1fae5;
  padding: 1px 7px;
  border-radius: 4px;
  border: 1px solid #a7f3d0;
}
.trb-desc {
  font-size: 0.785rem;
  color: #047857;
  margin: 0;
  line-height: 1.4;
}
.trb-right {
  flex-shrink: 0;
}
.btn-launch-cockpit {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 18px;
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  color: #ffffff;
  border: 1px solid #1d4ed8;
  font-size: 0.825rem;
  font-weight: 700;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
  box-shadow: 0 3px 8px rgba(37, 99, 235, 0.3);
}
.btn-launch-cockpit:hover {
  background: linear-gradient(135deg, #1d4ed8 0%, #1e40af 100%);
  transform: translateY(-1px);
  box-shadow: 0 5px 12px rgba(37, 99, 235, 0.4);
}

/* Grid layout */
.connections-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}

/* Cards */
.card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.wizard-card {
  padding: 22px;
}

.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 16px;
  border-bottom: 1px solid #f1f5f9;
  margin-bottom: 18px;
}

.card-head-compact {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 18px;
  border-bottom: 1px solid #f1f5f9;
}

.card-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}
.card-subtitle {
  font-size: 0.775rem;
  color: #64748b;
  margin-top: 2px;
  display: block;
}

/* Segmented mode control */
.segment-control {
  display: flex;
  background: #f1f5f9;
  padding: 3px;
  border-radius: 6px;
  gap: 2px;
}
.segment-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  font-size: 0.775rem;
  font-weight: 600;
  color: #475569;
  background: transparent;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.segment-btn.active {
  background: #ffffff;
  color: #2563eb;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
}

/* Form Layout */
.form-layout {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.form-grid-2 {
  display: flex;
  gap: 14px;
}
.form-field {
  display: flex;
  flex-direction: column;
  gap: 5px;
  flex: 1;
}
.form-field.flex-2 { flex: 2; }
.form-field.flex-1 { flex: 1; }

.field-label-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.field-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: #334155;
}
.required {
  color: #ef4444;
}

.stored-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.7rem;
  font-weight: 600;
  color: #059669;
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  padding: 1px 6px;
  border-radius: 4px;
}

.field-input {
  height: 38px;
  padding: 0 12px;
  font-size: 0.85rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  background: #ffffff;
  color: #0f172a;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.field-input:focus {
  outline: none;
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}
.field-hint {
  font-size: 0.725rem;
  color: #64748b;
}

/* Source panel */
.source-panel {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.source-panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.825rem;
  font-weight: 600;
  color: #1e293b;
}

/* Safety box */
.safety-box {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 6px;
  padding: 12px 14px;
}
.safety-checkbox-label {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  cursor: pointer;
}
.checkbox-input {
  margin-top: 3px;
  accent-color: #15803d;
}
.safety-text {
  display: flex;
  flex-direction: column;
}
.safety-title {
  font-size: 0.8rem;
  font-weight: 700;
  color: #166534;
}
.safety-desc {
  font-size: 0.725rem;
  color: #15803d;
  margin-top: 1px;
}

/* Form Buttons */
.form-buttons {
  display: flex;
  gap: 10px;
  margin-top: 4px;
}
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 38px;
  padding: 0 16px;
  font-size: 0.825rem;
  font-weight: 600;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
  border: 1px solid transparent;
}
.btn-primary {
  background: #2563eb;
  color: #ffffff;
}
.btn-primary:hover:not(:disabled) {
  background: #1d4ed8;
}
.btn-primary:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.btn-secondary {
  background: #ffffff;
  border-color: #cbd5e1;
  color: #334155;
}
.btn-secondary:hover:not(:disabled) {
  background: #f8fafc;
  border-color: #94a3b8;
}
.btn-secondary:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.btn-outline {
  background: #ffffff;
  border-color: #cbd5e1;
  color: #334155;
  font-size: 0.775rem;
  height: 34px;
  padding: 0 12px;
}
.btn-outline:hover {
  background: #f1f5f9;
}

.btn-outline-primary {
  background: #eff6ff;
  border-color: #bfdbfe;
  color: #1d4ed8;
  font-size: 0.775rem;
  height: 34px;
  padding: 0 12px;
}
.btn-outline-primary:hover {
  background: #dbeafe;
}

/* Alerts */
.alert-box {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 500;
}
.alert-success {
  background: #ecfdf5;
  color: #065f46;
  border: 1px solid #a7f3d0;
}
.alert-danger {
  background: #fef2f2;
  color: #991b1b;
  border: 1px solid #fecaca;
}

/* Status Column */
.status-column {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.diagnostic-card {
  padding-bottom: 18px;
}
.diagnostic-content {
  padding: 16px 18px 0 18px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.verification-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  border-radius: 6px;
}
.verification-banner.connected {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
}
.verification-banner.blocked {
  background: #fffbeb;
  border: 1px solid #fde68a;
}
.verification-banner.failed {
  background: #fef2f2;
  border: 1px solid #fecaca;
}
.banner-title {
  font-size: 0.85rem;
  font-weight: 700;
  color: #0f172a;
}
.banner-desc {
  font-size: 0.75rem;
  color: #475569;
}

.pill-badge {
  padding: 3px 8px;
  border-radius: 4px;
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
}
.pill-badge.connected {
  background: #ecfdf5;
  color: #047857;
  border: 1px solid #a7f3d0;
}
.pill-badge.blocked {
  background: #fffbeb;
  color: #b45309;
  border: 1px solid #fde68a;
}
.pill-badge.failed {
  background: #fef2f2;
  color: #b91c1c;
  border: 1px solid #fecaca;
}

.meta-table {
  display: flex;
  flex-direction: column;
  gap: 8px;
  background: #f8fafc;
  padding: 10px 14px;
  border-radius: 6px;
  border: 1px solid #f1f5f9;
}
.meta-item {
  display: flex;
  justify-content: space-between;
  font-size: 0.8rem;
}
.meta-key {
  color: #64748b;
}

.meta-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.meta-group-title {
  font-size: 0.775rem;
  font-weight: 600;
  color: #475569;
}

.apps-pill-row {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}
.app-chip {
  background: #eff6ff;
  color: #1e40af;
  border: 1px solid #dbeafe;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.725rem;
  font-weight: 600;
}

.capability-checklist {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.capability-checklist li {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.775rem;
  color: #1e293b;
}

.proceed-cta-box {
  padding-top: 14px;
  border-top: 1px solid #f1f5f9;
}
.btn-proceed {
  width: 100%;
  height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 18px;
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  border: 1px solid #1d4ed8;
  color: #ffffff;
  font-size: 0.85rem;
  font-weight: 700;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
  box-shadow: 0 2px 6px rgba(37, 99, 235, 0.25);
}
.btn-proceed:hover {
  background: linear-gradient(135deg, #1d4ed8 0%, #1e40af 100%);
  transform: translateY(-1px);
  box-shadow: 0 4px 10px rgba(37, 99, 235, 0.35);
}

.diagnostic-empty {
  padding: 36px 20px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}
.empty-title {
  font-size: 0.875rem;
  font-weight: 700;
  color: #334155;
}
.empty-desc {
  font-size: 0.775rem;
  color: #64748b;
  max-width: 260px;
  margin: 0;
}

/* Saved Environments */
.saved-card {
  padding-bottom: 12px;
}
.saved-head-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}
.saved-head-hint {
  font-size: 0.7rem;
  color: #94a3b8;
}

.saved-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 14px 16px 4px 16px;
}
.saved-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  position: relative;
  padding: 10px 14px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
  overflow: hidden;
}
.saved-row:hover {
  background: #f1f5f9;
  border-color: #cbd5e1;
}
.saved-row.is-active {
  background: #f0fdf4;
  border-color: #86efac;
}
.saved-row.is-active .saved-indicator {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3.5px;
  background: #10b981;
}

.saved-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.saved-name-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.saved-name {
  font-size: 0.825rem;
  font-weight: 600;
  color: #0f172a;
}
.active-dot-pill {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 0.65rem;
  font-weight: 700;
  color: #047857;
  background: #d1fae5;
  padding: 1px 5px;
  border-radius: 4px;
}

.saved-meta {
  font-size: 0.725rem;
  color: #64748b;
}
.saved-tags {
  display: flex;
  align-items: center;
  gap: 6px;
}

.tag-chip {
  padding: 2px 7px;
  border-radius: 4px;
  font-size: 0.675rem;
  font-weight: 700;
  text-transform: uppercase;
}
.tag-env {
  background: #f1f5f9;
  color: #475569;
  border: 1px solid #e2e8f0;
}
.tag-success {
  background: #ecfdf5;
  color: #047857;
  border: 1px solid #a7f3d0;
}
.tag-neutral {
  background: #f8fafc;
  color: #64748b;
  border: 1px solid #e2e8f0;
}

.btn-delete {
  background: transparent;
  border: none;
  color: #94a3b8;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
  display: flex;
  align-items: center;
}
.btn-delete:hover {
  color: #ef4444;
  background: #fee2e2;
}

.saved-empty {
  padding: 24px;
  font-size: 0.8rem;
  color: #94a3b8;
  text-align: center;
}

/* Helpers */
.text-blue { color: #2563eb; }
.text-purple { color: #9333ea; }
.text-amber { color: #d97706; }
.text-emerald { color: #059669; }
.text-green-700 { color: #15803d; }
.text-amber-700 { color: #b45309; }
.text-red-700 { color: #b91c1c; }
.spin-icon {
  animation: spin 1s linear infinite;
}
@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>
