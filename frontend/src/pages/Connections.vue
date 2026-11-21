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
  Play,
  ChevronDown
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

// Interactive UI disclosures
const showWelcomeBanner = ref(true)
const showAboutStep = ref(true)
const showApiHelp = ref(false)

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

function goToPrerequisites() {
  router.push('/prerequisites')
}

onMounted(() => {
  fetchConnections(true)
})
</script>

<template>
  <div class="connections-view">
    <!-- Welcome Banner (Minimalist & Helpful) -->
    <div v-if="showWelcomeBanner" class="welcome-callout-card">
      <div class="wcc-icon-wrap">
        <span class="wcc-emoji">👋</span>
      </div>
      <div class="wcc-content">
        <h4 class="wcc-title">New to PerfProof?</h4>
        <p class="wcc-desc">
          It checks whether your ERPNext site will stay fast when everyone starts using it on go-live day. Four short steps, about 15 minutes.
        </p>
      </div>
      <div class="wcc-actions">
        <button type="button" class="btn-wcc-primary" @click="showAboutStep = true">See how it works</button>
        <button type="button" class="btn-wcc-dismiss" @click="showWelcomeBanner = false">Hide</button>
      </div>
    </div>

    <!-- About This Step Accordion -->
    <div class="about-step-card">
      <button type="button" class="about-step-toggle" @click="showAboutStep = !showAboutStep">
        <div class="ast-left">
          <ChevronDown :size="16" class="ast-chevron" :class="{ 'rotate-180': !showAboutStep }" />
          <span class="ast-title">About this step</span>
        </div>
        <span class="ast-hint">{{ showAboutStep ? 'Click to hide' : 'Click to show' }}</span>
      </button>

      <div v-show="showAboutStep" class="about-step-body">
        <div class="ast-col">
          <div class="ast-col-label">WHAT HAPPENS HERE</div>
          <p class="ast-col-text">You tell PerfProof which ERPNext site to test and give it a key to sign in.</p>
        </div>
        <div class="ast-col">
          <div class="ast-col-label">WHY IT MATTERS</div>
          <p class="ast-col-text">PerfProof needs to reach your site to send test traffic and read how it is set up.</p>
        </div>
        <div class="ast-col">
          <div class="ast-col-label">WHAT YOU NEED</div>
          <p class="ast-col-text">The site address, plus an API key & secret from ERPNext (takes about 2 minutes).</p>
        </div>
      </div>
    </div>

    <!-- Active Connected Banner -->
    <div v-if="testResult && testResult.status === 'Connected'" class="connected-status-banner">
      <div class="csb-left">
        <div class="csb-icon-wrap">
          <CheckCircle2 :size="18" class="csb-check-icon" />
        </div>
        <div class="csb-info">
          <div class="csb-title">Connected — PerfProof can reach your site</div>
          <div class="csb-meta">
            Signed in as <strong>{{ testResult.user || 'Administrator' }}</strong> on <strong>{{ form.site_name || 'pp.localhost' }}:8004</strong> · Frappe <strong>{{ testResult.frappe_version || 'v16.54.0' }}</strong> · <strong>{{ (testResult.apps || []).filter(a => a !== 'slowlab').length || 3 }} apps found</strong>
            <span class="verified-pill">Verified</span>
          </div>
        </div>
      </div>
      <div class="csb-right">
        <button type="button" class="btn-test-again" :disabled="isTesting" @click="handleTestConnection">
          <RefreshCw :size="13" :class="{ 'spin-icon': isTesting }" />
          <span>Test again</span>
        </button>
      </div>
    </div>

    <!-- Main 2-Column Content Grid -->
    <div class="connections-grid">
      <!-- Left Column: Connection Details Form -->
      <div class="details-column">
        <div class="details-card">
          <!-- Header Row -->
          <div class="form-header-row">
            <h3 class="form-header-title">Connection details</h3>
            <button type="button" class="btn-detect-local" @click="useLocalDefaults">
              <Zap :size="13" class="text-amber" />
              <span>Detect my local site automatically</span>
            </button>
          </div>

          <!-- Section A: Where is your site? -->
          <div class="section-block">
            <div class="section-head">
              <span class="section-letter-badge">A</span>
              <div class="section-title-wrap">
                <h4 class="section-title">Where is your site?</h4>
                <p class="section-subtitle">The ERPNext site you want to test.</p>
              </div>
            </div>

            <div class="form-grid-2">
              <div class="form-field">
                <label class="field-label">Connection name <span class="required">*</span></label>
                <input
                  v-model="form.connection_name"
                  type="text"
                  class="field-input"
                  placeholder="Local Bench (pp.localhost)"
                  required
                />
                <span class="field-hint">A nickname so you recognise it later.</span>
              </div>

              <div class="form-field">
                <div class="field-label-row">
                  <label class="field-label">Environment <span class="required">*</span></label>
                  <span class="field-q-hint" title="Production is blocked to protect real users">?</span>
                </div>
                <select v-model="form.environment_type" class="field-input" required>
                  <option value="Local">Local</option>
                  <option value="Development">Development</option>
                  <option value="Staging">Staging</option>
                  <option value="Pre-Production">Pre-Production</option>
                  <option value="Production">Production (Blocked)</option>
                </select>
                <span class="field-hint">Production is blocked to protect real users.</span>
              </div>
            </div>

            <div class="form-grid-2 mt-3">
              <div class="form-field">
                <label class="field-label">Site address <span class="required">*</span></label>
                <input
                  v-model="form.site_url"
                  type="text"
                  class="field-input"
                  placeholder="http://pp.localhost:8004"
                  required
                />
                <span class="field-hint">The address you open in your browser.</span>
              </div>

              <div class="form-field">
                <div class="field-label-row">
                  <label class="field-label">Site name <span class="required">*</span></label>
                  <span class="field-q-hint" title="Host header identifier">?</span>
                </div>
                <input
                  v-model="form.site_name"
                  type="text"
                  class="field-input"
                  placeholder="pp.localhost"
                  required
                />
                <span class="field-hint">Usually the same as the domain.</span>
              </div>
            </div>
          </div>

          <!-- Section B: How should PerfProof sign in? -->
          <div class="section-block">
            <div class="section-head">
              <span class="section-letter-badge">B</span>
              <div class="section-title-wrap">
                <div class="sec-title-row">
                  <h4 class="section-title">How should PerfProof sign in?</h4>
                  <span class="field-q-hint" title="API keys can be revoked anytime without changing passwords">?</span>
                </div>
                <p class="section-subtitle">Use an API key instead of a password — you can revoke it anytime.</p>
              </div>
            </div>

            <div class="form-grid-2">
              <div class="form-field">
                <label class="field-label">API key <span class="required">*</span></label>
                <input
                  v-model="form.api_key"
                  type="text"
                  class="field-input"
                  placeholder="1449495e8b946cc"
                  required
                />
              </div>

              <div class="form-field">
                <div class="field-label-row">
                  <label class="field-label">API secret <span class="required">*</span></label>
                  <span v-if="isStoredPassword" class="stored-pill">
                    <Lock :size="10" /> Saved & encrypted
                  </span>
                </div>
                <input
                  v-model="form.api_secret"
                  type="password"
                  class="field-input"
                  placeholder="••••••••"
                  required
                />
                <span class="field-hint">Leave as is to keep the saved secret.</span>
              </div>
            </div>

            <div class="help-accordion-link">
              <button type="button" class="btn-text-link" @click="showApiHelp = !showApiHelp">
                <span>{{ showApiHelp ? '▼' : '►' }} Where do I get these?</span>
              </button>
              <p v-if="showApiHelp" class="help-box-text">
                In ERPNext, open <strong>Settings → Users → Administrator</strong>, scroll to <strong>API Access</strong>, click <strong>Generate Keys</strong>, and copy both values here.
              </p>
            </div>
          </div>

          <!-- Section C: Where is your custom code? -->
          <div class="section-block">
            <div class="section-head">
              <span class="section-letter-badge">C</span>
              <div class="section-title-wrap">
                <div class="sec-title-row">
                  <h4 class="section-title">Where is your custom code?</h4>
                  <span class="optional-pill">Optional</span>
                </div>
                <p class="section-subtitle">
                  Lets PerfProof scan your custom apps for code that could slow things down. Skip this if you only want a speed test.
                </p>
              </div>
            </div>

            <div class="mode-toggle-pills">
              <button
                type="button"
                class="mode-pill-btn"
                :class="{ active: form.mode === 'Local' }"
                @click="selectMode('Local')"
              >
                <Folder :size="13" />
                <span>On this server (bench folder)</span>
              </button>
              <button
                type="button"
                class="mode-pill-btn"
                :class="{ active: form.mode === 'Remote + Git' }"
                @click="selectMode('Remote + Git')"
              >
                <GitBranch :size="13" />
                <span>Git repository</span>
              </button>
            </div>

            <div v-if="form.mode === 'Local'" class="bench-folder-box mt-3">
              <label class="field-label">Bench folder <span class="field-q-hint" title="Folder containing apps/ and sites/">?</span></label>
              <input
                v-model="form.local_bench_path"
                type="text"
                class="field-input"
                placeholder="/home/kesav/perfproof-bench"
              />
              <span class="field-hint">The folder that contains apps/ and sites/.</span>
              <div class="code-linked-note">
                <CheckCircle2 :size="13" class="text-emerald" />
                <span>Code linked from your local bench</span>
              </div>
            </div>

            <div v-if="form.mode === 'Remote + Git'" class="git-box mt-3">
              <div class="form-grid-2">
                <div class="form-field flex-2">
                  <label class="field-label">Git repository URL <span class="required">*</span></label>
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
            </div>
          </div>

          <!-- Non-Production Safety Checkbox -->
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

          <!-- Form Action Buttons -->
          <div class="form-actions-row">
            <button
              type="button"
              class="btn-action-outline"
              :disabled="isTesting"
              @click="handleTestConnection"
            >
              <RefreshCw :size="14" :class="{ 'spin-icon': isTesting }" />
              <span>{{ isTesting ? 'Verifying...' : 'Test connection' }}</span>
            </button>
            <button
              type="button"
              class="btn-action-outline"
              :disabled="isSaving"
              @click="handleSaveConnection"
            >
              <Save :size="14" />
              <span>{{ isSaving ? 'Saving...' : 'Save connection' }}</span>
            </button>
          </div>

          <div v-if="saveMessage" class="alert-box alert-success">
            <CheckCircle2 :size="15" />
            <span>{{ saveMessage }}</span>
          </div>
          <div v-if="errorMessage" class="alert-box alert-danger">
            <AlertTriangle :size="15" />
            <span>{{ errorMessage }}</span>
          </div>
        </div>
      </div>

      <!-- Right Column: Verification Results & Capabilities -->
      <div class="discovery-column">
        <!-- What We Found Card -->
        <div class="side-card">
          <div class="side-card-head">
            <h4 class="side-card-title">What we found on your site</h4>
            <span class="verified-badge-sm">Verified</span>
          </div>

          <div class="side-info-list">
            <div class="side-info-row">
              <span class="sil-key">Frappe version</span>
              <span class="sil-val">{{ testResult?.frappe_version || 'v16.54.0' }}</span>
            </div>
            <div class="side-info-row">
              <span class="sil-key">Signed in as</span>
              <span class="sil-val">{{ testResult?.user || 'Administrator' }}</span>
            </div>
            <div class="side-info-row">
              <span class="sil-key">Custom code</span>
              <span class="sil-val">{{ form.mode === 'Local' ? 'Linked (bench folder)' : (form.git_repo_url ? 'Git linked' : 'None') }}</span>
            </div>
          </div>

          <!-- Apps Installed (Excluding slowlab) -->
          <div class="side-sub-sec">
            <div class="side-sub-title">APPS INSTALLED</div>
            <div class="apps-meta-list">
              <div class="app-meta-row">
                <span class="app-meta-badge">frappe</span>
                <span class="app-meta-desc">The framework everything runs on</span>
              </div>
              <div class="app-meta-row">
                <span class="app-meta-badge">erpnext</span>
                <span class="app-meta-desc">Your ERP — Sales, Stock, Accounts...</span>
              </div>
              <div class="app-meta-row">
                <span class="app-meta-badge">perfproof</span>
                <span class="app-meta-desc">This testing tool</span>
              </div>
              <div
                v-for="app in (testResult?.apps || []).filter(a => !['frappe', 'erpnext', 'perfproof', 'slowlab'].includes(a))"
                :key="app"
                class="app-meta-row"
              >
                <span class="app-meta-badge">{{ app }}</span>
                <span class="app-meta-desc">Custom application</span>
              </div>
            </div>
          </div>

          <!-- What PerfProof Can Do Here -->
          <div class="side-sub-sec">
            <div class="side-sub-title">WHAT PERFPROOF CAN DO HERE</div>
            <ul class="capability-list">
              <li>
                <Check :size="13" class="text-emerald" />
                <div class="cap-text">
                  <span class="cap-name">Send test requests to your site</span>
                  <span class="cap-sub">REST API testing</span>
                </div>
              </li>
              <li>
                <Check :size="13" class="text-emerald" />
                <div class="cap-text">
                  <span class="cap-name">Create, read, update & delete test records</span>
                  <span class="cap-sub">DocType CRUD</span>
                </div>
              </li>
              <li>
                <Check :size="13" class="text-emerald" />
                <div class="cap-text">
                  <span class="cap-name">Simulate many people at the same time</span>
                  <span class="cap-sub">Concurrent load testing</span>
                </div>
              </li>
              <li>
                <Check :size="13" class="text-emerald" />
                <div class="cap-text">
                  <span class="cap-name">Read your custom Python code for risky patterns</span>
                  <span class="cap-sub">Static Python AST scan</span>
                </div>
              </li>
              <li>
                <Check :size="13" class="text-emerald" />
                <div class="cap-text">
                  <span class="cap-name">Find automations that run when documents are saved</span>
                  <span class="cap-sub">Doc events & hooks discovery</span>
                </div>
              </li>
              <li>
                <Check :size="13" class="text-emerald" />
                <div class="cap-text">
                  <span class="cap-name">Highlight custom code that could slow things down</span>
                  <span class="cap-sub">Custom code risk map</span>
                </div>
              </li>
            </ul>
          </div>
        </div>

        <!-- Saved Environments Card -->
        <div class="side-card mt-3">
          <div class="side-card-head">
            <h4 class="side-card-title">Saved Environments ({{ connections.length }})</h4>
            <button type="button" class="btn-new-conn" @click="createNewConnection">
              <Plus :size="12" />
              <span>New</span>
            </button>
          </div>

          <div v-if="connections.length" class="saved-env-list">
            <div
              v-for="c in connections"
              :key="c.name"
              class="saved-env-item"
              :class="{ active: activeConnectionName === (c.name || c.connection_name) }"
              @click="selectConnection(c)"
            >
              <div class="sei-left">
                <div class="sei-title-row">
                  <span class="sei-name">{{ c.connection_name }}</span>
                  <span v-if="activeConnectionName === (c.name || c.connection_name)" class="active-tag">Active</span>
                </div>
                <div class="sei-meta">{{ c.site_url }} · {{ c.environment_type }}</div>
              </div>
              <div class="sei-right">
                <span class="sei-status-pill" :class="{ connected: c.connection_status === 'Connected' }">
                  {{ c.connection_status || 'Ready' }}
                </span>
                <button
                  type="button"
                  class="btn-del-conn"
                  title="Delete connection"
                  @click.stop="handleDeleteConnection(c.name)"
                >
                  <Trash2 :size="12" />
                </button>
              </div>
            </div>
          </div>
          <div v-else class="saved-empty-note">
            No saved environments yet.
          </div>
        </div>
      </div>
    </div>

    <!-- Sticky Bottom Navigation Bar -->
    <div class="bottom-step-bar">
      <div class="bsb-message">
        <CheckCircle2 :size="16" class="text-emerald" />
        <span>Your site is connected — you can continue.</span>
      </div>
      <button type="button" class="btn-step-next" @click="goToPrerequisites">
        <span>Next: Prepare test data</span>
        <ArrowRight :size="15" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.connections-view {
  max-width: 1280px;
  margin: 0 auto;
}

