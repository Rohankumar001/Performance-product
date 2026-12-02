<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'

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

// Prompt Modal State
const showPromptModal = ref(false)
const promptInput = ref('i want 30 customer detail along with the address and phone nummber to be set for those customer')
const showOverflowMenu = ref(false)

// Execution States
const isChecking = ref(false)
const isProvisioning = ref(false)
const isApplyingPrompt = ref(false)
const checkResult = ref(null)
const lastCheckedText = ref('Just now')

const allReady = computed(() => checkResult.value?.all_ready || false)
const missingCount = computed(() => checkResult.value?.missing_count || 0)
const readyCount = computed(() => {
  const total = tableRows.value.length
  return Math.max(0, total - missingCount.value)
})

const tableRows = computed(() => {
  if (checkResult.value && Array.isArray(checkResult.value.checks) && checkResult.value.checks.length > 0) {
    return checkResult.value.checks.map(c => {
      let sub = c.detail || ''
      let actionLabel = ''
      if (c.id === 'users') {
        sub = 'Users with password login, one per virtual user'
        actionLabel = 'Create users'
      } else if (c.id === 'roles') {
        sub = 'Sales User, Accounts User on every test user'
        actionLabel = 'Assign roles'
      } else if (c.id === 'company') {
        sub = 'Pre production Setup · INR · FY 2026-27'
      } else if (c.id === 'customers') {
        sub = 'With billing address and mobile number'
        actionLabel = 'Create customers'
      } else if (c.id === 'items') {
        sub = 'Price in Standard Selling'
        actionLabel = 'Create items'
      } else if (c.id === 'warehouse') {
        sub = 'Qty in Stores - PPS for delivery steps'
        actionLabel = 'Create stock'
      }

      return {
        id: c.id,
        name: c.title,
        sub,
        required: c.required !== undefined ? c.required : 1,
        found: c.current !== undefined ? c.current : 0,
        status: c.status,
        deficit: c.deficit || 0,
        actionLabel: c.status !== 'ready' ? actionLabel : ''
      }
    })
  }

  // Sensible default structure matching mockup
  return [
    { id: 'users', name: 'Test users', sub: 'Users with password login, one per virtual user', required: targetUsers.value, found: targetUsers.value, status: 'ready', actionLabel: '' },
    { id: 'roles', name: 'Roles', sub: 'Sales User, Accounts User on every test user', required: 2, found: 2, status: 'ready', actionLabel: '' },
    { id: 'company', name: 'Company', sub: 'Pre production Setup · INR · FY 2026-27', required: 1, found: 1, status: 'ready', actionLabel: '' },
    { id: 'customers', name: 'Customers', sub: 'With billing address and mobile number', required: targetCustomers.value, found: targetCustomers.value, status: 'ready', actionLabel: '' },
    { id: 'items', name: 'Items & prices', sub: 'Price in Standard Selling', required: targetItems.value, found: targetItems.value, status: 'ready', actionLabel: '' },
    { id: 'warehouse', name: 'Item stock', sub: 'Qty in Stores - PPS for delivery steps', required: targetItems.value, found: 2, status: 'missing', deficit: 3, actionLabel: 'Create stock' },
  ]
})

async function runChecks() {
  isChecking.value = true
  try {
    const res = await api.checkPrerequisites(
      selectedScenario.value,
      targetUsers.value,
      null,
      targetCustomers.value,
      targetItems.value,
      requireAddress.value,
      requirePhone.value
    )
    checkResult.value = res
    lastCheckedText.value = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  } catch (e) {
    console.warn('Prerequisites inspection failed', e)
  } finally {
    isChecking.value = false
  }
}

async function handleActionClick(row) {
  isProvisioning.value = true
  try {
    await api.provisionPrerequisites(
      selectedScenario.value,
      targetUsers.value,
      null,
      targetCustomers.value,
      targetItems.value,
      requireAddress.value,
      requirePhone.value
    )
    await runChecks()
  } catch (e) {
    alert(e.message || 'Provisioning failed')
  } finally {
    isProvisioning.value = false
  }
}

async function handleRemoveTestData() {
  showOverflowMenu.value = false
  if (!confirm('Are you sure you want to remove all generated PerfProof test records?')) return
  try {
    await api.cleanupPrerequisites()
    await runChecks()
    alert('Test data removed.')
  } catch (e) {
    alert('Failed to remove test data: ' + e.message)
  }
}

