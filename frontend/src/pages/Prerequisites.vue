<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import { setHeader } from '@/headerState'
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
  AlertCircle
} from 'lucide-vue-next'

const router = useRouter()

const selectedScenario = ref('Sales Order')
const scenarioOptions = [
  { label: 'Sales Order Concurrency Flow', value: 'Sales Order', desc: 'Requires Users, Roles, Company, Customers, and Sales Items' },
  { label: 'Sales Invoice Billing Run', value: 'Sales Invoice', desc: 'Requires Users, Accounts, Customers, and Tax Configuration' },
  { label: 'High-Concurrency REST API Benchmark', value: 'REST API', desc: 'Requires User Pool and Auth Keys for concurrent threads' },
]

const targetUsers = ref(100)
const userPresets = [20, 50, 100, 250, 500]

const isChecking = ref(false)
const isProvisioning = ref(false)
const isCleaning = ref(false)
const checkResult = ref(null)
const logMessages = ref([])

const allReady = computed(() => checkResult.value?.all_ready || false)
const missingCount = computed(() => checkResult.value?.missing_count || 0)

async function runCheck() {
  isChecking.value = true
  updateHeader()
  try {
    const res = await api.checkPrerequisites(selectedScenario.value, targetUsers.value)
    checkResult.value = res
  } catch (err) {
    alert(err.message || 'Failed to inspect prerequisites')
  } finally {
    isChecking.value = false
    updateHeader()
  }
}