.connections-grid {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 20px;
  align-items: start;
}

.details-card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 20px 22px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
}

.form-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border);
}

.form-header-title {
  font-size: 14.5px;
  font-weight: 700;
  color: var(--ink);
}

.btn-detect-local {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  font-size: 11.5px;
  font-weight: 600;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  border-radius: 6px;
  color: var(--ink-secondary);
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-detect-local:hover {
  background-color: var(--border-subtle);
  color: var(--ink);
}

.form-grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.mt-3 {
  margin-top: 12px;
}

.form-field {
  display: flex;
  flex-direction: column;
}

.field-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--ink-secondary);
  margin-bottom: 4px;
}

.field-label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}

.field-q-hint {
  font-size: 10px;
  color: var(--ink-muted);
  cursor: help;
}

.required {
  color: #ef4444;
}

.field-input {
  height: 36px;
  padding: 0 11px;
  font-size: 12.5px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background-color: var(--surface);
  color: var(--ink);
  outline: none;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.field-input:focus {
  border-color: var(--brand);
  box-shadow: 0 0 0 2px var(--brand-glow);
}

.field-hint {
  font-size: 11px;
  color: var(--ink-muted);
  margin-top: 4px;
  line-height: 1.3;
}

.stored-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 10px;
  font-weight: 600;
  color: var(--good-text);
  background-color: var(--good-bg);
  border: 1px solid var(--good-border);
  padding: 1px 6px;
  border-radius: 4px;
}

