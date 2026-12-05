<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import { addToast, store } from '@/store'
import PageHeader from '@/components/PageHeader.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import ConfirmModal from '@/components/ConfirmModal.vue'
import EmptyState from '@/components/EmptyState.vue'
import {
  RefreshCw,
  MoreHorizontal,
  Trash2,
  Check,
  Sparkles,
  ArrowLeft,
  ArrowRight,
  X,
  CheckCircle2,
  AlertTriangle,
  Info,
  Wrench
} from 'lucide-vue-next'

const router = useRouter()

// 1. Target Workflow / Scenario
const selectedScenario = ref('Sales Order')
const scenarioOptions = [
  { label: 'Sales Order flow', value: 'Sales Order', help: 'Login → Customer lookup → Create → Submit' },
  { label: 'Document create burst', value: 'Document Burst', help: 'Many users saving the same DocType at once' },
  { label: 'Read benchmark', value: 'REST API', help: 'List and get calls on Items and Customers' },
  { label: 'Sales Invoice billing', value: 'Sales Invoice', help: 'Create and submit Sales Invoices with taxes' },
]

const currentScenarioHelp = computed(() => {
  const s = scenarioOptions.find(o => o.value === selectedScenario.value)
  return s ? s.help : 'Login → Customer lookup → Create → Submit'
})

// 2. Scale & Entity Inputs
const targetUsers = ref(100)
const userPresets = [20, 50, 100, 250, 500]

const targetCustomers = ref(30)
const customerPresets = [10, 20, 30, 50, 100]

const targetItems = ref(5)
const itemPresets = [5, 10, 20]

// 3. Customer Details Checkboxes
const requireAddress = ref(true)
const requirePhone = ref(true)

// Modals & Menus
const showPromptModal = ref(false)
const promptInput = ref('30 customers with billing address and phone number, 100 users, 5 items')
const promptExamples = [
  '100 users, 30 customers with address & phone, 5 items',
  '50 users creating Sales Invoices with 20 customers',
  '250 users burst test with 50 customers and 10 items',
]
const showOverflowMenu = ref(false)
const overflowMenuRef = ref(null)
const showCleanupModal = ref(false)
const isCleaningUp = ref(false)

// Execution States
const isChecking = ref(false)
const isProvisioning = ref(false)
const isApplyingPrompt = ref(false)
const checkError = ref('')
const checkResult = ref(null)
const lastCheckedText = ref('Just now')

// Live Progress State
const progressState = ref(null)
const elapsedSec = ref(0)
let progressTimer = null
let elapsedTimer = null
let checkDebounceTimer = null

function startProgressTracking(taskId, initialMessage) {
  stopProgressTracking()
  elapsedSec.value = 0
  progressState.value = {
    task_id: taskId,
    stage: 'starting',
    message: initialMessage || 'Starting operation...',
    pct: 3,
    steps: [
      { key: 'parse', label: 'Parse requirements & inspect site', status: 'in_progress', detail: 'Starting...' },
      { key: 'provision', label: 'Provision missing test data', status: 'pending', detail: '' },
    ],
    counts: {},
    target_summary: {},
    done: false,
  }
  elapsedTimer = setInterval(() => {
    elapsedSec.value += 1
  }, 1000)
  progressTimer = setInterval(async () => {
    try {
      const p = await api.getProvisionProgress(taskId)
      if (p && p.stage) {
        progressState.value = p
        if (p.done) {
          stopProgressTracking(false)
        }
      }
    } catch (_) {}
  }, 450)
}

function stopProgressTracking(clearState = true) {
  if (progressTimer) {
    clearInterval(progressTimer)
    progressTimer = null
  }
  if (elapsedTimer) {
    clearInterval(elapsedTimer)
    elapsedTimer = null
  }
  if (clearState) {
    progressState.value = null
  }
}

const allReady = computed(() => checkResult.value?.all_ready || false)
const missingCount = computed(() => checkResult.value?.missing_count || 0)
const readyCount = computed(() => {
  const total = tableRows.value.length
  return Math.max(0, total - missingCount.value)
})

