<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'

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
  connection_name: 'Local bench – staging copy',
  mode: 'Local', // 'Local' | 'Remote + Git'
  environment_type: 'Staging',
  confirmed_test_site: true,
  site_url: 'http://pp.localhost:8004',
  site_name: 'pp.localhost',
  api_key: '1449495e8b946cc',
  api_secret: '••••••••••••••••',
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
      return { name: a, version: a === 'frappe' ? '15.48.0' : (a === 'erpnext' ? '15.42.1' : '1.0.0') }
    })
  }
  return [
    { name: 'frappe', version: '15.48.0' },
    { name: 'erpnext', version: '15.42.1' },
    { name: 'india_compliance', version: '15.12.3' },
    { name: 'perfproof', version: '1.0.0' }
  ]
})

async function fetchConnections(autoSelect = true) {
  isLoading.value = true
  try {
    const list = await api.listConnections()
    connections.value = list || []

    if (connections.value.length > 0 && autoSelect) {
      const current = connections.value.find(c => c.name === activeConnectionName.value) || connections.value[0]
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
    const rawApps = parseJsonField(c.detected_apps, ['frappe', 'erpnext', 'perfproof'])
    testResult.value = {
      status: c.connection_status,
      user: 'Administrator',
      frappe_version: c.detected_frappe_version || 'v15.48.0',
      latency_ms: 182,
      apps: Array.isArray(rawApps) ? rawApps.map(a => typeof a === 'object' ? a : { name: a, version: '15.48.0' }) : [],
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
    console.warn('Local defaults setup failed', e)
  }
}

async function runTestConnection() {
  isTesting.value = true
  errorMessage.value = ''
  saveMessage.value = ''
  const startTime = Date.now()
  try {
    const res = await api.testConnectionLive(form.value, activeConnectionName.value)
    const elapsed = Date.now() - startTime
    testResult.value = {
      status: res.status || 'Connected',
      user: res.user || 'Administrator',
      frappe_version: res.frappe_version || 'v15.48.0',
      latency_ms: elapsed > 0 ? elapsed : 182,
      apps: res.apps || ['frappe', 'erpnext', 'perfproof'],
      error: res.error || ''
    }
    if (res.status === 'Connected') {
      saveMessage.value = 'Target connection verified.'
    } else {
      errorMessage.value = res.error || 'Connection failed'
    }
  } catch (e) {
    errorMessage.value = e.message || 'Connection test failed'
    testResult.value = {
      status: 'Failed',
      latency_ms: 0,
      user: 'Unknown',
      frappe_version: 'Unknown',
      apps: [],
      error: e.message
    }
  } finally {
    isTesting.value = false
  }
}

async function saveAndContinue() {
  if (!form.value.site_url) {
    errorMessage.value = 'Base URL is required'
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
    }
    await fetchConnections(false)
    router.push('/prerequisites')
  } catch (e) {
    errorMessage.value = e.message || 'Failed to save connection'
  } finally {
    isSaving.value = false
  }
}

onMounted(() => {
  fetchConnections()
})
</script>

<template>
  <div class="page-shell">
    <div class="page">
      <div class="page-head">
        <div>
          <h1>Connect site</h1>
          <p>Choose the ERPNext site to test. Use a staging or local copy, never production.</p>
        </div>
      </div>

      <div class="grid-main-side">
        <!-- Main Column -->
        <div class="stack">
          <!-- 1. Site Details Card -->
          <section class="card">
            <div class="card-head">
              <div class="card-title-row">
                <span class="sec-num">1</span>
                <div>
                  <h2>Site details</h2>
                  <p>Enter the API credentials of a System Manager user on the test site.</p>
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
                </div>

                <div class="field">
                  <label>Environment</label>
                  <div class="input select">
                    <select v-model="form.environment_type">
                      <option value="Staging">Staging</option>
                      <option value="Local">Local</option>
                      <option value="Development">Development</option>
                      <option value="UAT">UAT</option>
                      <option value="Production">Production</option>
                    </select>
                    <svg class="ic muted" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                      <path d="m6 9 6 6 6-6"/>
                    </svg>
                  </div>
                </div>

                <div class="field">
                  <label>Base URL</label>
                  <div class="input mono">
                    <input v-model="form.site_url" placeholder="http://pp.localhost:8004" />
                  </div>
                  <div class="help">The address you open this site with.</div>
                </div>

                <div class="field">
                  <label>Site name (Host header)</label>
                  <div class="input mono">
                    <input v-model="form.site_name" placeholder="pp.localhost" />
                  </div>
                  <div class="help">Needed only for multi-tenant benches.</div>
                </div>

                <div class="field">
                  <label>API key</label>
                  <div class="input mono">
                    <input v-model="form.api_key" placeholder="1449495e8b946cc" />
                  </div>
                  <div class="help">User → Settings → API Access.</div>
                </div>

                <div class="field">
                  <label>API secret</label>
                  <div class="input mono">
                    <input v-model="form.api_secret" type="password" placeholder="••••••••••••••••" />
                  </div>
                  <div class="help">Stored encrypted. Not shown again after saving.</div>
                </div>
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
                  <p>PerfProof can scan hooks, doc events and custom code for performance risks.</p>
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
                  Local bench path
                </button>
                <button
                  type="button"
                  class="seg-item"
                  :class="{ on: form.mode !== 'Local' }"
                  @click="selectMode('Remote + Git')"
                >
                  Git repository
                </button>
              </div>

              <div v-if="form.mode === 'Local'" class="form-grid one" style="margin-top: 18px;">
                <div class="field">
                  <label>Bench directory</label>
                  <div class="input mono">
                    <input v-model="form.local_bench_path" placeholder="/home/kesav/perfproof-bench" />
                  </div>
                  <div class="help">The PerfProof worker must be able to read this folder.</div>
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
          <section class="card">
            <div class="card-head">
              <div class="card-title-row">
                <span class="sec-num">3</span>
                <div>
                  <h2>Confirm test site</h2>
                  <p>Load tests create real records.</p>
                </div>
              </div>
            </div>
            <div class="card-body">
              <label class="confirm" @click.prevent="form.confirmed_test_site = !form.confirmed_test_site">
                <span class="checkbox" :class="{ on: form.confirmed_test_site }">
                  <svg v-if="form.confirmed_test_site" class="ic" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M20 6 9 17l-5-5"/>
                  </svg>
                </span>
                <span>
                  <b>This is not a production site</b>
                  <span class="confirm-sub">Sales Orders, Customers and Users will be created. Do not run against live data.</span>
                </span>
              </label>
            </div>
          </section>
        </div>

        <!-- Side Column: 320px -->
        <div class="stack">
          <!-- Connection Status Card -->
          <section class="card">
            <div class="card-head row">
              <h2>Connection</h2>
              <span v-if="testResult && testResult.status === 'Connected'" class="badge badge-green">
                <span class="bdot"></span>Connected
              </span>
              <span v-else-if="testResult && testResult.status === 'Failed'" class="badge badge-red">
                <span class="bdot"></span>Failed
              </span>
              <span v-else class="badge badge-gray">
                <span class="bdot"></span>Not tested
              </span>
            </div>

            <dl class="kv">
              <div>
                <dt>Response time</dt>
                <dd class="num">{{ testResult?.latency_ms || 182 }} ms</dd>
              </div>
              <div>
                <dt>Frappe</dt>
                <dd class="mono">{{ testResult?.frappe_version || 'v15.48.0' }}</dd>
              </div>
              <div>
                <dt>Signed in as</dt>
                <dd>{{ testResult?.user || 'Administrator' }}</dd>
              </div>
              <div>
                <dt>Source code</dt>
                <dd>{{ form.mode === 'Local' ? 'Linked · local bench' : (form.git_repo_url ? 'Linked · Git repo' : 'Not linked') }}</dd>
              </div>
            </dl>

            <div class="card-sub">Installed apps</div>
            <table class="mini">
              <tbody>
                <tr v-for="app in installedApps" :key="app.name">
                  <td class="mono">{{ app.name }}</td>
                  <td class="mono r muted">{{ app.version }}</td>
                </tr>
              </tbody>
            </table>

            <div class="card-foot">
              <button
                type="button"
                class="btn btn-secondary btn-sm w100"
                :disabled="isTesting"
                @click="runTestConnection"
              >
                <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M20 12a8 8 0 1 1-2.34-5.66"/>
                  <path d="M20 4v5h-5"/>
                </svg>
                {{ isTesting ? 'Testing connection...' : 'Test connection' }}
              </button>
            </div>
          </section>

          <!-- Before You Continue Card (Display Only) -->
          <section class="card">
            <div class="card-head">
              <h2>Before you continue</h2>
            </div>
            <ul class="checklist">
              <li>
                <span class="chk-badge" :class="(form.site_url && form.api_key) ? 'ok' : 'warn'">
                  <svg v-if="form.site_url && form.api_key" class="ic" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M20 6 9 17l-5-5"/>
                  </svg>
                  <span v-else>!</span>
                </span>
                <span>Site details filled in</span>
              </li>
              <li>
                <span class="chk-badge" :class="testResult?.status === 'Connected' ? 'ok' : 'warn'">
                  <svg v-if="testResult?.status === 'Connected'" class="ic" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M20 6 9 17l-5-5"/>
                  </svg>
                  <span v-else>!</span>
                </span>
                <span>Connection tested</span>
              </li>
              <li>
                <span class="chk-badge" :class="form.confirmed_test_site ? 'ok' : 'warn'">
                  <svg v-if="form.confirmed_test_site" class="ic" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M20 6 9 17l-5-5"/>
                  </svg>
                  <span v-else>!</span>
                </span>
                <span>Test site confirmed</span>
              </li>
            </ul>
          </section>

          <!-- Saved Sites Card -->
          <section class="card">
            <div class="card-head row">
              <h2>Saved sites</h2>
              <button type="button" class="btn btn-secondary btn-sm" @click="createNewConnection">
                <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M12 5v14M5 12h14"/>
                </svg>
                Add
              </button>
            </div>
            <ul class="list">
              <li
                v-for="c in connections"
                :key="c.name"
                :class="{ sel: activeConnectionName === c.name }"
                @click="selectConnection(c)"
              >
                <span class="dot" :class="c.connection_status === 'Connected' ? 'dot-green' : 'dot-gray'"></span>
                <div>
                  <div class="t-main">{{ c.connection_name }}</div>
                  <div class="mono small muted">{{ (c.site_url || '').replace(/^https?:\/\//, '') }}</div>
                </div>
                <span class="tag">{{ c.environment_type || 'Staging' }}</span>
              </li>
            </ul>
          </section>
        </div>
      </div>
    </div>

    <!-- Sticky Footer Bar -->
    <footer class="footbar">
      <div class="footbar-inner">
        <div class="foot-left">
          <span class="muted">Step 1 of 4</span>
          <span v-if="saveMessage" class="small muted">{{ saveMessage }}</span>
          <span v-if="errorMessage" class="foot-warn">{{ errorMessage }}</span>
        </div>
        <div class="foot-right">
          <button
            type="button"
            class="btn btn-primary"
            :disabled="isSaving"
            @click="saveAndContinue"
          >
            {{ isSaving ? 'Saving...' : 'Save and continue' }}
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M5 12h14"/>
              <path d="m13 6 6 6-6 6"/>
            </svg>
          </button>
        </div>
      </div>
    </footer>
  </div>
</template>
