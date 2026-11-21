<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import {
  Users,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Sparkles,
  ArrowRight,
  ShieldCheck,
  Building2,
  Package,
  Layers,
  Trash2,
  Check,
  AlertCircle,
  MapPin,
  Phone,
  Search,
  Eye,
  EyeOff,
  Sliders
} from 'lucide-vue-next'

const router = useRouter()

// Prompt Input State
const prereqPrompt = ref('i want 30 customer detail along with the address and phone nummber to be set for those customer')
const extractedSummary = ref('30 Customers • Address • Phone Number')
const promptExamples = [
  'i want 30 customer detail along with the address and phone nummber to be set for those customer',
  '100 users for Sales Order with 30 customers, address and phone',
  '50 users for Sales Invoice Billing with 10 customers and items',
  '250 users for high-concurrency surge test with 50 customers'
]
const promptPresets = [
  { label: '30 Customers + Contacts', prompt: 'i want 30 customer detail along with the address and phone nummber to be set for those customer' },
  { label: '100 Users · Sales Order', prompt: '100 users for Sales Order with 30 customers, address and phone' },
  { label: '50 Users · Billing Flow', prompt: '50 users for Sales Invoice Billing with 10 customers and items' },
  { label: '250 Users · Surge Test', prompt: '250 users for high-concurrency surge test with 50 customers' }
]

// 1. Target Workflow / Scenario
const selectedScenario = ref('Sales Order')
const scenarioOptions = [
  { label: 'Sales Order Concurrency Flow', value: 'Sales Order', desc: 'Requires Users, Roles, Company, Customers, and Sales Items' },
  { label: 'Sales Invoice Billing Run', value: 'Sales Invoice', desc: 'Requires Users, Accounts, Customers, and Tax Configuration' },
  { label: 'High-Concurrency REST API Benchmark', value: 'REST API', desc: 'Requires User Pool and Auth Keys for concurrent threads' },
  { label: 'Purchase Order Flow', value: 'Purchase Order', desc: 'Requires Purchase Users, Suppliers, and Items' }
]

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

// Execution States
const isChecking = ref(false)
const isProcessing = ref(false)
const processingStatusText = ref('')
const isProvisioning = ref(false)
const isCleaning = ref(false)
const checkResult = ref(null)
const logMessages = ref([])
const provisionedAudit = ref(null)
const showCustomersPreview = ref(true)

const allReady = computed(() => checkResult.value?.all_ready || false)
const missingCount = computed(() => checkResult.value?.missing_count || 0)
const sampleCustomers = computed(() => checkResult.value?.sample_customers || [])

function parsePromptClient(text) {
  const p = (text || '').toLowerCase().trim()
  const custMatch = p.match(/(\d+)\s*(?:test\s*)?customers?/)
  const targetCustomers = custMatch ? parseInt(custMatch[1], 10) : null

  const userMatch = p.match(/(\d+)\s*(?:virtual\s*|concurrent\s*)?(?:users?|vus?|threads?)/)
  const targetUsers = userMatch ? parseInt(userMatch[1], 10) : null

  const itemMatch = p.match(/(\d+)\s*(?:test\s*)?(?:sales\s*)?(?:items?|products?|skus?)/)
  const targetItems = itemMatch ? parseInt(itemMatch[1], 10) : null

  const hasAddress = /address|location|street/.test(p)
  const hasPhone = /phone|mobile|contact|num+ber|tel/.test(p)

  let scenario = null
  if (/invoice|billing/.test(p)) scenario = 'Sales Invoice'
  else if (/purchase|supplier/.test(p)) scenario = 'Purchase Order'
  else if (/rest|api|benchmark/.test(p)) scenario = 'REST API'
  else if (/sales order|order/.test(p)) scenario = 'Sales Order'

  return {
    target_customers: targetCustomers,
    target_users: targetUsers,
    target_items: targetItems,
    require_address: hasAddress,
    require_phone: hasPhone,
    scenario
  }
}

function onPromptInput() {
  const p = parsePromptClient(prereqPrompt.value)
  if (p.target_customers) targetCustomers.value = p.target_customers
  if (p.target_users) targetUsers.value = p.target_users
  if (p.target_items) targetItems.value = p.target_items
  if (p.require_address) requireAddress.value = true
  if (p.require_phone) requirePhone.value = true
  if (p.scenario) selectedScenario.value = p.scenario

  const items = []
  items.push(`${targetCustomers.value} Customers`)
  if (requireAddress.value) items.push('Address')
  if (requirePhone.value) items.push('Phone Number')
  items.push(`${targetUsers.value} Users`)
  items.push(`${targetItems.value} Items`)
  extractedSummary.value = items.join(' • ')
}

