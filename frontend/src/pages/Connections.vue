<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import { addToast, store } from '@/store'
import PageHeader from '@/components/PageHeader.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import ConfirmModal from '@/components/ConfirmModal.vue'
import {
  Check,
  AlertTriangle,
  ShieldAlert,
  RefreshCw,
  Plus,
  Trash2,
  Eye,
  EyeOff,
  HelpCircle,
  ArrowRight,
  Search,
  Server,
  FolderGit2,
  CheckCircle2,
  X
} from 'lucide-vue-next'

const router = useRouter()
const connections = ref([])
const activeConnectionName = ref('')
const siteSearch = ref('')
const isLoading = ref(false)
const isTesting = ref(false)
const isSaving = ref(false)
const isDeleting = ref(false)
const showSecret = ref(false)
const showKeyHelp = ref(false)
const testResult = ref(null)
const saveMessage = ref('')
const errorMessage = ref('')
const deleteTarget = ref(null)

const form = ref({
  connection_name: 'Local bench – staging copy',
  mode: 'Local',
  environment_type: 'Staging',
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

const installedApps = computed(() => {
  if (testResult.value && testResult.value.apps && Array.isArray(testResult.value.apps)) {
    return testResult.value.apps.map(a => {
      if (typeof a === 'object') return a
      return { name: a, version: testResult.value?.frappe_version || 'Installed' }
    })
  }
  return []
})

const filteredConnections = computed(() => {
  const q = siteSearch.value.trim().toLowerCase()
  if (!q) return connections.value
  return connections.value.filter(c => {
    const name = (c.connection_name || '').toLowerCase()
    const url = (c.site_url || '').toLowerCase()
    const env = (c.environment_type || '').toLowerCase()
    return name.includes(q) || url.includes(q) || env.includes(q)
  })
})

const isProductionSelected = computed(() => form.value.environment_type === 'Production')

const connectionTone = computed(() => {
  if (!testResult.value) return 'neutral'
  if (testResult.value.status === 'Connected') return 'success'
  if (testResult.value.status === 'Failed') return 'danger'
  return 'neutral'
})

const readyToContinue = computed(() => {
  return (
    Boolean(form.value.site_url && form.value.api_key) &&
    Boolean(form.value.confirmed_test_site) &&
    !isProductionSelected.value
  )
})

async function fetchConnections(autoSelect = true) {
  isLoading.value = true
  try {
    const list = await api.listConnections()
    connections.value = list || []
    store.connectionsList = connections.value

    if (connections.value.length > 0 && autoSelect) {
      const targetName = store.activeConnectionName || activeConnectionName.value
      const current =
        connections.value.find(c => c.name === targetName) ||
        connections.value.find(c => c.connection_status === 'Connected') ||
        connections.value[0]
      selectConnection(current)
    } else if (connections.value.length === 0) {
      await useLocalDefaults()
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
  store.activeConnectionName = activeConnectionName.value
  showSecret.value = false
  form.value = {
    connection_name: c.connection_name,
    mode: c.mode || 'Local',
    environment_type: c.environment_type || 'Staging',
    confirmed_test_site: Boolean(c.confirmed_test_site !== 0),
    site_url: c.site_url || 'http://pp.localhost:8004',
    site_name: c.site_name || 'pp.localhost',
    api_key: c.api_key || '',
    api_secret: '••••••••••••••••',
    verify_ssl: c.verify_ssl !== 0,
    local_bench_path: c.local_bench_path || '/home/kesav/perfproof-bench',
    git_repo_url: c.git_repo_url || '',
    git_branch: c.git_branch || 'main',
    git_token: c.git_token ? '••••••••' : '',
  }

  if (c.connection_status) {
    const rawApps = parseJsonField(c.detected_apps, [])
    testResult.value = {
      status: c.connection_status,
      user: c.connection_status === 'Connected' ? 'Verified' : '—',
      frappe_version: c.detected_frappe_version || '—',
      latency_ms: null,
      apps: Array.isArray(rawApps)
        ? rawApps.map(a =>
            typeof a === 'object' ? a : { name: a, version: c.detected_frappe_version || 'Installed' }
          )
        : [],
      error: c.last_error || '',
    }
  } else {
    testResult.value = null
  }

  saveMessage.value = ''
  errorMessage.value = c.last_error || ''
}

function createNewConnection() {
  activeConnectionName.value = ''
  showSecret.value = false
  form.value = {
    connection_name: 'New Staging Site',
    mode: 'Local',
    environment_type: 'Staging',
    confirmed_test_site: true,
    site_url: '',
    site_name: '',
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
    form.value.connection_name = 'Local bench – staging copy'
    form.value.mode = 'Local'
    form.value.environment_type = 'Staging'
    form.value.confirmed_test_site = true
    form.value.site_url = 'http://pp.localhost:8004'
    form.value.site_name = 'pp.localhost'
    form.value.local_bench_path = '/home/kesav/perfproof-bench'
    if (keys && keys.api_key) {
      form.value.api_key = keys.api_key
      form.value.api_secret = keys.api_secret
    }
    await runTestConnection()
  } catch (e) {
    errorMessage.value = e.message || 'Could not auto-fill local bench credentials.'
  }
}

async function runTestConnection() {
  if (isProductionSelected.value) {
    errorMessage.value =
      'Production sites are blocked for safety. Switch Environment to Local, Staging, or UAT before testing.'
    return
  }
  if (!form.value.site_url) {
    errorMessage.value = 'Enter the Base URL of your test site before running a connection check.'
    return
  }

  isTesting.value = true
  errorMessage.value = ''
  saveMessage.value = ''
  const startTime = Date.now()
  try {
    const res = await api.testConnectionLive(form.value, activeConnectionName.value)
    const elapsed = Date.now() - startTime
    testResult.value = {
      status: res.status || 'Connected',
      user: res.user || '—',
      frappe_version: res.frappe_version || '—',
      latency_ms: elapsed,
      apps: res.apps || [],
      error: res.error || '',
    }
    if (res.status === 'Connected') {
      saveMessage.value = 'Connection verified — site is reachable and ready.'
      addToast('ok', 'Connection verified', `${res.user || 'User'} on ${form.value.site_url}`)
    } else {
      errorMessage.value = res.error || 'Unable to authenticate against the target site.'
      addToast('warn', 'Connection failed', errorMessage.value)
    }
  } catch (e) {
    errorMessage.value = e.message || 'Connection test failed. Check URL, port, and API keys.'
    testResult.value = {
      status: 'Failed',
      latency_ms: 0,
      user: 'Unknown',
      frappe_version: 'Unknown',
      apps: [],
      error: e.message,
    }
  } finally {
    isTesting.value = false
  }
}

async function saveAndContinue() {
  if (isProductionSelected.value) {
    errorMessage.value =
      'Production sites cannot be tested. Change Environment to Staging, UAT, or Local to continue.'
    return
  }
  if (!form.value.site_url) {
    errorMessage.value = 'Base URL is required so PerfProof knows where to send test requests.'
    return
  }
  if (!form.value.confirmed_test_site) {
    errorMessage.value =
      'Please confirm this is not a production site before continuing to test data preparation.'
    return
  }

  isSaving.value = true
  errorMessage.value = ''
  try {
    const payload = { ...form.value }
    if (payload.api_secret && payload.api_secret.includes('•') && activeConnectionName.value) {
      delete payload.api_secret
    }
    const saved = await api.saveConnection(payload)
    if (saved && saved.name) {
      activeConnectionName.value = saved.name
      store.activeConnectionName = saved.name
    }
    await fetchConnections(false)
    addToast('ok', 'Site saved', `${form.value.connection_name} is active.`)
    router.push('/prerequisites')
  } catch (e) {
    errorMessage.value = e.message || 'Failed to save site configuration.'
  } finally {
    isSaving.value = false
  }
}

function requestDeleteConnection(conn, event) {
  event.stopPropagation()
  deleteTarget.value = conn
}

async function confirmDeleteConnection() {
  if (!deleteTarget.value) return
  const target = deleteTarget.value
  isDeleting.value = true
  try {
    await api.deleteConnection(target.name)
    addToast('ok', 'Site removed', `${target.connection_name} was deleted.`)
    if (activeConnectionName.value === target.name) {
      activeConnectionName.value = ''
      store.activeConnectionName = ''
    }
    deleteTarget.value = null
    await fetchConnections(true)
  } catch (e) {
    addToast('error', 'Could not delete site', e.message || 'Please try again.')
  } finally {
    isDeleting.value = false
  }
}

watch(
  () => store.activeConnectionName,
  newName => {
    if (!newName || newName === activeConnectionName.value) return
    const match = connections.value.find(c => c.name === newName)
    if (match) {
      selectConnection(match)
    }
  }
)

onMounted(() => {
  fetchConnections()
})
</script>

<template>
  <div class="page-shell">
    <div class="page">
      <PageHeader
        eyebrow="Step 1 of 4"
        title="Connect site"
        subtitle="Choose the ERPNext staging or local site you want to test. Production sites are blocked automatically."
      >
        <template #actions>
          <button type="button" class="btn btn-secondary" @click="createNewConnection">
            <Plus :size="15" />
            <span>New site</span>
          </button>
          <button type="button" class="btn btn-secondary" @click="useLocalDefaults">
            <Server :size="15" />
            <span>Use local bench</span>
          </button>
        </template>
      </PageHeader>

      <!-- Production Block Alert -->
      <div v-if="isProductionSelected" class="alert-banner is-danger" role="alert">
        <ShieldAlert :size="18" class="alert-banner-icon" />
        <div class="alert-banner-copy">
          <b>Production environments are blocked</b>
          <p>
            PerfProof creates real test records and simulates heavy concurrent traffic. Switch
            <b>Environment</b> to <b>Staging</b>, <b>UAT</b>, or <b>Local</b> so live users are never affected.
          </p>
        </div>
      </div>

      <!-- Actionable Error Alert -->
      <div v-else-if="errorMessage" class="alert-banner is-warning" role="alert">
        <AlertTriangle :size="18" class="alert-banner-icon" />
        <div class="alert-banner-copy">
          <b>Connection needs attention</b>
          <p>{{ errorMessage }}</p>
        </div>
        <button type="button" class="icon-btn" aria-label="Dismiss message" @click="errorMessage = ''">
          <X :size="15" />
        </button>
      </div>

      <div class="grid-main-side">
        <!-- Main Column -->
        <div class="stack">
          <!-- 1. Site Details Card -->
          <section class="card">
            <div class="card-head row">
              <div class="card-title-row">
                <span class="sec-num">1</span>
                <div>
                  <h2>Site details</h2>
                  <p>Enter your test site address and a System Manager API key pair.</p>
                </div>
              </div>
            </div>
            <div class="card-body">
              <div class="form-grid">
                <div class="field">
                  <label>Connection name</label>
                  <div class="input">
                    <input v-model="form.connection_name" placeholder="Local bench – staging copy" />
                  </div>
                  <div class="help">A friendly label to recognize this environment.</div>
                </div>

                <div class="field">
                  <label>Environment</label>
                  <div class="input select">
                    <select v-model="form.environment_type">
                      <option value="Staging">Staging</option>
                      <option value="Local">Local</option>
                      <option value="Development">Development</option>
                      <option value="UAT">UAT</option>
                      <option value="Production">Production (Blocked)</option>
                    </select>
                  </div>
                  <div class="help">Only non-production copies can run load tests.</div>
                </div>

                <div class="field">
                  <label>Base URL</label>
                  <div class="input mono">
                    <input v-model="form.site_url" placeholder="http://pp.localhost:8004" />
                  </div>
                  <div class="help">The browser URL you use to open this ERPNext site.</div>
                </div>

                <div class="field">
                  <label>Site name (Host header)</label>
                  <div class="input mono">
                    <input v-model="form.site_name" placeholder="pp.localhost" />
                  </div>
                  <div class="help">Needed only for multi-tenant benches.</div>
                </div>

                <div class="field">
                  <div class="label-row">
                    <label>API key</label>
                    <button
                      type="button"
                      class="link"
                      @click="showKeyHelp = !showKeyHelp"
                    >
                      {{ showKeyHelp ? 'Hide guide' : 'Where do I get keys?' }}
                    </button>
                  </div>
                  <div class="input mono">
                    <input v-model="form.api_key" placeholder="1449495e8b946cc" />
                  </div>
                </div>

                <div class="field">
                  <label>API secret</label>
                  <div class="input mono">
                    <input
                      v-model="form.api_secret"
                      :type="showSecret ? 'text' : 'password'"
                      placeholder="••••••••••••••••"
                    />
                    <button
                      v-if="form.api_secret && !form.api_secret.includes('•')"
                      type="button"
                      class="input-action-btn"
                      :title="showSecret ? 'Hide secret' : 'Show secret'"
                      @click="showSecret = !showSecret"
                    >
                      <EyeOff v-if="showSecret" :size="14" />
                      <Eye v-else :size="14" />
                    </button>
                  </div>
                  <div class="help">Stored encrypted and never displayed again after saving.</div>
                </div>
              </div>

              <div v-if="showKeyHelp" class="help-callout">
                <b>How to create an API key &amp; secret in ERPNext (takes ~1 minute):</b>
                <ol>
                  <li>Sign in to your staging ERPNext site as a System Manager.</li>
                  <li>Open <b>User</b> → select your user → scroll to <b>API Access</b>.</li>
                  <li>Click <b>Generate Keys</b> and copy both the API Key and API Secret here.</li>
                </ol>
              </div>
            </div>
          </section>

          <!-- 2. Source Code Card (Optional) -->
          <section class="card">
            <div class="card-head">
              <div class="card-title-row">
                <span class="sec-num">2</span>
                <div>
                  <h2>Source code <span class="opt">Optional</span></h2>
                  <p>Link your bench folder or Git repo so PerfProof can scan hooks and slow custom code.</p>
                </div>
              </div>
            </div>
            <div class="card-body">
              <div class="seg">
                <button
                  type="button"
                  class="seg-item"
                  :class="{ on: form.mode === 'Local' }"
                  @click="selectMode('Local')"
                >
                  <Server :size="14" />
                  <span>Local bench path</span>
                </button>
                <button
                  type="button"
                  class="seg-item"
                  :class="{ on: form.mode !== 'Local' }"
                  @click="selectMode('Remote + Git')"
                >
                  <FolderGit2 :size="14" />
                  <span>Git repository</span>
                </button>
              </div>

              <div v-if="form.mode === 'Local'" class="form-grid one" style="margin-top: 18px;">
                <div class="field">
                  <label>Bench directory</label>
                  <div class="input mono">
                    <input v-model="form.local_bench_path" placeholder="/home/kesav/perfproof-bench" />
                  </div>
                  <div class="help">The PerfProof worker must have read access to this folder.</div>
                </div>
              </div>

              <div v-else class="form-grid" style="margin-top: 18px;">
                <div class="field">
                  <label>Git repository URL</label>
                  <div class="input mono">
                    <input v-model="form.git_repo_url" placeholder="https://github.com/org/repo.git" />
                  </div>
                </div>
                <div class="field">
                  <label>Branch</label>
                  <div class="input mono">
                    <input v-model="form.git_branch" placeholder="main" />
                  </div>
                </div>
              </div>
            </div>
          </section>

          <!-- 3. Confirm Test Site Card -->
          <section
            class="card safety-card"
            :class="form.confirmed_test_site ? 'is-confirmed' : 'is-unconfirmed'"
          >
            <div class="card-head">
              <div class="card-title-row">
                <span class="sec-num">3</span>
                <div>
                  <h2>Confirm test site</h2>
                  <p>Safety check before creating test users, customers, and orders.</p>
                </div>
              </div>
            </div>
            <div class="card-body">
              <label
                class="confirm"
                @click.prevent="form.confirmed_test_site = !form.confirmed_test_site"
              >
                <span class="checkbox" :class="{ on: form.confirmed_test_site }">
                  <Check v-if="form.confirmed_test_site" :size="12" class="ic" />
                </span>
                <span>
                  <b>This is not a production site</b>
                  <span class="confirm-sub">
                    I understand PerfProof will create test Customers, Items, and Sales Orders on this site.
                  </span>
                </span>
              </label>
            </div>
          </section>
        </div>

        <!-- Side Column -->
        <div class="stack">
          <!-- Connection Status Card -->
          <section class="card">
            <div class="card-head row">
              <h2>Connection</h2>
              <StatusBadge :tone="connectionTone">
                {{ testResult?.status === 'Connected' ? 'Connected' : testResult?.status === 'Failed' ? 'Failed' : 'Not tested' }}
              </StatusBadge>
            </div>

            <dl class="kv">
              <div>
                <dt>Response time</dt>
                <dd class="num">
                  {{
                    testResult?.latency_ms !== null && testResult?.latency_ms !== undefined
                      ? `${testResult.latency_ms} ms`
                      : '—'
                  }}
                </dd>
              </div>
              <div>
                <dt>Frappe</dt>
                <dd class="mono">{{ testResult?.frappe_version || '—' }}</dd>
              </div>
              <div>
                <dt>Signed in as</dt>
                <dd>{{ testResult?.user || '—' }}</dd>
              </div>
              <div>
                <dt>Source code</dt>
                <dd>
                  {{
                    form.mode === 'Local'
                      ? 'Linked · local bench'
                      : form.git_repo_url
                        ? 'Linked · Git repo'
                        : 'Not linked'
                  }}
                </dd>
              </div>
            </dl>

            <div class="card-sub">Installed apps</div>
            <table v-if="installedApps.length" class="mini">
              <tbody>
                <tr v-for="app in installedApps" :key="app.name">
                  <td class="mono">{{ app.name }}</td>
                  <td class="mono r muted">{{ app.version }}</td>
                </tr>
              </tbody>
            </table>
            <div v-else class="small muted" style="padding: 8px 22px 14px;">
              Click <b>Test connection</b> to detect installed apps.
            </div>

            <div
              v-if="isTesting || isSaving"
              class="card-body"
              style="padding-top: 12px; padding-bottom: 12px; border-top: 1px solid var(--divider);"
            >
              <div class="proc-panel" style="padding: 10px 12px; gap: 8px;">
                <div class="proc-title" style="font-size: 12.5px;">
                  <span class="proc-spinner"></span>
                  <span>
                    {{
                      isSaving
                        ? 'Saving connection & verifying target site...'
                        : 'Checking target URL, API credentials & installed apps...'
                    }}
                  </span>
                </div>
              </div>
            </div>

            <div class="card-foot">
              <button
                type="button"
                class="btn btn-secondary btn-sm w100"
                :disabled="isTesting || isSaving || isProductionSelected"
                @click="runTestConnection"
              >
                <RefreshCw :size="14" :class="{ 'pp-spin': isTesting }" />
                <span>{{ isTesting ? 'Verifying connection...' : 'Test connection' }}</span>
              </button>
            </div>
          </section>

          <!-- Readiness Checklist Card -->
          <section class="card">
            <div class="card-head">
              <h2>Before you continue</h2>
            </div>
            <ul class="checklist">
              <li>
                <span class="chk-badge" :class="form.site_url && form.api_key ? 'ok' : 'warn'">
                  <Check v-if="form.site_url && form.api_key" :size="11" />
                  <span v-else>!</span>
                </span>
                <span>Site URL &amp; API key entered</span>
              </li>
              <li>
                <span class="chk-badge" :class="testResult?.status === 'Connected' ? 'ok' : 'warn'">
                  <Check v-if="testResult?.status === 'Connected'" :size="11" />
                  <span v-else>!</span>
                </span>
                <span>Connection tested</span>
              </li>
              <li>
                <span class="chk-badge" :class="form.confirmed_test_site && !isProductionSelected ? 'ok' : 'warn'">
                  <Check v-if="form.confirmed_test_site && !isProductionSelected" :size="11" />
                  <span v-else>!</span>
                </span>
                <span>Non-production site confirmed</span>
              </li>
            </ul>
          </section>

          <!-- Saved Sites Card -->
          <section class="card">
            <div class="card-head row">
              <h2>Saved sites</h2>
              <button type="button" class="btn btn-secondary btn-sm" @click="createNewConnection">
                <Plus :size="14" />
                <span>Add</span>
              </button>
            </div>

            <div v-if="connections.length > 3" style="padding: 10px 12px 0;">
              <div class="input" style="height: 32px;">
                <Search :size="13" class="muted" />
                <input v-model="siteSearch" placeholder="Filter saved sites..." />
              </div>
            </div>

            <ul v-if="filteredConnections.length" class="list">
              <li
                v-for="c in filteredConnections"
                :key="c.name"
                class="site-list-item"
                :class="{ sel: activeConnectionName === c.name }"
                @click="selectConnection(c)"
              >
                <span
                  class="dot"
                  :class="c.connection_status === 'Connected' ? 'dot-green' : 'dot-gray'"
                ></span>
                <div>
                  <div class="t-main">{{ c.connection_name }}</div>
                  <div class="mono small muted">{{ (c.site_url || '').replace(/^https?:\/\//, '') }}</div>
                </div>
                <span class="tag">{{ c.environment_type || 'Staging' }}</span>
                <button
                  type="button"
                  class="icon-btn site-del-btn"
                  title="Remove saved site"
                  @click="requestDeleteConnection(c, $event)"
                >
                  <Trash2 :size="13" />
                </button>
              </li>
            </ul>
            <div v-else class="small muted" style="padding: 16px 20px; text-align: center;">
              {{ siteSearch ? 'No matching sites.' : 'No saved sites yet.' }}
            </div>
          </section>
        </div>
      </div>
    </div>

    <!-- Sticky Footer Bar -->
    <footer class="footbar">
      <div class="footbar-inner">
        <div class="foot-left">
          <span class="muted">Step 1 of 4</span>
          <span v-if="isSaving" class="small muted" style="display: inline-flex; align-items: center; gap: 6px;">
            <span class="proc-spinner"></span>
            Saving &amp; verifying connection...
          </span>
          <span v-else-if="saveMessage" class="small" style="color: var(--green); display: inline-flex; align-items: center; gap: 6px;">
            <CheckCircle2 :size="14" />
            {{ saveMessage }}
          </span>
          <span v-else-if="isProductionSelected" class="foot-warn">
            Production environment blocked
          </span>
        </div>
        <div class="foot-right">
          <button
            type="button"
            class="btn btn-primary"
            :disabled="isSaving || !readyToContinue"
            @click="saveAndContinue"
          >
            <span>{{ isSaving ? 'Saving...' : 'Save and continue' }}</span>
            <ArrowRight :size="15" />
          </button>
        </div>
      </div>
    </footer>

    <!-- Delete Confirmation Modal -->
    <ConfirmModal
      :open="Boolean(deleteTarget)"
      title="Remove saved site?"
      :description="`PerfProof will remove '${deleteTarget?.connection_name || ''}' from your saved connections.`"
      reason="This only deletes the saved connection settings in PerfProof — your ERPNext site and its data are not touched."
      confirm-text="Remove site"
      variant="danger"
      :loading="isDeleting"
      @confirm="confirmDeleteConnection"
      @cancel="deleteTarget = null"
    />
  </div>
</template>
