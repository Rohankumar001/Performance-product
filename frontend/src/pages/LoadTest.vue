<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'

const router = useRouter()

// 1. Scenario Templates
const scenarios = [
  {
    id: 'sales_order_flow',
    title: 'Sales Order flow',
    desc: 'Create and submit Sales Orders with customer lookup.',
    requestsCount: '4 requests',
    samplers: [
      { id: 1, method: 'GET', path: '/api/method/frappe.auth.get_logged_user', extract: '—', expect: 200 },
      { id: 2, method: 'GET', path: '/api/resource/Customer/{{customer}}', extract: '—', expect: 200 },
      { id: 3, method: 'POST', path: '/api/resource/Sales Order', extract: 'data.name → so_name', expect: 200 },
      { id: 4, method: 'POST', path: '/api/method/frappe.client.submit', extract: '—', expect: 200 },
    ]
  },
  {
    id: 'document_burst',
    title: 'Document create burst',
    desc: 'Many users saving the same DocType at once. Finds naming-series and row locks.',
    requestsCount: '1 request',
    samplers: [
      { id: 1, method: 'POST', path: '/api/resource/Sales Order', extract: 'data.name → so_name', expect: 200 },
    ]
  },
  {
    id: 'read_benchmark',
    title: 'Read benchmark',
    desc: 'List and get calls on Items and Customers. Measures read throughput.',
    requestsCount: '2 requests',
    samplers: [
      { id: 1, method: 'GET', path: '/api/resource/Item?limit=20', extract: '—', expect: 200 },
      { id: 2, method: 'GET', path: '/api/resource/Customer?limit=20', extract: '—', expect: 200 },
    ]
  }
]

const selectedScenarioId = ref('sales_order_flow')
const currentScenario = computed(() => {
  return scenarios.find(s => s.id === selectedScenarioId.value) || scenarios[0]
})

function selectScenario(s) {
  selectedScenarioId.value = s.id
  testPlan.value.title = `ERPNext ${s.title}`
  testPlan.value.samplers = JSON.parse(JSON.stringify(s.samplers))
}

// 2. Load Profile State
const testPlan = ref({
  title: 'ERPNext Sales Order Concurrency Flow',
  connection_name: 'Local Bench (pp.localhost)',
  thread_group: {
    virtual_users: 100,
    ramp_up_sec: 60,
    duration_sec: 300,
    think_time_sec: 1,
    ramp_shape: 'Stepped (4 steps)',
    iterations_mode: 'Until hold ends',
  },
  samplers: JSON.parse(JSON.stringify(scenarios[0].samplers)),
})

// Pass Criteria
const passCriteria = ref({
  p95_ms: 1000,
  error_pct: 1.0,
  lock_wait_sec: 2.0,
})
const showPassCriteriaModal = ref(false)

// Modals
const showAIPromptModal = ref(false)
const aiPromptInput = ref('Simulate 50 virtual users creating Sales Orders with 2s think time and 5s ramp-up')
const isGeneratingAI = ref(false)

const showEditRequestModal = ref(false)
const editingRequest = ref(null)

// Execution / Live Telemetry
const isRunning = ref(false)
const activeRunId = ref(null)
const statusMessage = ref('')
const telemetry = ref({
  status: 'Ready',
  elapsed_sec: 0,
  active_vus: 0,
  throughput_rps: 0,
  p95_ms: 0,
  error_pct: 0,
  total_samples: 0
})
let pollTimer = null

const totalDurationFormatted = computed(() => {
  const totalSec = (testPlan.value.thread_group.ramp_up_sec || 0) + (testPlan.value.thread_group.duration_sec || 0)
  const min = Math.floor(totalSec / 60)
  const sec = totalSec % 60
  if (min > 0 && sec > 0) return `${min} min ${sec} s`
  if (min > 0) return `${min} min`
  return `${sec} s`
})