function useExamplePrompt(example) {
  prereqPrompt.value = example
  onPromptInput()
  validateAndAutoProvision()
}

async function validateAndAutoProvision() {
  if (!prereqPrompt.value || !prereqPrompt.value.trim()) {
    prereqPrompt.value = 'i want 30 customer detail along with the address and phone nummber to be set for those customer'
  }
  onPromptInput()

  isProcessing.value = true
  processingStatusText.value = 'Validating requirements against system database and auto-provisioning...'
  logMessages.value = [
    `Analyzing requirement prompt: "${prereqPrompt.value}"...`,
    `Target: ${targetUsers.value} Users, ${targetCustomers.value} Customers, ${targetItems.value} Items...`,
    'Step 1: Validating against existing database records...',
    'Step 2: Auto-provisioning any missing test entities...',
    'Step 3: Verifying primary billing addresses and contact phone numbers...'
  ]

  try {
    const res = await api.validateAndProvision(
      selectedScenario.value,
      targetUsers.value,
      null,
      targetCustomers.value,
      targetItems.value,
      requireAddress.value,
      requirePhone.value,
      prereqPrompt.value
    )

    if (res.action_details) {
      provisionedAudit.value = {
        message: res.message,
        details: res.action_details,
        counts: res.created_counts,
        was_already_ready: res.was_already_ready
      }
    }

    if (res.refreshed_check) {
      checkResult.value = res.refreshed_check
      if (res.refreshed_check.target_customers) targetCustomers.value = res.refreshed_check.target_customers
      if (res.refreshed_check.target_users) targetUsers.value = res.refreshed_check.target_users
      if (res.refreshed_check.target_items) targetItems.value = res.refreshed_check.target_items
    }

    showCustomersPreview.value = true
    logMessages.value.push(`✓ ${res.message || 'Prerequisites validated and ready.'}`)
  } catch (err) {
    console.error('Failed to validate and provision prerequisites:', err)
    logMessages.value.push(`Error: ${err.message || 'Validation failed'}`)
    alert(err.message || 'Failed to validate and provision prerequisites')
  } finally {
    isProcessing.value = false
    processingStatusText.value = ''
  }
}

async function inspectOnly() {
  if (!prereqPrompt.value || !prereqPrompt.value.trim()) {
    prereqPrompt.value = 'i want 30 customer detail along with the address and phone nummber to be set for those customer'
  }
  onPromptInput()

  isChecking.value = true
  try {
    const res = await api.checkPrerequisites(
      selectedScenario.value,
      targetUsers.value,
      null,
      targetCustomers.value,
      targetItems.value,
      requireAddress.value,
      requirePhone.value,
      prereqPrompt.value
    )
    checkResult.value = res
  } catch (err) {
    alert(err.message || 'Failed to inspect prerequisites')
  } finally {
    isChecking.value = false
  }
}

async function runCheck() {
  await inspectOnly()
}

async function runProvision() {
  isProvisioning.value = true
  provisionedAudit.value = null
  logMessages.value = [
    `Checking prerequisites for scenario: "${selectedScenario.value}"...`,
    `Target: ${targetUsers.value} Users, ${targetCustomers.value} Customers, ${targetItems.value} Items...`,
    'Validating company and fiscal environment...',
    `Creating virtual user accounts (perfproof_user_001 to perfproof_user_${String(targetUsers.value).padStart(3, '0')})...`,
    'Assigning Sales User & Accounts User security roles...',
    'Generating REST API access keys and standard credentials (PerfProof@123)...',
    `Provisioning ${targetCustomers.value} test customer master records...`,
    requireAddress.value ? 'Creating and linking primary billing/shipping addresses...' : 'Skipping address creation...',
    requirePhone.value ? 'Creating and linking primary contacts and phone numbers...' : 'Skipping phone creation...',
    `Verifying ${targetItems.value} sales items with Standard Selling prices...`,
    'Finalizing system verification...'
  ]

  try {
    const res = await api.provisionPrerequisites(
      selectedScenario.value,
      targetUsers.value,
      null,
      targetCustomers.value,
      targetItems.value,
      requireAddress.value,
      requirePhone.value,
      prereqPrompt.value
    )

    if (res.action_details) {
      provisionedAudit.value = {
        message: res.message,
        details: res.action_details,
        counts: res.created_counts
      }
    }

    if (res.refreshed_check) {
      checkResult.value = res.refreshed_check
    } else {
      await inspectOnly()
    }

    showCustomersPreview.value = true
    logMessages.value.push(
      `✓ ${res.message || 'Successfully provisioned all prerequisites.'}`
    )
  } catch (err) {
    logMessages.value.push(`Error: ${err.message || 'Provisioning failed'}`)
    alert(err.message || 'Failed to provision prerequisites')
  } finally {
    isProvisioning.value = false
  }
}