async function applyPrompt() {
  if (!promptInput.value.trim() || isApplyingPrompt.value) return
  isApplyingPrompt.value = true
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

    // Call validateAndProvision with prompt to enforce, provision missing, and validate state
    const res = await api.validateAndProvision(
      selectedScenario.value,
      targetUsers.value,
      null,
      targetCustomers.value,
      targetItems.value,
      requireAddress.value,
      requirePhone.value,
      promptInput.value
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
  } catch (err) {
    console.error('Failed to apply prompt requirements:', err)
    alert('Failed to apply and validate requirements: ' + (err.message || err))
    await runChecks()
    showPromptModal.value = false
  } finally {
    isApplyingPrompt.value = false
  }
}

async function continueToLoadTest() {
  if (missingCount.value > 0) {
    isProvisioning.value = true
    try {
      await api.provisionPrerequisites(
        selectedScenario.value,
        targetUsers.value,
        null,
        targetCustomers.value,
        targetItems.value,
        requireAddress.value,
        requirePhone.value
      )
    } catch (_) {}
    finally {
      isProvisioning.value = false
    }
  }
  router.push('/load-test')
}

function onScenarioChange() {
  runChecks()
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

onMounted(() => {
  runChecks()
})
</script>

<template>
  <div class="page-shell">
    <div class="page">
      <!-- Page Header -->
      <div class="page-head">
        <div>
          <h1>Prepare test data</h1>
          <p>Check the site has the users and master data your scenario needs.</p>
        </div>
        <div class="head-actions" style="position: relative;">
          <button
            type="button"
            class="btn btn-secondary"
            :disabled="isChecking"
            @click="runChecks"
          >
            <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20 12a8 8 0 1 1-2.34-5.66"/>
              <path d="M20 4v5h-5"/>
            </svg>
            {{ isChecking ? 'Checking...' : 'Re-run checks' }}
          </button>

          <button
            type="button"
            class="icon-btn bordered"
            title="More options"
            @click="showOverflowMenu = !showOverflowMenu"
          >
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="5" cy="12" r="1"/>
              <circle cx="12" cy="12" r="1"/>
              <circle cx="19" cy="12" r="1"/>
            </svg>
          </button>

          <!-- Overflow Dropdown Menu -->
          <div
            v-if="showOverflowMenu"
            style="position: absolute; right: 0; top: 40px; background: var(--surface); border: 1px solid var(--border); border-radius: 10px; box-shadow: 0 8px 24px rgba(0,0,0,0.08); z-index: 30; min-width: 190px; padding: 6px;"
          >
            <button
              type="button"
              class="btn btn-ghost btn-sm w100"
              style="justify-content: flex-start; color: var(--red);"
              @click="handleRemoveTestData"
            >
              <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 6px;">
                <path d="M4 7h16"/>
                <path d="M10 11v6M14 11v6"/>
                <path d="M6 7l1 13h10l1-13"/>
                <path d="M9 7V4h6v3"/>
              </svg>
              Remove test data
            </button>
          </div>
        </div>
      </div>

      <!-- 1. Choose your workload Card -->
      <section class="card">
        <div class="card-head row">
          <div class="card-title-row">
            <span class="sec-num">1</span>
            <div>
              <h2>Choose your workload</h2>
              <p>The checks below update when you change these values.</p>
            </div>
          </div>
          <a class="link" @click="showPromptModal = true">Describe in words instead</a>
        </div>
        <div class="card-body">
          <div class="wl-grid-2x2">
            <!-- Scenario Select -->
            <div class="field">
              <label>Scenario</label>
              <div class="input select">
                <select v-model="selectedScenario" @change="onScenarioChange">
                  <option v-for="sc in scenarioOptions" :key="sc.value" :value="sc.value">
                    {{ sc.label }}
                  </option>
                </select>
                <svg class="ic muted" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                  <path d="m6 9 6 6 6-6"/>
                </svg>
              </div>
              <div class="help">{{ currentScenarioHelp }}</div>
            </div>

            <!-- Virtual Users Segmented -->
            <div class="field">
              <label>Virtual users (people using the site at once)</label>
              <div class="seg seg-sm">
                <span
                  v-for="u in userPresets"
                  :key="u"
                  class="seg-item"
                  :class="{ on: targetUsers === u }"
                  @click="selectUsers(u)"
                >
                  {{ u }}
                </span>
              </div>
            </div>

            <!-- Customers Segmented -->
            <div class="field">
              <label>Customers</label>
              <div class="seg seg-sm">
                <span
                  v-for="c in customerPresets"
                  :key="c"
                  class="seg-item"
                  :class="{ on: targetCustomers === c }"
                  @click="selectCustomers(c)"
                >
                  {{ c }}
                </span>
              </div>
            </div>

            <!-- Items Segmented -->
            <div class="field">
              <label>Items</label>
              <div class="seg seg-sm">
                <span
                  v-for="it in itemPresets"
                  :key="it"
                  class="seg-item"
                  :class="{ on: targetItems === it }"
                  @click="selectItems(it)"
                >
                  {{ it }}
                </span>
              </div>
            </div>
          </div>

          <div class="divider"></div>

          <div class="inline-row">
            <label class="chk" @click.prevent="requireAddress = !requireAddress; runChecks()">
              <span class="checkbox" :class="{ on: requireAddress }">
                <svg v-if="requireAddress" class="ic" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M20 6 9 17l-5-5"/>
                </svg>
              </span>
              Create a billing address for each customer
            </label>

            <label class="chk" @click.prevent="requirePhone = !requirePhone; runChecks()">
              <span class="checkbox" :class="{ on: requirePhone }">
                <svg v-if="requirePhone" class="ic" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M20 6 9 17l-5-5"/>
                </svg>
              </span>
              Add a mobile number for each customer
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
            <span class="badge badge-green">
              {{ readyCount }} ready
            </span>
            <span v-if="missingCount > 0" class="badge badge-amber">
              {{ missingCount }} needs attention
            </span>
          </div>
        </div>

        <table class="table">
          <thead>
            <tr>
              <th>Requirement</th>
              <th class="r w90">Required</th>
              <th class="r w90">Found</th>
              <th class="w140">Status</th>
              <th class="r w160"></th>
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
                <span v-if="row.status === 'ready'" class="badge badge-green">
                  <span class="bdot"></span>Ready
                </span>
                <span v-else class="badge badge-amber">
                  <span class="bdot"></span>{{ row.deficit > 0 ? `${row.deficit} missing` : 'Needs attention' }}
                </span>
              </td>
              <td class="r">
                <button
                  v-if="row.actionLabel"
                  type="button"
                  class="btn btn-secondary btn-sm"
                  :disabled="isProvisioning"
                  @click="handleActionClick(row)"
                >
                  {{ row.actionLabel }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </section>

      <!-- Info Note -->
      <div class="note">
        <span>
          Test records are tagged <span class="mono">perfproof_run=24</span>. To delete them after the run, open <b>··· → Remove test data.</b>
        </span>
      </div>
    </div>

    <!-- Sticky Footer Bar: Step 2 of 4 -->
    <footer class="footbar">
      <div class="footbar-inner">
        <div class="foot-left">
          <span class="muted">Step 2 of 4</span>
          <span v-if="missingCount > 0" class="foot-warn">
            {{ missingCount }} check{{ missingCount > 1 ? 's need' : ' needs' }} attention
          </span>
        </div>
        <div class="foot-right">
          <button
            type="button"
            class="btn btn-secondary"
            @click="router.push('/connections')"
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
            :disabled="isProvisioning"
            @click="continueToLoadTest"
          >
            Continue to load test
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M5 12h14"/>
              <path d="m13 6 6 6-6 6"/>
            </svg>
          </button>
        </div>
      </div>
    </footer>

    <!-- Natural Language Prompt Modal -->
    <div v-if="showPromptModal" class="modal-overlay" @click.self="!isApplyingPrompt && (showPromptModal = false)">
      <div class="modal-card">
        <div class="modal-header">
          <h3>Describe workload requirements</h3>
          <button type="button" class="icon-btn" :disabled="isApplyingPrompt" @click="showPromptModal = false">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M18 6 6 18M6 6l12 12"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <p class="small muted" style="margin-bottom: 12px;">
            Enter your scenario requirements in plain English. PerfProof will extract user concurrency, customer scale, addresses, and items.
          </p>
          <textarea
            v-model="promptInput"
            class="modal-textarea"
            :disabled="isApplyingPrompt"
            placeholder="e.g. 100 users for Sales Order with 30 customers, address and phone"
          ></textarea>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" :disabled="isApplyingPrompt" @click="showPromptModal = false">Cancel</button>
          <button
            type="button"
            class="btn btn-primary"
            :disabled="isApplyingPrompt"
            @click="applyPrompt"
          >
            {{ isApplyingPrompt ? 'Applying & validating...' : 'Apply & validate' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