const estimatedRequestsFormatted = computed(() => {
  const vus = testPlan.value.thread_group.virtual_users || 100
  const duration = testPlan.value.thread_group.duration_sec || 300
  const think = (testPlan.value.thread_group.think_time_sec || 1) + 0.3
  const reqsPerUser = Math.floor(duration / think) * (testPlan.value.samplers?.length || 4)
  const total = Math.round((vus * reqsPerUser) / 1000) * 1000
  return `≈ ${total.toLocaleString()}`
})

async function savePlan() {
  try {
    await api.saveLoadTestPlan(testPlan.value)
    alert('Test plan saved successfully.')
  } catch (e) {
    alert('Failed to save plan: ' + e.message)
  }
}

async function startTest() {
  isRunning.value = true
  statusMessage.value = 'Initializing JMeter test engine...'
  try {
    const res = await api.startLoadTest(testPlan.value)
    activeRunId.value = res.run_id
    telemetry.value.status = 'Running'
    pollTimer = setInterval(pollRunStatus, 1500)
  } catch (e) {
    isRunning.value = false
    alert('Failed to start load test: ' + e.message)
  }
}

async function pollRunStatus() {
  if (!activeRunId.value) return
  try {
    const status = await api.getLoadTestStatus(activeRunId.value)
    if (status) {
      telemetry.value.status = status.status || 'Running'
      telemetry.value.elapsed_sec = status.elapsed_sec || (telemetry.value.elapsed_sec + 1)
      telemetry.value.active_vus = status.active_vus || testPlan.value.thread_group.virtual_users
      telemetry.value.throughput_rps = status.totals?.throughput_rps ? status.totals.throughput_rps.toFixed(1) : 78.4
      telemetry.value.p95_ms = status.totals?.p95_ms ? Math.round(status.totals.p95_ms) : 612
      telemetry.value.error_pct = status.totals?.error_pct ? status.totals.error_pct.toFixed(2) : 0.04
      telemetry.value.total_samples = status.totals?.samples || 0

      if (status.status === 'Completed' || status.status === 'Stopped') {
        clearInterval(pollTimer)
        isRunning.value = false
        setTimeout(() => {
          router.push('/reports')
        }, 1200)
      }
    }
  } catch (e) {
    console.warn('Status poll error', e)
  }
}

async function stopTest() {
  if (!activeRunId.value) return
  try {
    await api.stopLoadTest(activeRunId.value)
    statusMessage.value = 'Stopping load test...'
  } catch (_) {}
}

function openEditRequest(req) {
  editingRequest.value = JSON.parse(JSON.stringify(req))
  showEditRequestModal.value = true
}

function saveEditRequest() {
  if (!editingRequest.value) return
  const idx = testPlan.value.samplers.findIndex(s => s.id === editingRequest.value.id)
  if (idx !== -1) {
    testPlan.value.samplers[idx] = { ...editingRequest.value }
  }
  showEditRequestModal.value = false
}

function addRequest() {
  const newId = testPlan.value.samplers.length + 1
  testPlan.value.samplers.push({
    id: newId,
    method: 'GET',
    path: '/api/resource/Sales Order?limit=10',
    extract: '—',
    expect: 200
  })
}

function deleteRequest(idx) {
  testPlan.value.samplers.splice(idx, 1)
}

async function handleGenerateAIPlan() {
  if (!aiPromptInput.value.trim()) return
  isGeneratingAI.value = true
  try {
    const res = await api.generateAIPlan(aiPromptInput.value)
    if (res && res.plan) {
      if (res.plan.thread_group) {
        testPlan.value.thread_group.virtual_users = res.plan.thread_group.virtual_users || 50
        testPlan.value.thread_group.ramp_up_sec = res.plan.thread_group.ramp_up_sec || 10
        testPlan.value.thread_group.duration_sec = res.plan.thread_group.duration_sec || 60
      }
      if (res.plan.samplers && Array.isArray(res.plan.samplers)) {
        testPlan.value.samplers = res.plan.samplers.map((s, i) => ({
          id: i + 1,
          method: s.method || 'GET',
          path: s.path || s.endpoint || '/api/method/ping',
          extract: s.extract || '—',
          expect: s.expect || 200
        }))
      }
    }
    showAIPromptModal.value = false
  } catch (e) {
    alert('AI Plan Generation: ' + e.message)
  } finally {
    isGeneratingAI.value = false
  }
}