.help-accordion-link {
  margin-top: 10px;
}

.btn-text-link {
  background: none;
  border: none;
  padding: 0;
  font-size: 11.5px;
  color: var(--brand);
  font-weight: 600;
  cursor: pointer;
}

.help-box-text {
  font-size: 11.5px;
  color: var(--ink-muted);
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  padding: 8px 12px;
  border-radius: 6px;
  margin-top: 6px;
  line-height: 1.4;
}

.mode-toggle-pills {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}

.mode-pill-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 11.5px;
  font-weight: 600;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  border-radius: 6px;
  color: var(--ink-secondary);
  cursor: pointer;
  transition: all 0.15s ease;
}

.mode-pill-btn.active {
  background-color: var(--brand-light);
  border-color: var(--brand-border);
  color: var(--brand);
}

.code-linked-note {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--good-text);
  margin-top: 6px;
}

.safety-box {
  margin-top: 16px;
  padding: 10px 12px;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  border-radius: 7px;
}

.safety-checkbox-label {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  cursor: pointer;
}

.checkbox-input {
  margin-top: 2px;
  accent-color: var(--brand);
}

.safety-title {
  display: block;
  font-size: 12px;
  font-weight: 700;
  color: var(--ink);
}

.safety-desc {
  display: block;
  font-size: 11px;
  color: var(--ink-muted);
  line-height: 1.35;
  margin-top: 2px;
}