async function runCleanup() {
  if (!confirm('Are you sure you want to clean up all synthetic PerfProof test users, customers, linked addresses, contacts, and items? Existing real business data will not be touched.')) {
    return
  }

  isCleaning.value = true
  try {
    const res = await api.cleanupPrerequisites()
    alert(res.message || 'Cleanup completed.')
    provisionedAudit.value = null
    await inspectOnly()
    logMessages.value.push(`✓ ${res.message || 'Test data purged.'}`)
  } catch (err) {
    alert(err.message || 'Failed to cleanup test data')
  } finally {
    isCleaning.value = false
  }
}

function proceedToLoadTest() {
  router.push({
    path: '/load-test',
    query: {
      users: targetUsers.value,
      scenario: selectedScenario.value,
      from_prereq: '1'
    }
  })
}

onMounted(() => {
  onPromptInput()
  inspectOnly()
})
</script>

<template>
  <div class="prereq-container">
    <!-- Header Banner -->
    <div class="prereq-header-card">
      <div class="phc-left">
        <h2 class="phc-title">Test Prerequisites & Data Seeding</h2>
        <p class="phc-subtitle">
          Inspect system prerequisites, generate virtual test users, and seed master catalogs.
        </p>
      </div>

      <div class="phc-actions">
        <button
          type="button"
          class="btn-white"
          :disabled="isChecking"
          @click="runCheck"
        >
          <RefreshCw :size="14" :class="{ 'animate-spin': isChecking }" />
          <span>{{ isChecking ? 'Inspecting...' : 'Inspect Readiness' }}</span>
        </button>

        <button
          type="button"
          class="btn-white text-danger"
          :disabled="isCleaning"
          title="Remove all synthetic test users, customers, and items"
          @click="runCleanup"
        >
          <Trash2 :size="14" />
          <span>Purge Test Data</span>
        </button>
      </div>
    </div>

    <!-- Unified Workload Profile & Natural Language Seeding Panel -->
    <div class="ui-card workload-config-card">
      <div class="wcc-top-row">
        <div class="wcc-title-wrap">
          <Sliders :size="15" class="text-brand" />
          <h3 class="wcc-title">Target Workload Profile</h3>
          <span class="wcc-sub">Configure scale parameters or seed data with natural language</span>
        </div>
        <span v-if="extractedSummary" class="extracted-pill font-mono">
          ✓ Configured: {{ extractedSummary }}
        </span>
      </div>

      <!-- Parameters Grid: Scenario, VUs, Customers, Items -->
      <div class="wcc-params-grid">
        <!-- Target Scenario -->
        <div class="param-cell cell-scenario">
          <label class="param-label">Target Workflow</label>
          <select v-model="selectedScenario" class="param-select" @change="runCheck">
            <option v-for="sc in scenarioOptions" :key="sc.value" :value="sc.value">
              {{ sc.label }}
            </option>
          </select>
        </div>

        <!-- Target Virtual Users -->
        <div class="param-cell cell-users">
          <label class="param-label">Target Virtual Users</label>
          <div class="cell-input-presets">
            <input
              v-model.number="targetUsers"
              type="number"
              min="1"
              max="1000"
              class="param-input-num font-mono"
              @change="runCheck"
            />
            <div class="preset-segmented">
              <button
                v-for="p in userPresets"
                :key="p"
                type="button"
                :class="['seg-btn', { active: targetUsers === p }]"
                @click="targetUsers = p; runCheck()"
              >
                {{ p }}
              </button>
            </div>
          </div>
        </div>

        <!-- Target Customers -->
        <div class="param-cell cell-customers">
          <label class="param-label">Target Customers</label>
          <div class="cell-input-presets">
            <input
              v-model.number="targetCustomers"
              type="number"
              min="1"
              max="500"
              class="param-input-num font-mono"
              @change="runCheck"
            />
            <div class="preset-segmented">
              <button
                v-for="c in customerPresets"
                :key="c"
                type="button"
                :class="['seg-btn', { active: targetCustomers === c }]"
                @click="targetCustomers = c; runCheck()"
              >
                {{ c }}
              </button>
            </div>
          </div>
        </div>

        <!-- Target Items -->
        <div class="param-cell cell-items">
          <label class="param-label">Sales Items</label>
          <div class="cell-input-presets">
            <input
              v-model.number="targetItems"
              type="number"
              min="1"
              max="100"
              class="param-input-num font-mono"
              @change="runCheck"
            />
            <div class="preset-segmented">
              <button
                v-for="it in itemPresets"
                :key="it"
                type="button"
                :class="['seg-btn', { active: targetItems === it }]"
                @click="targetItems = it; runCheck()"
              >
                {{ it }}
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Checkboxes Row -->
      <div class="wcc-checkboxes-row">
        <label class="checkbox-label">
          <input
            v-model="requireAddress"
            type="checkbox"
            class="checkbox-input"
            @change="runCheck"
          />
          <span class="cb-text">
            <MapPin :size="13" class="cb-icon" /> Set Customer Addresses
          </span>
        </label>

        <label class="checkbox-label">
          <input
            v-model="requirePhone"
            type="checkbox"
            class="checkbox-input"
            @change="runCheck"
          />
          <span class="cb-text">
            <Phone :size="13" class="cb-icon" /> Set Customer Phone Numbers
          </span>
        </label>
      </div>

      <div class="wcc-divider"></div>

      <!-- Sleek Natural Language Seeding Input Row -->
      <div class="wcc-prompt-section">
        <div class="prompt-input-row">
          <div class="prompt-input-wrap">
            <Sparkles :size="14" class="prompt-icon text-brand" />
            <input
              v-model="prereqPrompt"
              type="text"
              class="prompt-input"
              placeholder="e.g. 100 users for Sales Order with 30 customers, address and phone"
              @input="onPromptInput"
              @keydown.enter="validateAndAutoProvision"
            />
          </div>

          <button
            type="button"
            class="btn-provision-action"
            :disabled="isProcessing || isChecking"
            @click="validateAndAutoProvision"
          >
            <RefreshCw v-if="isProcessing" :size="13" class="animate-spin" />
            <Sparkles v-else :size="13" />
            <span>{{ isProcessing ? 'Provisioning...' : 'Auto-Provision Prerequisites' }}</span>
          </button>

          <button
            type="button"
            class="btn-inspect-action"
            :disabled="isProcessing || isChecking"
            title="Inspect existing records without seeding new records"
            @click="inspectOnly"
          >
            <RefreshCw v-if="isChecking" :size="13" class="animate-spin" />
            <Search v-else :size="13" />
            <span>{{ isChecking ? 'Inspecting...' : 'Inspect System Only' }}</span>
          </button>
        </div>

        <!-- Preset Chips -->
        <div class="preset-chips-row">
          <span class="chips-label">Quick Scenarios:</span>
          <button
            v-for="(p, idx) in promptPresets"
            :key="idx"
            type="button"
            class="preset-chip-btn"
            @click="useExamplePrompt(p.prompt)"
          >
            {{ p.label }}
          </button>
        </div>
      </div>

      <!-- Execution Status Pipeline Banner -->
      <div v-if="isProcessing" class="pic-processing-banner">
        <RefreshCw :size="14" class="animate-spin text-brand" />
        <span>{{ processingStatusText }}</span>
      </div>
    </div>

    <!-- What Was Done: Post-Provisioning Summary Box -->
    <div v-if="provisionedAudit" class="ui-card provision-summary-card">
      <div class="psc-head">
        <CheckCircle2 :size="24" class="text-success" />
        <div>
          <h3 class="psc-title">
            {{ provisionedAudit.was_already_ready ? 'Prerequisites Verified in System' : 'Prerequisites Successfully Provisioned' }}
          </h3>
          <p class="psc-subtitle">
            {{ provisionedAudit.message || 'All requested entities are verified and ready for testing.' }}
          </p>
        </div>

        <button
          type="button"
          class="btn-ghost-sm"
          @click="showCustomersPreview = !showCustomersPreview"
        >
          <component :is="showCustomersPreview ? EyeOff : Eye" :size="14" />
          <span>{{ showCustomersPreview ? 'Hide Customer Table' : 'Preview Customer Table' }}</span>
        </button>
      </div>

      <div class="psc-items-list">
        <div v-for="(item, idx) in provisionedAudit.details" :key="idx" class="psc-item">
          <Check :size="16" class="text-success" />
          <span>{{ item }}</span>
        </div>
      </div>

      <!-- Customer Details Preview Table -->
      <div v-if="showCustomersPreview && sampleCustomers.length" class="customer-preview-table-wrap">
        <table class="cust-table">
          <thead>
            <tr>
              <th>Customer Name</th>
              <th>Primary Billing Address</th>
              <th>Phone Number</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in sampleCustomers" :key="c.name">
              <td class="font-mono text-bold">{{ c.name }}</td>
              <td>{{ c.address }}</td>
              <td class="font-mono text-phone">{{ c.phone }}</td>
              <td><span class="badge-ready">✓ Verified & Linked</span></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="psc-footer">
        <span class="psc-hint">All requested users, customers (with address & phone), and catalog items are ready in database.</span>
        <button
          type="button"
          class="btn-proceed-primary"
          @click="proceedToLoadTest"
        >
          <span>Launch Load Test with {{ targetUsers }} Users →</span>
        </button>
      </div>
    </div>

    <!-- Overall Readiness Verdict Banner -->
    <div v-if="checkResult" :class="['verdict-card', allReady ? 'verdict-ready' : 'verdict-missing']">
      <div class="vc-icon">
        <CheckCircle2 v-if="allReady" :size="28" class="text-success" />
        <AlertCircle v-else :size="28" class="text-warning" />
      </div>

      <div class="vc-body">
        <div class="vc-headline-row">
          <h3 class="vc-title">
            {{ allReady ? `Ready for ${targetUsers} Users & ${targetCustomers} Customers` : 'Prerequisites Incomplete for Target Load' }}
          </h3>
          <span :class="['vc-badge', allReady ? 'badge-ready' : 'badge-warning']">
            {{ allReady ? 'READY' : `${missingCount} ACTION(S) REQUIRED` }}
          </span>
        </div>

        <p class="vc-desc">{{ checkResult.summary }}</p>
      </div>

      <div class="vc-action">
        <button
          v-if="!allReady"
          type="button"
          class="btn-provision-primary"
          :disabled="isProvisioning"
          @click="runProvision"
        >
          <Sparkles :size="16" />
          <span>{{ isProvisioning ? 'Provisioning...' : 'Provision All Prerequisites' }}</span>
        </button>

        <button
          v-else
          type="button"
          class="btn-proceed-primary"
          @click="proceedToLoadTest"
        >
          <span>Launch Load Test</span>
          <ArrowRight :size="16" />
        </button>
      </div>
    </div>

    <!-- Detailed Inspection Grid (6 Cards in Standard 3x2 Grid) -->
    <div v-if="checkResult" class="checklist-grid">
      <div
        v-for="c in checkResult.checks"
        :key="c.id"
        :class="['check-item-card', `status-${c.status}`]"
      >
        <div class="cic-head">
          <div class="cic-title-group">
            <span class="cic-cat">{{ c.category }}</span>
            <h4 class="cic-title">{{ c.title }}</h4>
          </div>

          <span :class="['cic-badge', `badge-${c.status}`]">
            {{ c.status === 'ready' ? 'READY' : (c.status === 'warning' ? 'REVIEW' : 'MISSING') }}
          </span>
        </div>

        <!-- Standard Metric & Indicator Zone (Equal Height across all 6 cards) -->
        <div class="cic-metric-zone">
          <template v-if="c.required">
            <div class="cic-metric">
              <span class="metric-val font-mono">{{ c.current }}</span>
              <span class="metric-total">/ {{ c.required }} required</span>
            </div>
            <div class="cic-track">
              <div
                class="cic-fill"
                :style="{ width: `${Math.min(100, Math.round((c.current / c.required) * 100))}%` }"
                :class="{ 'fill-complete': c.current >= c.required }"
              ></div>
            </div>
          </template>
          <template v-else>
            <div class="cic-metric">
              <span class="metric-val font-mono">
                {{ c.id === 'roles' ? '2' : (c.id === 'company' ? '1' : (c.id === 'warehouse' ? '5' : '1')) }}
              </span>
              <span class="metric-total">
                {{ c.id === 'roles' ? '/ 2 standard roles' : (c.id === 'company' ? '/ 1 default company' : (c.id === 'warehouse' ? '/ 1 stock warehouse' : '/ 1 active entity')) }}
              </span>
            </div>
            <div class="cic-track">
              <div class="cic-fill fill-complete" style="width: 100%;"></div>
            </div>
          </template>
        </div>

        <p class="cic-detail">{{ c.detail }}</p>
      </div>
    </div>

    <!-- Activity Log / Terminal -->
    <div v-if="logMessages.length" class="ui-card log-card">
      <div class="log-head">
        <h4 class="log-title">Provisioning Activity Log</h4>
        <span class="log-count">{{ logMessages.length }} events</span>
      </div>

      <div class="log-body">
        <div v-for="(msg, idx) in logMessages" :key="idx" class="log-line font-mono">
          <span class="log-idx">&gt;</span>
          <span>{{ msg }}</span>
        </div>
      </div>
    </div>

    <!-- Sticky Bottom Navigation Bar -->
    <div class="bottom-step-bar">
      <div class="bsb-message">
        <CheckCircle2 :size="16" class="text-emerald" />
        <span>{{ allReady ? 'Prerequisites verified and ready — proceed to load test.' : 'Review prerequisites above, or auto-provision test data.' }}</span>
      </div>
      <button type="button" class="btn-step-next" @click="proceedToLoadTest">
        <span>Next: Run the load test</span>
        <ArrowRight :size="15" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.prereq-container {
  display: flex;
  flex-direction: column;
  gap: 18px;
  max-width: 1200px;
  margin: 0 auto;
}