const tableRows = computed(() => {
  if (checkResult.value && Array.isArray(checkResult.value.checks) && checkResult.value.checks.length > 0) {
    return checkResult.value.checks.map(c => {
      const sub = c.detail || ''
      let actionLabel = ''
      if (c.id === 'users') actionLabel = 'Create users'
      else if (c.id === 'roles') actionLabel = 'Assign roles'
      else if (c.id === 'customers') actionLabel = 'Create customers'
      else if (c.id === 'items') actionLabel = 'Create items'
      else if (c.id === 'warehouse') actionLabel = 'Create stock'

      return {
        id: c.id,
        name: c.title,
        sub,
        required: c.required !== undefined ? c.required : 1,
        found: c.current !== undefined ? c.current : 0,
        status: c.status,
        deficit: c.deficit || 0,
        actionLabel: c.status !== 'ready' ? actionLabel : '',
      }
    })
  }
  return []
})

async function runChecks() {
  isChecking.value = true
  checkError.value = ''
  try {
    const res = await api.checkPrerequisites(
      selectedScenario.value,
      Number(targetUsers.value) || 1,
      store.activeConnectionName || null,
      Number(targetCustomers.value) || 1,
      Number(targetItems.value) || 1,
      requireAddress.value,
      requirePhone.value
    )
    checkResult.value = res
    lastCheckedText.value = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  } catch (e) {
    checkError.value = e.message || 'Unable to inspect prerequisites on the active site.'
  } finally {
    isChecking.value = false
  }
}

function scheduleCheck() {
  if (checkDebounceTimer) clearTimeout(checkDebounceTimer)
  checkDebounceTimer = setTimeout(() => {
    runChecks()
  }, 320)
}

async function handleActionClick() {
  isProvisioning.value = true
  const taskId = `PREP-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
  startProgressTracking(
    taskId,
    `Provisioning ${targetUsers.value} users, ${targetCustomers.value} customers, and ${targetItems.value} items...`
  )
  try {
    await api.provisionPrerequisites(
      selectedScenario.value,
      Number(targetUsers.value) || 1,
      store.activeConnectionName || null,
      Number(targetCustomers.value) || 1,
      Number(targetItems.value) || 1,
      requireAddress.value,
      requirePhone.value,
      null,
      taskId
    )
    await runChecks()
    addToast('ok', 'Test data provisioned', 'All missing prerequisites were created.')
  } catch (e) {
    addToast('warn', 'Provisioning failed', e.message || 'Unable to provision prerequisites.')
  } finally {
    stopProgressTracking(true)
    isProvisioning.value = false
  }
}

function openRemoveTestDataModal() {
  showOverflowMenu.value = false
  showCleanupModal.value = true
}

async function confirmRemoveTestData() {
  isCleaningUp.value = true
  try {
    await api.cleanupPrerequisites(store.activeConnectionName || null)
    showCleanupModal.value = false
    await runChecks()
    addToast('ok', 'Test data removed', 'Generated PerfProof test records were cleaned up.')
  } catch (e) {
    addToast('error', 'Cleanup failed', e.message || 'Could not remove generated test data.')
  } finally {
    isCleaningUp.value = false
  }
}

async function applyPrompt() {
  if (!promptInput.value.trim() || isApplyingPrompt.value) return
  isApplyingPrompt.value = true
  const taskId = `PREP-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
  try {
    const p = promptInput.value.toLowerCase()

    const custMatch = p.match(/(\d+)\s*(?:test\s*)?(?:customers?|accounts?|clients?)/)
    if (custMatch) targetCustomers.value = parseInt(custMatch[1], 10)

    const userMatch = p.match(/(\d+)\s*(?:virtual\s*|concurrent\s*)?(?:users?|vus?|threads?)/)
    if (userMatch) targetUsers.value = parseInt(userMatch[1], 10)

    const itemMatch = p.match(/(\d+)\s*(?:test\s*)?(?:sales\s*)?(?:items?|products?|skus?|materials?|articles?)/)
    if (itemMatch) targetItems.value = parseInt(itemMatch[1], 10)

    if (/address|location|street/.test(p)) requireAddress.value = true
    if (/phone|mobile|contact|num+ber|tel/.test(p)) requirePhone.value = true

    startProgressTracking(
      taskId,
      `Preparing ${targetUsers.value} users, ${targetCustomers.value} customers, and ${targetItems.value} items...`
    )

    const res = await api.validateAndProvision(
      selectedScenario.value,
      targetUsers.value,
      store.activeConnectionName || null,
      targetCustomers.value,
      targetItems.value,
      requireAddress.value,
      requirePhone.value,
      promptInput.value,
      taskId
    )

    if (res && res.refreshed_check) {
      checkResult.value = res.refreshed_check
      if (res.refreshed_check.target_customers) targetCustomers.value = res.refreshed_check.target_customers
      if (res.refreshed_check.target_users) targetUsers.value = res.refreshed_check.target_users
      if (res.refreshed_check.target_items) targetItems.value = res.refreshed_check.target_items
      if (res.refreshed_check.require_address !== undefined) requireAddress.value = !!res.refreshed_check.require_address
      if (res.refreshed_check.require_phone !== undefined) requirePhone.value = !!res.refreshed_check.require_phone
    } else {
      await runChecks()
    }

    lastCheckedText.value = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    showPromptModal.value = false
    addToast('ok', 'Requirements applied', res?.message || 'Test data checked and updated.')
  } catch (err) {
    console.error('Failed to apply prompt requirements:', err)
    addToast('warn', 'Failed to apply requirements', err.message || String(err))
    await runChecks()
    showPromptModal.value = false
  } finally {
    stopProgressTracking(true)
    isApplyingPrompt.value = false
  }
}