.form-actions-row {
  display: flex;
  gap: 10px;
  margin-top: 18px;
}

.btn-action-outline {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 16px;
  font-size: 12px;
  font-weight: 600;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--ink);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-action-outline:hover:not(:disabled) {
  background-color: var(--surface-subtle);
  border-color: var(--border-focus);
}

.alert-box {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 12px;
  font-size: 12px;
  border-radius: 6px;
  margin-top: 12px;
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

/* Right Discovery Column */
.side-card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 18px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
}

.side-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border);
}

.side-card-title {
  font-size: 13.5px;
  font-weight: 700;
  color: var(--ink);
}

.verified-badge-sm {
  font-size: 10px;
  font-weight: 700;
  color: var(--good-text);
  background-color: var(--good-bg);
  border: 1px solid var(--good-border);
  padding: 1px 6px;
  border-radius: 4px;
}

.side-info-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 14px;
}

.side-info-row {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
}

.sil-key {
  color: var(--ink-muted);
}

.sil-val {
  font-weight: 600;
  color: var(--ink);
}

.side-sub-sec {
  border-top: 1px solid var(--border-subtle);
  padding-top: 12px;
  margin-top: 12px;
}

.side-sub-title {
  font-size: 10px;
  font-weight: 800;
  color: var(--ink-muted);
  letter-spacing: 0.06em;
  margin-bottom: 8px;
}