/* Header Card */
.prereq-header-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 18px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.phc-title {
  font-size: 18px;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 4px;
}

.phc-subtitle {
  font-size: 13px;
  color: #64748b;
  line-height: 1.4;
}

.phc-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.text-danger {
  color: #b91c1c;
}
.text-danger:hover {
  background-color: #fef2f2 !important;
  border-color: #fca5a5 !important;
}

/* Prompt Input Card */
.prompt-input-card {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 10px;
  padding: 18px 24px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.pic-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pic-label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13.5px;
  font-weight: 700;
  color: #0f172a;
}

.extracted-pill {
  font-size: 12px;
  font-weight: 600;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #1d4ed8;
  padding: 2px 10px;
  border-radius: 999px;
}

/* Workload Profile & Natural Language Configuration Card */
.workload-config-card {
  background: var(--surface, #ffffff);
  border: 1px solid var(--border, #e2e8f0);
  border-radius: 8px;
  padding: 18px 20px;
  margin-bottom: 20px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.wcc-top-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.wcc-title-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
}

.wcc-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--ink, #0f172a);
}

.wcc-sub {
  font-size: 12px;
  color: var(--ink-muted, #64748b);
  margin-left: 4px;
}

.extracted-pill {
  font-size: 11px;
  font-weight: 600;
  background: var(--brand-light, #eff6ff);
  border: 1px solid var(--brand-border, #bfdbfe);
  color: var(--brand, #2563eb);
  padding: 2px 8px;
  border-radius: 4px;
}

.wcc-params-grid {
  display: grid;
  grid-template-columns: 1.8fr 1.3fr 1.3fr 1fr;
  gap: 16px;
  align-items: flex-end;
}

@media (max-width: 1080px) {
  .wcc-params-grid {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 640px) {
  .wcc-params-grid {
    grid-template-columns: 1fr;
  }
}

.param-cell {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.cell-input-presets {
  display: flex;
  align-items: center;
  gap: 6px;
}

.param-select {
  height: 36px;
  padding: 0 10px;
  font-size: 12.5px;
  font-weight: 600;
  border: 1px solid var(--border, #cbd5e1);
  border-radius: 6px;
  background: var(--surface, #ffffff);
  color: var(--ink, #0f172a);
  outline: none;
  cursor: pointer;
  transition: all 0.15s ease;
  width: 100%;
}

.param-select:focus {
  border-color: var(--brand, #2563eb);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

.param-input-num {
  width: 58px;
  height: 36px;
  padding: 0 6px;
  font-size: 13px;
  font-weight: 700;
  border: 1px solid var(--border, #cbd5e1);
  border-radius: 6px;
  background: var(--surface, #ffffff);
  color: var(--ink, #0f172a);
  text-align: center;
  outline: none;
  flex-shrink: 0;
}

.param-input-num:focus {
  border-color: var(--brand, #2563eb);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

.preset-segmented {
  display: flex;
  background: var(--surface-subtle, #f1f5f9);
  border-radius: 6px;
  padding: 2px;
  gap: 2px;
  flex: 1;
}

.seg-btn {
  flex: 1;
  padding: 4px 6px;
  font-size: 11px;
  font-weight: 600;
  border: none;
  border-radius: 4px;
  background: transparent;
  color: var(--ink-secondary, #475569);
  cursor: pointer;
  transition: all 0.15s ease;
  text-align: center;
  white-space: nowrap;
}

.seg-btn:hover {
  color: var(--ink, #0f172a);
}

.seg-btn.active {
  background: var(--surface, #ffffff);
  color: var(--brand, #2563eb);
  font-weight: 700;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.08);
}

.wcc-checkboxes-row {
  display: flex;
  gap: 24px;
  align-items: center;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 7px;
  cursor: pointer;
  user-select: none;
}

.checkbox-input {
  width: 15px;
  height: 15px;
  accent-color: var(--brand, #2563eb);
  cursor: pointer;
}

.cb-text {
  font-size: 12px;
  font-weight: 600;
  color: var(--ink-secondary, #334155);
  display: flex;
  align-items: center;
  gap: 5px;
}

.cb-icon {
  color: var(--brand, #2563eb);
}

.wcc-divider {
  height: 1px;
  background-color: var(--border-subtle, #f1f5f9);
  margin: 2px 0;
}

.wcc-prompt-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.prompt-input-row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.prompt-input-wrap {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--surface-subtle, #f8fafc);
  border: 1px solid var(--border, #cbd5e1);
  border-radius: 6px;
  padding: 0 12px;
  height: 38px;
  transition: all 0.15s ease;
}

.prompt-input-wrap:focus-within {
  background: var(--surface, #ffffff);
  border-color: var(--brand, #2563eb);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

.prompt-icon {
  flex-shrink: 0;
}

.prompt-input {
  flex: 1;
  border: none;
  background: transparent;
  outline: none;
  font-size: 12.5px;
  color: var(--ink, #0f172a);
}

.prompt-input::placeholder {
  color: var(--ink-faint, #94a3b8);
}

.btn-provision-action {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--brand, #2563eb);
  color: #ffffff;
  border: none;
  height: 38px;
  padding: 0 16px;
  border-radius: 6px;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.15s ease;
}

.btn-provision-action:hover {
  background: var(--brand-hover, #1d4ed8);
}

.btn-inspect-action {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--surface, #ffffff);
  color: var(--ink, #334155);
  border: 1px solid var(--border, #cbd5e1);
  height: 38px;
  padding: 0 14px;
  border-radius: 6px;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.15s ease;
}

.btn-inspect-action:hover {
  background: var(--surface-subtle, #f1f5f9);
}

.preset-chips-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.chips-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--ink-muted, #64748b);
  margin-right: 2px;
}

.preset-chip-btn {
  font-size: 11.5px;
  font-weight: 500;
  color: var(--ink-secondary, #475569);
  background: var(--surface-subtle, #f1f5f9);
  border: 1px solid var(--border, #e2e8f0);
  border-radius: 4px;
  padding: 2px 9px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.preset-chip-btn:hover {
  background: var(--border, #e2e8f0);
  color: var(--ink, #0f172a);
}

.pic-processing-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--brand-light, #eff6ff);
  border: 1px solid var(--brand-border, #bfdbfe);
  color: var(--brand, #1d4ed8);
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 12.5px;
  font-weight: 500;
}

/* Provisioning Summary Card */
.provision-summary-card {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 10px;
  padding: 20px 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.psc-head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.psc-title {
  font-size: 16px;
  font-weight: 700;
  color: #166534;
}

.psc-subtitle {
  font-size: 13px;
  color: #15803d;
}

.psc-items-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  background: #ffffff;
  border: 1px solid #bbf7d0;
  border-radius: 8px;
  padding: 14px 18px;
  margin-bottom: 14px;
}

.psc-item {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  color: #1e293b;
  font-weight: 500;
}

.customer-preview-table-wrap {
  margin-bottom: 14px;
  overflow-x: auto;
  background: #ffffff;
  border: 1px solid #bbf7d0;
  border-radius: 8px;
}

.cust-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.cust-table th {
  text-align: left;
  padding: 8px 12px;
  background: #f8fafc;
  color: #64748b;
  font-weight: 700;
  border-bottom: 1px solid #e2e8f0;
  font-size: 11px;
  text-transform: uppercase;
}

.cust-table td {
  padding: 8px 12px;
  border-bottom: 1px solid #f1f5f9;
  color: #334155;
}

.psc-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.psc-hint {
  font-size: 12px;
  color: #166534;
}

/* Verdict Card */
.verdict-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 14px 20px;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
  margin-bottom: 20px;
}

.verdict-ready {
  background-color: var(--good-bg, #f0fdf4);
  border: 1px solid var(--good-border, #bbf7d0);
}

.verdict-missing {
  background-color: var(--warn-bg, #fffbeb);
  border: 1px solid var(--warn-border, #fde68a);
}

.vc-icon {
  flex-shrink: 0;
}

.vc-body {
  flex: 1;
}

.vc-headline-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 4px;
}

.vc-title {
  font-size: 16px;
  font-weight: 700;
  color: #0f172a;
}

.vc-badge {
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 4px;
  letter-spacing: 0.04em;
}

.badge-ready {
  background: #dcfce7;
  color: #15803d;
}

.badge-warning {
  background: #fef3c7;
  color: #b45309;
}

.vc-desc {
  font-size: 13px;
  color: #475569;
  line-height: 1.4;
}

.vc-action {
  flex-shrink: 0;
}

.btn-provision-primary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: #4f46e5;
  color: #ffffff;
  padding: 10px 18px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  border: none;
  cursor: pointer;
  box-shadow: 0 2px 4px rgba(79, 70, 229, 0.2);
  transition: all 0.15s ease;
}

.btn-provision-primary:hover {
  background: #4338ca;
}

.btn-proceed-primary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: #16a34a;
  color: #ffffff;
  padding: 10px 18px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  border: none;
  cursor: pointer;
  box-shadow: 0 2px 4px rgba(22, 163, 74, 0.2);
  transition: all 0.15s ease;
}

.btn-proceed-primary:hover {
  background: #15803d;
}

/* Checklist Grid (6 Cards in Standardized 3x2 Matrix) */
.checklist-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

@media (max-width: 1080px) {
  .checklist-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 680px) {
  .checklist-grid {
    grid-template-columns: 1fr;
  }
}

.check-item-card {
  background: var(--surface, #ffffff);
  border: 1px solid var(--border, #e2e8f0);
  border-radius: 8px;
  padding: 16px 18px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: 165px;
  min-height: 165px;
  box-sizing: border-box;
  transition: all 0.15s ease;
}

.check-item-card:hover {
  border-color: var(--brand, #2563eb);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
}

.check-item-card.status-ready {
  border: 1px solid var(--border, #e2e8f0);
}

.check-item-card.status-missing {
  border-color: rgba(239, 68, 68, 0.35);
  background-color: var(--crit-bg, #fef2f2);
}

.check-item-card.status-warning {
  border-color: rgba(245, 158, 11, 0.35);
  background-color: var(--warn-bg, #fffbeb);
}

.cic-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
}

.cic-title-group {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
  min-width: 0;
}

.cic-cat {
  font-size: 10px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--ink-muted, #94a3b8);
}

.cic-title {
  font-size: 13.5px;
  font-weight: 700;
  color: var(--ink, #0f172a);
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.cic-badge {
  font-size: 10px;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 4px;
  letter-spacing: 0.04em;
  flex-shrink: 0;
}

.badge-ready {
  background: var(--good-bg, #ecfdf5);
  color: var(--good-text, #059669);
  border: 1px solid var(--good-border, #a7f3d0);
}

.badge-missing {
  background: var(--crit-bg, #fef2f2);
  color: var(--crit-text, #b91c1c);
  border: 1px solid var(--crit-border, #fecaca);
}

.badge-warning {
  background: var(--warn-bg, #fffbeb);
  color: var(--warn-text, #b45309);
  border: 1px solid var(--warn-border, #fde68a);
}

.cic-metric-zone {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 6px;
  height: 40px;
  min-height: 40px;
  margin: 4px 0;
}

.cic-metric {
  display: flex;
  align-items: baseline;
  gap: 6px;
}

.metric-val {
  font-size: 18px;
  font-weight: 800;
  color: var(--ink, #0f172a);
  line-height: 1;
}

.metric-total {
  font-size: 11.5px;
  color: var(--ink-muted, #64748b);
  font-weight: 500;
}

.cic-track {
  height: 4px;
  background-color: var(--border-subtle, #f1f5f9);
  border-radius: 999px;
  overflow: hidden;
}

.cic-fill {
  height: 100%;
  background-color: var(--brand, #3b82f6);
  border-radius: 999px;
  transition: width 0.3s ease;
}

.cic-fill.fill-complete {
  background-color: var(--good, #10b981);
}

.cic-detail {
  font-size: 11.5px;
  color: var(--ink-secondary, #475569);
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
  margin: 0;
  height: 32px;
}

/* Activity Log */
.log-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.log-head {
  padding: 12px 18px;
  background: #f8fafc;
  border-bottom: 1px solid #e2e8f0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.log-title {
  font-size: 13px;
  font-weight: 700;
  color: #334155;
}

.log-count {
  font-size: 11.5px;
  color: #64748b;
  background: #e2e8f0;
  padding: 2px 8px;
  border-radius: 10px;
}

.log-body {
  padding: 14px 18px;
  max-height: 200px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 6px;
  background: #0f172a;
  color: #f8fafc;
  font-size: 12px;
}

.log-line {
  display: flex;
  gap: 8px;
  line-height: 1.4;
}

.log-idx {
  color: #38bdf8;
  font-weight: bold;
}

/* Common Buttons */
.btn-white {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  padding: 7px 14px;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 600;
  color: #334155;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-white:hover {
  background: #f8fafc;
  color: #0f172a;
}

.btn-ghost-sm {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #ffffff;
  border: 1px solid #bbf7d0;
  padding: 5px 12px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #166534;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-ghost-sm:hover {
  background: #f0fdf4;
}

.text-success {
  color: #16a34a;
}
.text-warning {
  color: #d97706;
}
.text-brand {
  color: #2563eb;
}
.text-bold {
  font-weight: 700;
}
</style>