async function continueToLoadTest() {
  if (missingCount.value > 0) {
    isProvisioning.value = true
    const taskId = `PREP-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
    startProgressTracking(taskId, 'Creating missing test data before opening Load Test...')
    try {
      await api.provisionPrerequisites(
        selectedScenario.value,
        Number(targetUsers.value) || 1,
        store.activeConnectionName || null,
        Number(targetCustomers.value) || 1,
        Number(targetItems.value) || 1,
        requireAddress.value,
        requirePhone.value,
        null,
        taskId
      )
    } catch (_) {
    } finally {
      stopProgressTracking(true)
      isProvisioning.value = false
    }
  }
  router.push('/load-test')
}

function selectUsers(val) {
  targetUsers.value = val
  runChecks()
}

function selectCustomers(val) {
  targetCustomers.value = val
  runChecks()
}

function selectItems(val) {
  targetItems.value = val
  runChecks()
}

function handleOutsideClick(e) {
  if (showOverflowMenu.value && overflowMenuRef.value && !overflowMenuRef.value.contains(e.target)) {
    showOverflowMenu.value = false
  }
}

function handleKeydown(e) {
  if (e.key === 'Escape') {
    showOverflowMenu.value = false
    if (showPromptModal.value && !isApplyingPrompt.value) {
      showPromptModal.value = false
    }
  }
}

watch(
  () => store.activeConnectionName,
  (next, prev) => {
    if (next && next !== prev) {
      runChecks()
    }
  }
)

onMounted(() => {
  window.addEventListener('click', handleOutsideClick)
  window.addEventListener('keydown', handleKeydown)
  runChecks()
})

onUnmounted(() => {
  window.removeEventListener('click', handleOutsideClick)
  window.removeEventListener('keydown', handleKeydown)
  stopProgressTracking(true)
  if (checkDebounceTimer) clearTimeout(checkDebounceTimer)
})
</script>

<template>
  <div class="page-shell">
    <div class="page">
      <PageHeader
        eyebrow="Step 2 of 4"
        title="Prepare test data"
        subtitle="Verify that your test site has enough virtual user logins, customers, and items before starting the load test."
      >
        <template #actions>
          <button
            type="button"
            class="btn btn-secondary"
            :disabled="isChecking"
            @click="runChecks"
          >
            <RefreshCw :size="14" :class="{ 'pp-spin': isChecking }" />
            <span>{{ isChecking ? 'Checking...' : 'Re-run checks' }}</span>
          </button>

          <div ref="overflowMenuRef" style="position: relative;">
            <button
              type="button"
              class="icon-btn bordered"
              title="More options"
              :aria-expanded="showOverflowMenu"
              @click="showOverflowMenu = !showOverflowMenu"
            >
              <MoreHorizontal :size="16" />
            </button>

            <div v-if="showOverflowMenu" class="dropdown-menu" role="menu">
              <button
                type="button"
                class="dropdown-item is-danger"
                role="menuitem"
                @click="openRemoveTestDataModal"
              >
                <Trash2 :size="14" />
                <span>Remove test data</span>
              </button>
            </div>
          </div>
        </template>
      </PageHeader>

      <!-- Error Banner -->
      <div v-if="checkError" class="alert-banner is-warning" role="alert">
        <AlertTriangle :size="18" class="alert-banner-icon" />
        <div class="alert-banner-copy">
          <b>Could not inspect site data</b>
          <p>{{ checkError }} Make sure Step 1 connection is verified, then click Re-run checks.</p>
        </div>
        <button type="button" class="btn btn-secondary btn-sm" @click="runChecks">Retry</button>
      </div>

      <!-- 1. Choose your workload Card -->
      <section class="card">
        <div class="card-head row">
          <div class="card-title-row">
            <span class="sec-num">1</span>
            <div>
              <h2>Choose your workload</h2>
              <p>Readiness checks below update automatically as you adjust these numbers.</p>
            </div>
          </div>
          <button type="button" class="btn btn-secondary btn-sm" @click="showPromptModal = true">
            <Sparkles :size="14" />
            <span>Describe in words</span>
          </button>
        </div>

        <div class="card-body">
          <div class="wl-grid-2x2">
            <!-- Scenario Select -->
            <div class="field">
              <label>Scenario</label>
              <div class="input select">
                <select v-model="selectedScenario" @change="runChecks">
                  <option v-for="sc in scenarioOptions" :key="sc.value" :value="sc.value">
                    {{ sc.label }}
                  </option>
                </select>
              </div>
              <div class="help">{{ currentScenarioHelp }}</div>
            </div>

            <!-- Virtual Users -->
            <div class="field">
              <label>Virtual users (people using the site at once)</label>
              <div class="preset-custom-row">
                <div class="seg seg-sm">
                  <button
                    v-for="u in userPresets"
                    :key="u"
                    type="button"
                    class="seg-item"
                    :class="{ on: targetUsers === u }"
                    @click="selectUsers(u)"
                  >
                    {{ u }}
                  </button>
                </div>
                <div class="input has-suffix custom-num-input" title="Or enter an exact number">
                  <input
                    v-model.number="targetUsers"
                    type="number"
                    min="1"
                    max="5000"
                    @input="scheduleCheck"
                  />
                  <span class="suffix">vus</span>
                </div>
              </div>
            </div>

            <!-- Customers -->
            <div class="field">
              <label>Test customers</label>
              <div class="preset-custom-row">
                <div class="seg seg-sm">
                  <button
                    v-for="c in customerPresets"
                    :key="c"
                    type="button"
                    class="seg-item"
                    :class="{ on: targetCustomers === c }"
                    @click="selectCustomers(c)"
                  >
                    {{ c }}
                  </button>
                </div>
                <div class="input custom-num-input" style="width: 96px;" title="Or enter an exact number">
                  <input
                    v-model.number="targetCustomers"
                    type="number"
                    min="1"
                    max="10000"
                    @input="scheduleCheck"
                  />
                </div>
              </div>
            </div>

            <!-- Items -->
            <div class="field">
              <label>Test items</label>
              <div class="preset-custom-row">
                <div class="seg seg-sm">
                  <button
                    v-for="it in itemPresets"
                    :key="it"
                    type="button"
                    class="seg-item"
                    :class="{ on: targetItems === it }"
                    @click="selectItems(it)"
                  >
                    {{ it }}
                  </button>
                </div>
                <div class="input custom-num-input" style="width: 96px;" title="Or enter an exact number">
                  <input
                    v-model.number="targetItems"
                    type="number"
                    min="1"
                    max="10000"
                    @input="scheduleCheck"
                  />
                </div>
              </div>
            </div>
          </div>

          <div class="divider"></div>

          <div class="inline-row">
            <label class="chk" @click.prevent="requireAddress = !requireAddress; runChecks()">
              <span class="checkbox" :class="{ on: requireAddress }">
                <Check v-if="requireAddress" :size="12" class="ic" />
              </span>
              <span>Create a billing address for each customer</span>
            </label>

            <label class="chk" @click.prevent="requirePhone = !requirePhone; runChecks()">
              <span class="checkbox" :class="{ on: requirePhone }">
                <Check v-if="requirePhone" :size="12" class="ic" />
              </span>
              <span>Add a mobile number for each customer</span>
            </label>
          </div>
        </div>
      </section>

      <!-- 2. Check readiness Table Card -->
      <section class="card">
        <div class="card-head row">
          <div class="card-title-row">
            <span class="sec-num">2</span>
            <div>
              <h2>Check readiness</h2>
              <p>Last checked {{ lastCheckedText }}</p>
            </div>
          </div>
          <div class="summary">
            <StatusBadge tone="success">{{ readyCount }} ready</StatusBadge>
            <StatusBadge v-if="missingCount > 0" tone="warning">
              {{ missingCount }} needs attention
            </StatusBadge>
            <button
              v-if="missingCount > 0"
              type="button"
              class="btn btn-primary btn-sm"
              :disabled="isProvisioning"
              @click="handleActionClick"
            >
              <Wrench :size="13" />
              <span>{{ isProvisioning ? 'Creating...' : 'Create all missing' }}</span>
            </button>
          </div>
        </div>

        <div
          v-if="isProvisioning && progressState"
          class="card-body"
          style="border-bottom: 1px solid var(--divider);"
        >
          <div class="proc-panel">
            <div class="proc-head">
              <div class="proc-title">
                <span class="proc-spinner"></span>
                <span>{{ progressState.message }}</span>
              </div>
              <div class="proc-meta">
                <span>{{ progressState.pct }}%</span>
                <span>·</span>
                <span>{{ elapsedSec }}s</span>
              </div>
            </div>
            <div class="progress-track">
              <div class="progress-fill" :style="{ width: progressState.pct + '%' }"></div>
            </div>
            <div v-if="progressState.steps && progressState.steps.length" class="proc-steps">
              <div
                v-for="st in progressState.steps"
                :key="st.key"
                class="proc-step"
                :class="{ done: st.status === 'done', active: st.status === 'in_progress' }"
              >
                <div class="proc-step-left">
                  <span v-if="st.status === 'in_progress'" class="proc-spinner"></span>
                  <span v-else class="proc-dot">{{ st.status === 'done' ? '✓' : '·' }}</span>
                  <span>{{ st.label }}</span>
                </div>
                <span v-if="st.detail" class="mono small muted">{{ st.detail }}</span>
              </div>
            </div>
          </div>
        </div>

        <EmptyState
          v-if="isChecking && !tableRows.length"
          loading
          title="Inspecting test site data..."
          description="Checking user accounts, customer masters, items, and warehouse defaults."
        />

        <div v-else-if="tableRows.length" style="overflow-x: auto;">
          <table class="table">
            <thead>
              <tr>
                <th>Requirement</th>
                <th class="r w90">Required</th>
                <th class="r w90">Found</th>
                <th class="w160">Status</th>
                <th class="r w160">Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in tableRows" :key="row.id">
                <td>
                  <div class="t-main">{{ row.name }}</div>
                  <div class="t-sub">{{ row.sub }}</div>
                </td>
                <td class="num r">{{ row.required }}</td>
                <td class="num r">{{ row.found }}</td>
                <td>
                  <StatusBadge v-if="row.status === 'ready'" tone="success">Ready</StatusBadge>
                  <StatusBadge v-else tone="warning">
                    {{ row.deficit > 0 ? `${row.deficit} missing` : 'Needs attention' }}
                  </StatusBadge>
                </td>
                <td class="r">
                  <button
                    v-if="row.actionLabel"
                    type="button"
                    class="btn btn-secondary btn-sm"
                    :disabled="isProvisioning"
                    @click="handleActionClick"
                  >
                    {{ row.actionLabel }}
                  </button>
                  <span v-else class="small muted">—</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <EmptyState
          v-else
          title="No prerequisite checks loaded"
          description="Verify your site connection in Step 1 or click Re-run checks."
        >
          <template #action>
            <button type="button" class="btn btn-secondary btn-sm" @click="runChecks">
              Re-run checks
            </button>
          </template>
        </EmptyState>
      </section>

      <!-- Info Note -->
      <div class="note">
        <Info :size="16" class="ic" />
        <span>
          Generated test records use <span class="mono">PerfProof Customer</span> and
          <span class="mono">PERF-ITEM-</span> prefixes so your real business data stays untouched. To remove them later, open
          <b>··· → Remove test data</b>.
        </span>
      </div>
    </div>

    <!-- Sticky Footer Bar: Step 2 of 4 -->
    <footer class="footbar">
      <div class="footbar-inner">
        <div class="foot-left">
          <span class="muted">Step 2 of 4</span>
          <span v-if="allReady && tableRows.length" class="small" style="color: var(--green); display: inline-flex; align-items: center; gap: 6px;">
            <CheckCircle2 :size="14" />
            All prerequisites ready
          </span>
          <span v-else-if="missingCount > 0" class="foot-warn">
            {{ missingCount }} check{{ missingCount > 1 ? 's need' : ' needs' }} attention (will auto-create on continue)
          </span>
        </div>
        <div class="foot-right">
          <button
            type="button"
            class="btn btn-secondary"
            @click="router.push('/connections')"
          >
            <ArrowLeft :size="15" />
            <span>Back</span>
          </button>
          <button
            type="button"
            class="btn btn-primary"
            :disabled="isProvisioning"
            @click="continueToLoadTest"
          >
            <span>{{ missingCount > 0 ? 'Create & continue' : 'Continue to load test' }}</span>
            <ArrowRight :size="15" />
          </button>
        </div>
      </div>
    </footer>

    <!-- Natural Language Prompt Modal -->
    <Teleport to="body">
      <div
        v-if="showPromptModal"
        class="modal-overlay"
        @click.self="!isApplyingPrompt && (showPromptModal = false)"
      >
        <div class="modal-card" role="dialog" aria-modal="true" aria-label="Describe workload requirements">
          <div class="modal-header">
            <h3>Describe workload in plain English</h3>
            <button
              type="button"
              class="icon-btn"
              :disabled="isApplyingPrompt"
              @click="showPromptModal = false"
            >
              <X :size="16" />
            </button>
          </div>
          <div class="modal-body">
            <p class="small muted" style="margin-bottom: 10px;">
              Tell PerfProof how many concurrent users, customers, and items you need. It will configure and create any missing data.
            </p>
            <textarea
              v-model="promptInput"
              class="modal-textarea"
              :disabled="isApplyingPrompt"
              placeholder="e.g. 100 users for Sales Order with 30 customers, address and phone"
            ></textarea>

            <div class="example-chips">
              <button
                v-for="ex in promptExamples"
                :key="ex"
                type="button"
                class="example-chip"
                :disabled="isApplyingPrompt"
                @click="promptInput = ex"
              >
                {{ ex }}
              </button>
            </div>

            <!-- Live Transparent Progress Panel -->
            <div v-if="isApplyingPrompt && progressState" class="proc-panel" style="margin-top: 14px;">
              <div class="proc-head">
                <div class="proc-title">
                  <span class="proc-spinner"></span>
                  <span>{{ progressState.message }}</span>
                </div>
                <div class="proc-meta">
                  <span>{{ progressState.pct }}%</span>
                  <span>·</span>
                  <span>{{ elapsedSec }}s</span>
                </div>
              </div>
              <div class="progress-track">
                <div class="progress-fill" :style="{ width: progressState.pct + '%' }"></div>
              </div>
              <div
                v-if="progressState.target_summary && progressState.target_summary.target_customers"
                class="small muted"
              >
                Target: {{ progressState.target_summary.target_users }} users ·
                {{ progressState.target_summary.target_customers }} customers ·
                {{ progressState.target_summary.target_items }} items
              </div>
              <div v-if="progressState.steps && progressState.steps.length" class="proc-steps">
                <div
                  v-for="st in progressState.steps"
                  :key="st.key"
                  class="proc-step"
                  :class="{ done: st.status === 'done', active: st.status === 'in_progress' }"
                >
                  <div class="proc-step-left">
                    <span v-if="st.status === 'in_progress'" class="proc-spinner"></span>
                    <span v-else class="proc-dot">{{ st.status === 'done' ? '✓' : '·' }}</span>
                    <span>{{ st.label }}</span>
                  </div>
                  <span v-if="st.detail" class="mono small muted">{{ st.detail }}</span>
                </div>
              </div>
            </div>
          </div>
          <div class="modal-footer">
            <button
              type="button"
              class="btn btn-secondary"
              :disabled="isApplyingPrompt"
              @click="showPromptModal = false"
            >
              Cancel
            </button>
            <button
              type="button"
              class="btn btn-primary"
              :disabled="isApplyingPrompt"
              @click="applyPrompt"
            >
              <Sparkles :size="14" />
              <span>{{ isApplyingPrompt ? 'Applying & validating...' : 'Apply & validate' }}</span>
            </button>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- Remove Test Data Confirmation Modal -->
    <ConfirmModal
      :open="showCleanupModal"
      title="Remove generated test data?"
      description="PerfProof will delete the test users, PerfProof Customer records, and PERF-ITEM records it created on this test site."
      reason="Your real business records are never touched, and you can re-create test data anytime."
      confirm-text="Remove test data"
      variant="danger"
      :loading="isCleaningUp"
      @confirm="confirmRemoveTestData"
      @cancel="showCleanupModal = false"
    />
  </div>
</template>