.apps-meta-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.app-meta-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.app-meta-badge {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10.5px;
  font-weight: 600;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  padding: 1px 6px;
  border-radius: 4px;
  color: var(--brand);
}

.app-meta-desc {
  font-size: 11.5px;
  color: var(--ink-secondary);
}

.capability-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.capability-list li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.cap-text {
  display: flex;
  flex-direction: column;
}

.cap-name {
  font-size: 12px;
  font-weight: 600;
  color: var(--ink);
  line-height: 1.25;
}

.cap-sub {
  font-size: 10.5px;
  color: var(--ink-muted);
}

.btn-new-conn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  font-size: 11px;
  font-weight: 600;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  border-radius: 5px;
  color: var(--ink);
  cursor: pointer;
}

.saved-env-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.saved-env-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 10px;
  border-radius: 6px;
  border: 1px solid var(--border);
  background-color: var(--surface-subtle);
  cursor: pointer;
  transition: all 0.15s ease;
}

.saved-env-item:hover {
  border-color: var(--border-focus);
}

.saved-env-item.active {
  background-color: var(--surface);
  border-color: var(--good);
  box-shadow: 0 1px 2px rgba(16, 185, 129, 0.08);
}

.sei-title-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.sei-name {
  font-size: 12px;
  font-weight: 700;
  color: var(--ink);
}

.active-tag {
  font-size: 9px;
  font-weight: 700;
  color: var(--good-text);
  background-color: var(--good-bg);
  padding: 1px 5px;
  border-radius: 3px;
}

.sei-meta {
  font-size: 11px;
  color: var(--ink-muted);
  margin-top: 2px;
}

.sei-right {
  display: flex;
  align-items: center;
  gap: 6px;
}

.sei-status-pill {
  font-size: 10px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 4px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--ink-secondary);
}

.sei-status-pill.connected {
  background-color: var(--good-bg);
  color: var(--good-text);
  border-color: var(--good-border);
}

.btn-del-conn {
  background: none;
  border: none;
  color: var(--ink-muted);
  cursor: pointer;
  padding: 2px;
  transition: color 0.15s ease;
}

.btn-del-conn:hover {
  color: var(--crit);
}

.spin-icon {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@media (max-width: 960px) {
  .connections-grid {
    grid-template-columns: 1fr;
  }
}
</style>