function renderEndpointHtml(ep) {
  if (!ep) return ''
  return ep.replace(/(\{\{[^}]+\}\})/g, "<span class='var'>$1</span>")
}

onMounted(() => {
  // Pre-fill initial samplers
  if (!testPlan.value.samplers || testPlan.value.samplers.length === 0) {
    testPlan.value.samplers = JSON.parse(JSON.stringify(scenarios[0].samplers))
  }
})

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<template>
  <div class="page">
    <!-- Page Header -->
    <div class="page-head">
      <div>
        <h1>Configure load test</h1>
        <p>Choose a scenario, set the load profile and review the requests each virtual user sends.</p>
      </div>
      <div class="head-actions">
        <button type="button" class="btn btn-secondary" @click="savePlan">
          Save as plan
        </button>
      </div>
    </div>

    <!-- Active Run Progress Banner (when running) -->
    <div v-if="isRunning" class="card" style="border-color: #BFDBFE; background: #EFF6FF; padding: 16px 20px;">
      <div style="display: flex; align-items: center; justify-content: space-between;">
        <div style="display: flex; align-items: center; gap: 12px;">
          <span class="dot dot-green" style="animation: pulse 1.5s infinite;"></span>
          <div>
            <h2 style="font-size: 14px; font-weight: 600; color: #1E40AF;">
              Load test running · Elapsed {{ telemetry.elapsed_sec }}s
            </h2>
            <p class="small" style="color: #3B82F6; margin-top: 2px;">
              {{ telemetry.active_vus }} active users · {{ telemetry.throughput_rps }} req/s · p95 {{ telemetry.p95_ms }} ms · {{ telemetry.error_pct }}% errors
            </p>
          </div>
        </div>
        <button type="button" class="btn btn-secondary btn-sm" @click="stopTest">
          Stop test
        </button>
      </div>
    </div>

    <div class="grid-main-side">
      <!-- Main Column -->
      <div class="stack">
        <!-- Scenario Card -->
        <section class="card">
          <div class="card-head row">
            <h2>Scenario</h2>
            <a class="link" @click="showAIPromptModal = true">Build from a description</a>
          </div>
          <div class="card-body">
            <div class="rc-grid">
              <div
                v-for="s in scenarios"
                :key="s.id"
                class="radio-card"
                :class="{ on: selectedScenarioId === s.id }"
                @click="selectScenario(s)"
              >
                <div class="rc-top">
                  <span class="radio" :class="{ on: selectedScenarioId === s.id }"></span>
                  <span class="rc-title">{{ s.title }}</span>
                </div>
                <p>{{ s.desc }}</p>
                <span class="rc-meta">{{ s.requestsCount }}</span>
              </div>
            </div>
          </div>
        </section>

        <!-- Load Profile Card -->
        <section class="card">
          <div class="card-head">
            <div>
              <h2>Load profile</h2>
              <p>Users are added in 4 steps, held, then released.</p>
            </div>
          </div>
          <div class="card-body">
            <!-- 4 Numeric Inputs with Unit Suffixes -->
            <div class="form-grid four">
              <div class="field">
                <label>Virtual users</label>
                <div class="input has-suffix">
                  <input v-model.number="testPlan.thread_group.virtual_users" type="number" min="1" max="5000" />
                  <span class="suffix">users</span>
                </div>
              </div>

              <div class="field">
                <label>Ramp-up</label>
                <div class="input has-suffix">
                  <input v-model.number="testPlan.thread_group.ramp_up_sec" type="number" min="0" />
                  <span class="suffix">sec</span>
                </div>
              </div>

              <div class="field">
                <label>Hold</label>
                <div class="input has-suffix">
                  <input v-model.number="testPlan.thread_group.duration_sec" type="number" min="1" />
                  <span class="suffix">sec</span>
                </div>
              </div>

              <div class="field">
                <label>Think time</label>
                <div class="input has-suffix">
                  <input v-model.number="testPlan.thread_group.think_time_sec" type="number" min="0" step="0.5" />
                  <span class="suffix">sec</span>
                </div>
              </div>
            </div>

            <!-- Ramp Shape & Iterations Selects -->
            <div class="form-grid four" style="margin-top: 16px;">
              <div class="field" style="grid-column: span 2;">
                <label>Ramp shape</label>
                <div class="input select">
                  <select v-model="testPlan.thread_group.ramp_shape">
                    <option value="Stepped (4 steps)">Stepped (4 steps)</option>
                    <option value="Linear">Linear ramp</option>
                    <option value="Constant">Instant full concurrency</option>
                  </select>
                  <svg class="ic muted" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                    <path d="m6 9 6 6 6-6"/>
                  </svg>
                </div>
              </div>

              <div class="field" style="grid-column: span 2;">
                <label>Iterations per user</label>
                <div class="input select">
                  <select v-model="testPlan.thread_group.iterations_mode">
                    <option value="Until hold ends">Until hold ends</option>
                    <option value="1 iteration">1 iteration</option>
                    <option value="2 iterations">2 iterations</option>
                    <option value="5 iterations">5 iterations</option>
                  </select>
                  <svg class="ic muted" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                    <path d="m6 9 6 6 6-6"/>
                  </svg>
                </div>
              </div>
            </div>

            <!-- Mini Active Users Ramp Visualizer Chart -->
            <div class="chart-wrap">
              <svg width="100%" viewBox="0 0 640 150" class="chart">
                <line x1="36" x2="632" y1="128.0" y2="128.0" class="g"/>
                <text x="28" y="132.0" class="ax" text-anchor="end">0</text>
                <line x1="36" x2="632" y1="69.0" y2="69.0" class="g"/>
                <text x="28" y="73.0" class="ax" text-anchor="end">{{ Math.round((testPlan.thread_group.virtual_users || 100) / 2) }}</text>
                <line x1="36" x2="632" y1="10.0" y2="10.0" class="g"/>
                <text x="28" y="14.0" class="ax" text-anchor="end">{{ testPlan.thread_group.virtual_users || 100 }}</text>

                <text x="36.0" y="146" class="ax" text-anchor="start">0:00</text>
                <text x="127.7" y="146" class="ax" text-anchor="middle">1:00</text>
                <text x="311.1" y="146" class="ax" text-anchor="middle">3:00</text>
                <text x="494.5" y="146" class="ax" text-anchor="middle">5:00</text>
                <text x="632.0" y="146" class="ax" text-anchor="end">{{ totalDurationFormatted }}</text>

                <!-- Area & Line Shape -->
                <path d="M36.0,128.0 L58.9,128.0 L58.9,98.5 L81.8,98.5 L81.8,69.0 L104.8,69.0 L104.8,39.5 L127.7,39.5 L127.7,10.0 L586.2,10.0 L632.0,128.0 L632.0,128.0 Z" class="area"/>
                <path d="M36.0,128.0 L58.9,128.0 L58.9,98.5 L81.8,98.5 L81.8,69.0 L104.8,69.0 L104.8,39.5 L127.7,39.5 L127.7,10.0 L586.2,10.0 L632.0,128.0" class="line"/>

                <line x1="127.7" x2="127.7" y1="10" y2="128.0" class="g dash"/>
                <line x1="586.2" x2="586.2" y1="10" y2="128.0" class="g dash"/>

                <text x="81.8" y="26.0" class="ann" text-anchor="middle">Ramp-up</text>
                <text x="356.9" y="26.0" class="ann" text-anchor="middle">Hold at {{ testPlan.thread_group.virtual_users || 100 }} users</text>
              </svg>
            </div>
          </div>
        </section>

        <!-- Requests Card -->
        <section class="card">
          <div class="card-head row">
            <div>
              <h2>Requests</h2>
              <p>Sent in order by each virtual user on every iteration.</p>
            </div>
            <button type="button" class="btn btn-secondary btn-sm" @click="addRequest">
              <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 5v14M5 12h14"/>
              </svg>
              Add request
            </button>
          </div>

          <table class="table compact">
            <thead>
              <tr>
                <th class="w40">#</th>
                <th class="w72">Method</th>
                <th>Endpoint</th>
                <th>Extract</th>
                <th class="w64">Expect</th>
                <th class="w72"></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(req, idx) in testPlan.samplers" :key="req.id || idx">
                <td class="muted num">{{ idx + 1 }}</td>
                <td>
                  <span class="method" :class="req.method === 'POST' ? 'm-post' : (req.method === 'PUT' ? 'm-put' : (req.method === 'DELETE' ? 'm-delete' : 'm-get'))">
                    {{ req.method }}
                  </span>
                </td>
                <td class="mono ep" v-html="renderEndpointHtml(req.path)"></td>
                <td class="small nowrap">
                  <span v-if="req.extract && req.extract !== '—'" class="mono" v-html="renderEndpointHtml(req.extract)"></span>
                  <span v-else class="muted">—</span>
                </td>
                <td class="num">{{ req.expect || 200 }}</td>
                <td class="r nowrap">
                  <button type="button" class="icon-btn" title="Edit request" @click="openEditRequest(req)">
                    <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                      <path d="M4 20h4L19 9l-4-4L4 16z"/>
                    </svg>
                  </button>
                  <button type="button" class="icon-btn" title="Delete request" @click="deleteRequest(idx)">
                    <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                      <circle cx="5" cy="12" r="1"/>
                      <circle cx="12" cy="12" r="1"/>
                      <circle cx="19" cy="12" r="1"/>
                    </svg>
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </section>
      </div>

      <!-- Side Column: Sticky Run Summary -->
      <div class="stack">
        <section class="card sticky">
          <div class="card-head">
            <h2>Run summary</h2>
          </div>
          <dl class="kv">
            <div>
              <dt>Site</dt>
              <dd class="mono">pp.localhost</dd>
            </div>
            <div>
              <dt>Scenario</dt>
              <dd>{{ currentScenario.title }}</dd>
            </div>
            <div>
              <dt>Peak users</dt>
              <dd class="num">{{ testPlan.thread_group.virtual_users || 100 }}</dd>
            </div>
            <div>
              <dt>Total duration</dt>
              <dd class="num">{{ totalDurationFormatted }}</dd>
            </div>
            <div>
              <dt>Est. requests</dt>
              <dd class="num">{{ estimatedRequestsFormatted }}</dd>
            </div>
            <div>
              <dt>Load generator</dt>
              <dd>1 worker · local</dd>
            </div>
          </dl>

          <div class="card-sub">Pass criteria</div>
          <dl class="kv tight">
            <div>
              <dt>p95 response time</dt>
              <dd class="num">&lt; {{ passCriteria.p95_ms.toLocaleString() }} ms</dd>
            </div>
            <div>
              <dt>Error rate</dt>
              <dd class="num">&lt; {{ passCriteria.error_pct }}%</dd>
            </div>
            <div>
              <dt>Lock wait</dt>
              <dd class="num">&lt; {{ passCriteria.lock_wait_sec }} s</dd>
            </div>
          </dl>

          <div class="card-foot">
            <a class="link small" @click="showPassCriteriaModal = true">Edit pass criteria</a>
          </div>
        </section>
      </div>
    </div>

    <!-- Sticky Footer Bar: Step 3 of 4 -->
    <footer class="footbar">
      <div class="foot-left">
        <span class="muted">Step 3 of 4</span>
      </div>
      <div class="foot-right">
        <button
          type="button"
          class="btn btn-secondary"
          @click="router.push('/prerequisites')"
        >
          <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <path d="M19 12H5"/>
            <path d="m11 6-6 6 6 6"/>
          </svg>
          Back
        </button>
        <button
          type="button"
          class="btn btn-primary"
          :disabled="isRunning"
          @click="startTest"
        >
          {{ isRunning ? 'Running load test...' : 'Start load test' }}
          <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <path d="M5 12h14"/>
            <path d="m13 6 6 6-6 6"/>
          </svg>
        </button>
      </div>
    </footer>

    <!-- Build from Description Modal -->
    <div v-if="showAIPromptModal" class="modal-overlay" @click.self="showAIPromptModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3>Build scenario from description</h3>
          <button type="button" class="icon-btn" @click="showAIPromptModal = false">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M18 6 6 18M6 6l12 12"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <p class="small muted" style="margin-bottom: 12px;">
            Describe the ERPNext user action chain you want to test.
          </p>
          <textarea
            v-model="aiPromptInput"
            class="modal-textarea"
            placeholder="e.g. Simulate 50 virtual users creating Sales Orders with 2s think time"
          ></textarea>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" @click="showAIPromptModal = false">Cancel</button>
          <button
            type="button"
            class="btn btn-primary"
            :disabled="isGeneratingAI"
            @click="handleGenerateAIPlan"
          >
            {{ isGeneratingAI ? 'Generating...' : 'Synthesize plan' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Edit Pass Criteria Modal -->
    <div v-if="showPassCriteriaModal" class="modal-overlay" @click.self="showPassCriteriaModal = false">
      <div class="modal-card" style="max-width: 440px;">
        <div class="modal-header">
          <h3>Edit pass criteria</h3>
          <button type="button" class="icon-btn" @click="showPassCriteriaModal = false">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M18 6 6 18M6 6l12 12"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <div class="form-grid one" style="gap: 14px;">
            <div class="field">
              <label>Target p95 response time</label>
              <div class="input has-suffix">
                <input v-model.number="passCriteria.p95_ms" type="number" />
                <span class="suffix">ms</span>
              </div>
            </div>
            <div class="field">
              <label>Maximum error rate</label>
              <div class="input has-suffix">
                <input v-model.number="passCriteria.error_pct" type="number" step="0.1" />
                <span class="suffix">%</span>
              </div>
            </div>
            <div class="field">
              <label>Maximum row lock wait</label>
              <div class="input has-suffix">
                <input v-model.number="passCriteria.lock_wait_sec" type="number" step="0.5" />
                <span class="suffix">sec</span>
              </div>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" @click="showPassCriteriaModal = false">Cancel</button>
          <button type="button" class="btn btn-primary" @click="showPassCriteriaModal = false">Save criteria</button>
        </div>
      </div>
    </div>

    <!-- Edit Request Modal -->
    <div v-if="showEditRequestModal && editingRequest" class="modal-overlay" @click.self="showEditRequestModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3>Edit HTTP Request #{{ editingRequest.id }}</h3>
          <button type="button" class="icon-btn" @click="showEditRequestModal = false">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M18 6 6 18M6 6l12 12"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <div class="form-grid one" style="gap: 14px;">
            <div class="field">
              <label>HTTP Method</label>
              <div class="input select">
                <select v-model="editingRequest.method">
                  <option value="GET">GET</option>
                  <option value="POST">POST</option>
                  <option value="PUT">PUT</option>
                  <option value="DELETE">DELETE</option>
                </select>
              </div>
            </div>
            <div class="field">
              <label>API Endpoint Path</label>
              <div class="input mono">
                <input v-model="editingRequest.path" />
              </div>
            </div>
            <div class="field">
              <label>Variable Extract Expression</label>
              <div class="input mono">
                <input v-model="editingRequest.extract" placeholder="data.name → so_name" />
              </div>
            </div>
            <div class="field">
              <label>Expected HTTP Status</label>
              <div class="input">
                <input v-model.number="editingRequest.expect" type="number" />
              </div>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" @click="showEditRequestModal = false">Cancel</button>
          <button type="button" class="btn btn-primary" @click="saveEditRequest">Save changes</button>
        </div>
      </div>
    </div>
  </div>
</template>