async function runProvision() {
  isProvisioning.value = true
  logMessages.value = [
    `Initiating provisioning for scenario: "${selectedScenario.value}" (Scale: ${targetUsers.value} users)...`,
    'Validating company and fiscal environment...',
    `Creating virtual user accounts (perfproof_user_001 to perfproof_user_${String(targetUsers.value).padStart(3, '0')})...`,
    'Assigning Sales User & Accounts User security roles...',
    'Generating REST API access keys and standard credentials...',
    'Provisioning multi-customer distribution pool...',
    'Verifying item catalog and Standard Selling price list...',
  ]

  try {
    const res = await api.provisionPrerequisites(selectedScenario.value, targetUsers.value)
    if (res.refreshed_check) {
      checkResult.value = res.refreshed_check
    } else {
      await runCheck()
    }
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
  if (!confirm('Are you sure you want to clean up all synthetic PerfProof test users, customers, and items? Existing real data will not be touched.')) {
    return
  }

  isCleaning.value = true
  try {
    const res = await api.cleanupPrerequisites()
    alert(res.message || 'Cleanup completed.')
    await runCheck()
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

function updateHeader() {
  setHeader({
    breadcrumb: 'Setup / Test Prerequisites',
    title: 'Test Prerequisites & Data Seeding',
    pill: allReady.value
      ? { text: 'System Ready', type: 'ok', dot: true }
      : { text: `Deficit · ${missingCount.value} items`, type: 'bad', dot: true },
    actions: [
      {
        id: 'inspect-prereq',
        label: isChecking.value ? 'Inspecting...' : 'Inspect Readiness',
        icon: RefreshCw,
        variant: 'secondary',
        onClick: runCheck
      },
      {
        id: 'proceed-load-test',
        label: 'Continue to Test Plan',
        rightIcon: ArrowRight,
        variant: 'primary',
        onClick: proceedToLoadTest
      }
    ]
  })
}

onMounted(() => {
  updateHeader()
  runCheck()
})
</script>

<template>
  <div class="prereq-container">
    <!-- Header Banner -->
    <div class="prereq-header-card">
      <div class="phc-left">
        <h2 class="phc-title">Test Prerequisites & Data Seeding</h2>
        <p class="phc-subtitle">
          Ensure target ERPNext site has the exact users, roles, and master catalog records ready before launching concurrent load tests.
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
          title="Remove all synthetic test users and items"
          @click="runCleanup"
        >
          <Trash2 :size="14" />
          <span>Purge Test Data</span>
        </button>
      </div>
    </div>

    <!-- Parameter Setup Bar -->
    <div class="ui-card params-bar">
      <div class="param-group">
        <label class="param-label">Target Workflow / Scenario</label>
        <select v-model="selectedScenario" class="param-select" @change="runCheck">
          <option v-for="sc in scenarioOptions" :key="sc.value" :value="sc.value">
            {{ sc.label }}
          </option>
        </select>
      </div>

      <div class="param-group">
        <label class="param-label">Target Virtual Users (Scale)</label>
        <div class="users-input-row">
          <input
            v-model.number="targetUsers"
            type="number"
            min="1"
            max="1000"
            class="param-input-num"
            @change="runCheck"
          />
          <div class="preset-pills">
            <button
              v-for="p in userPresets"
              :key="p"
              type="button"
              :class="['preset-btn', { active: targetUsers === p }]"
              @click="targetUsers = p; runCheck()"
            >
              {{ p }} Users
            </button>
          </div>
        </div>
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
            {{ allReady ? `Ready for ${targetUsers} Concurrent Users` : 'Prerequisites Incomplete for Target Load' }}
          </h3>
          <span :class="['vc-badge', allReady ? 'badge-ready' : 'badge-warning']">
            {{ allReady ? '100% READY' : `${missingCount} ACTION(S) REQUIRED` }}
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
          <span>Proceed to Load Test</span>
          <ArrowRight :size="16" />
        </button>
      </div>
    </div>

    <!-- Detailed Inspection Grid -->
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

        <!-- Progress or Count details if applicable -->
        <div v-if="c.required" class="cic-metric-row">
          <div class="cic-metric">
            <span class="metric-val">{{ c.current }}</span>
            <span class="metric-total">/ {{ c.required }} required</span>
          </div>

          <!-- Progress Bar -->
          <div class="cic-track">
            <div
              class="cic-fill"
              :style="{ width: `${Math.min(100, Math.round((c.current / c.required) * 100))}%` }"
              :class="{ 'fill-complete': c.current >= c.required }"
            ></div>
          </div>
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

/* Params Bar */
.params-bar {
  display: flex;
  align-items: center;
  gap: 32px;
  padding: 16px 22px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
}

.param-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.param-label {
  font-size: 11.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.param-select {
  height: 38px;
  padding: 0 12px;
  font-size: 13px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background-color: #ffffff;
  color: #0f172a;
  outline: none;
  min-width: 280px;
  font-weight: 600;
}

.users-input-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.param-input-num {
  width: 90px;
  height: 38px;
  padding: 0 10px;
  font-size: 14px;
  font-weight: 700;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  font-family: monospace;
  color: #0f172a;
  text-align: center;
}

.preset-pills {
  display: flex;
  gap: 6px;
}

.preset-btn {
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 600;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  background: #f8fafc;
  color: #475569;
  cursor: pointer;
  transition: all 0.15s ease;
}

.preset-btn:hover {
  background: #f1f5f9;
  color: #0f172a;
}

.preset-btn.active {
  background: #2563eb;
  border-color: #1d4ed8;
  color: #ffffff;
}

/* Verdict Card */
.verdict-card {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 20px 24px;
  border-radius: 10px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.verdict-ready {
  background-color: #f0fdf4;
  border: 1px solid #bbf7d0;
}

.verdict-missing {
  background-color: #fffbeb;
  border: 1px solid #fde68a;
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
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.06em;
  padding: 2px 8px;
  border-radius: 9999px;
  text-transform: uppercase;
}

.badge-ready {
  background-color: #dcfce7;
  color: #15803d;
  border: 1px solid #86efac;
}

.badge-warning {
  background-color: #fef3c7;
  color: #92400e;
  border: 1px solid #fcd34d;
}

.vc-desc {
  font-size: 13px;
  color: #475569;
  line-height: 1.4;
}

.btn-provision-primary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  background: linear-gradient(135deg, #4f46e5 0%, #4338ca 100%);
  color: #ffffff;
  border: none;
  border-radius: 8px;
  font-size: 13.5px;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 2px 4px rgba(79, 70, 229, 0.3);
  transition: all 0.15s ease;
  white-space: nowrap;
}

.btn-provision-primary:hover:not(:disabled) {
  background: linear-gradient(135deg, #4338ca 0%, #3730a3 100%);
  transform: translateY(-1px);
}

.btn-provision-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-proceed-primary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  background: #16a34a;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  font-size: 13.5px;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 2px 4px rgba(22, 163, 74, 0.3);
  transition: all 0.15s ease;
  white-space: nowrap;
}

.btn-proceed-primary:hover {
  background: #15803d;
  transform: translateY(-1px);
}

/* Checklist Grid */
.checklist-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.check-item-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  transition: all 0.15s ease;
}

.check-item-card.status-ready {
  border-left: 4px solid #16a34a;
}

.check-item-card.status-missing {
  border-left: 4px solid #f59e0b;
}

.check-item-card.status-warning {
  border-left: 4px solid #3b82f6;
}

.cic-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.cic-cat {
  font-size: 10.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #94a3b8;
}

.cic-title {
  font-size: 14px;
  font-weight: 700;
  color: #0f172a;
  margin-top: 2px;
}

.cic-badge {
  font-size: 10px;
  font-weight: 800;
  padding: 2px 7px;
  border-radius: 4px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.cic-badge.badge-ready {
  background-color: #dcfce7;
  color: #15803d;
}

.cic-badge.badge-missing {
  background-color: #fee2e2;
  color: #b91c1c;
}

.cic-badge.badge-warning {
  background-color: #dbeafe;
  color: #1d4ed8;
}

.cic-metric-row {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.cic-metric {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.metric-val {
  font-size: 18px;
  font-weight: 800;
  font-family: monospace;
  color: #0f172a;
}

.metric-total {
  font-size: 12px;
  color: #64748b;
}

.cic-track {
  height: 6px;
  background-color: #f1f5f9;
  border-radius: 9999px;
  overflow: hidden;
}

.cic-fill {
  height: 100%;
  background-color: #f59e0b;
  border-radius: 9999px;
  transition: width 0.3s ease;
}

.cic-fill.fill-complete {
  background-color: #16a34a;
}

.cic-detail {
  font-size: 12.5px;
  color: #475569;
  line-height: 1.4;
}

/* Activity Log */
.log-card {
  background: #0f172a;
  border: 1px solid #1e293b;
  color: #e2e8f0;
  padding: 16px 20px;
}

.log-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid #1e293b;
}

.log-title {
  font-size: 13px;
  font-weight: 700;
  color: #ffffff;
}

.log-count {
  font-size: 11px;
  color: #94a3b8;
  font-family: monospace;
}

.log-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 200px;
  overflow-y: auto;
}

.log-line {
  font-size: 12px;
  display: flex;
  gap: 8px;
  color: #cbd5e1;
}

.log-idx {
  color: #38bdf8;
  font-weight: 700;
}
</style>
