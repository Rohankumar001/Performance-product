<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import {
  Folder,
  GitBranch,
  RefreshCw,
  Save,
  CheckCircle2,
  AlertTriangle,
  Lock,
  ArrowRight,
  ChevronDown,
  ChevronUp,
  Plus
} from 'lucide-vue-next'
import { setHeader } from '@/headerState'
import PpCard from '@/components/pp/PpCard.vue'
import PpStepper from '@/components/pp/PpStepper.vue'
import PpField from '@/components/pp/PpField.vue'
import PpSegmented from '@/components/pp/PpSegmented.vue'
import PpSeverityTag from '@/components/pp/PpSeverityTag.vue'

const router = useRouter()

// 5-Step Stepper State
const stepperSteps = ref([
  { title: 'Reach site', subtitle: '12 ms · HTTP 200', status: 'done' },
  { title: 'Authenticate', subtitle: 'Administrator · API key', status: 'done' },
  { title: 'Discover apps', subtitle: '612 DocTypes', status: 'done' },
  { title: 'Scan source code', status: 'current', progress: 72 },
  { title: 'Ready to test', status: 'upcoming' }
])

const connectionMode = ref('Local bench')
const modeOptions = [
  { label: 'Local bench', value: 'Local bench', icon: Folder },
  { label: 'Remote Git repo', value: 'Remote Git repo', icon: GitBranch }
]

const form = ref({
  connection_name: 'Local Bench (pp.localhost)',
  environment: 'Local',
  site_url: 'http://pp.localhost:8004',
  site_name: 'pp.localhost',
  api_key: '1449495e8b946cc',
  api_secret: '••••••••••',
  bench_path: '/home/kesav/perfproof-bench',
  confirmed_non_prod: true,
  is_secret_encrypted: true
})

const isReplacingSecret = ref(false)
const isChecking = ref(false)
const isSaving = ref(false)
const lastVerifiedText = ref('Last verified 2 min ago')

// Pre-flight health checks
const preflightChecks = ref([
  { id: 'reachable', label: 'Site reachable', value: '12 ms', status: 'ok' },
  { id: 'auth', label: 'REST auth as Administrator', value: '38 ms', status: 'ok' },
  { id: 'frappe', label: 'Frappe framework', value: 'v16.54.0', status: 'ok' },
  { id: 'redis', label: 'Redis cache & queue', value: 'up', status: 'ok' },
  {
    id: 'dev_mode',
    label: 'Developer mode is ON',
    badge: 'AFFECTS RESULTS',
    status: 'warn',
    explanation: 'Timings will be ~20–30% slower than production. Turn off for a fair benchmark.',
    expanded: true
  },
  {
    id: 'scheduler',
    label: 'Scheduler is disabled',
    badge: 'INFO',
    status: 'warn',
    explanation: "Background jobs (emails, GL reposts) won't add load during the test.",
    expanded: true
  }
])

// Installed apps
const installedApps = ref([
  { name: 'frappe', version: '16.54.0', hooks: '—', risk: 'Core' },
  { name: 'erpnext', version: '16.31.2', hooks: '—', risk: 'Core' },
  { name: 'slowlab', version: '0.1.0', hooks: '9 doc events', risk: 'HIGH' },
  { name: 'perfproof', version: '0.4.0', hooks: 'excluded', risk: 'Tool' }
])

function toggleExplanation(check) {
  check.expanded = !check.expanded
}

async function handleRerunChecks() {
  isChecking.value = true
  try {
    const payload = {
      site_url: form.value.site_url,
      api_key: form.value.api_key,
      api_secret: form.value.api_secret,
      local_bench_path: form.value.bench_path
    }
    const res = await api.testConnectionLive(payload)
    lastVerifiedText.value = 'Last verified just now'
    if (res && res.status === 'Connected') {
      stepperSteps.value[0].status = 'done'
      stepperSteps.value[1].status = 'done'
      stepperSteps.value[2].status = 'done'
      stepperSteps.value[3].status = 'done'
      stepperSteps.value[3].progress = 100
      stepperSteps.value[4].status = 'done'
    }
  } catch (e) {
    // Keep local values
  } finally {
    isChecking.value = false
  }
}

async function handleSaveConnection() {
  isSaving.value = true
  try {
    const payload = {
      connection_name: form.value.connection_name,
      environment_type: form.value.environment,
      site_url: form.value.site_url,
      site_name: form.value.site_name,
      api_key: form.value.api_key,
      api_secret: form.value.api_secret,
      local_bench_path: form.value.bench_path,
      confirmed_test_site: form.value.confirmed_non_prod
    }
    await api.saveConnection(payload)
    lastVerifiedText.value = 'Last verified just now'
    alert('Connection saved successfully!')
  } catch (e) {
    alert(e.message || 'Failed to save connection')
  } finally {
    isSaving.value = false
  }
}

function handleReplaceSecret() {
  isReplacingSecret.value = true
  form.value.api_secret = ''
}

function handleContinueToTestPlan() {
  router.push('/load-test')
}

function updateHeader() {
  setHeader({
    breadcrumb: 'Setup / Connections',
    title: 'Connect target site',
    pill: { text: 'Connected · Local', type: 'ok', dot: true },
    actions: [
      {
        id: 'new-conn',
        label: 'New connection',
        icon: Plus,
        variant: 'secondary',
        onClick: () => router.push('/connections?new=1')
      },
      {
        id: 'continue',
        label: 'Continue to Test Plan',
        rightIcon: ArrowRight,
        variant: 'primary',
        onClick: handleContinueToTestPlan
      }
    ]
  })
}

onMounted(async () => {
  updateHeader()
  try {
    const conns = await api.listConnections()
    if (conns && conns.length) {
      const active = conns.find(c => c.connection_status === 'Connected') || conns[0]
      if (active) {
        form.value.connection_name = active.connection_name || form.value.connection_name
        form.value.site_url = active.site_url || form.value.site_url
        form.value.site_name = active.site_name || form.value.site_name
        form.value.environment = active.environment_type || form.value.environment
        form.value.api_key = active.api_key || form.value.api_key
        form.value.bench_path = active.local_bench_path || form.value.bench_path
      }
    }
  } catch (e) {}
})
</script>

<template>
  <div class="connections-screen">
    <!-- Top 5-Step Stepper -->
    <PpStepper :steps="stepperSteps" />

    <!-- 2-Column Grid (1fr 470px) -->
    <div class="connections-grid">
      <!-- Left Column: Connection Details Card -->
      <PpCard>
        <template #header>
          <div class="card-header-flex">
            <div>
              <h3 class="pp-title-card">Connection details</h3>
              <p class="pp-text-muted">Where should PerfProof send load, and where is the code?</p>
            </div>
            <PpSegmented
              v-model="connectionMode"
              :options="modeOptions"
              size="md"
            />
          </div>
        </template>

        <form @submit.prevent="handleRerunChecks" class="connection-form">
          <!-- Section 1: TARGET SITE -->
          <div class="form-section">
            <div class="pp-label-section">TARGET SITE</div>

            <div class="grid-2-inputs">
              <PpField label="Connection name" required>
                <input
                  v-model="form.connection_name"
                  type="text"
                  placeholder="Local Bench (pp.localhost)"
                  required
                />
              </PpField>

              <PpField label="Environment" required>
                <select v-model="form.environment" required>
                  <option value="Local">Local</option>
                  <option value="Development">Development</option>
                  <option value="Staging">Staging</option>
                  <option value="Pre-Production">Pre-Production</option>
                  <option value="Production">Production (Fails closed)</option>
                </select>
              </PpField>
            </div>

            <div class="grid-2-inputs">
              <PpField label="Application base URL" required status-badge="✓ reachable" status-type="success">
                <input
                  v-model="form.site_url"
                  type="text"
                  placeholder="http://pp.localhost:8004"
                  required
                />
              </PpField>

              <PpField label="Site name (Host header)">
                <input
                  v-model="form.site_name"
                  type="text"
                  placeholder="pp.localhost"
                />
              </PpField>
            </div>
          </div>

          <!-- Section 2: CREDENTIALS -->
          <div class="form-section">
            <div class="pp-label-section">CREDENTIALS</div>

            <div class="grid-2-inputs">
              <PpField
                label="API key"
                required
                status-badge="✓ valid"
                status-type="success"
                hint="User → API Access → Generate keys"
              >
                <input
                  v-model="form.api_key"
                  type="text"
                  placeholder="1449495e8b946cc"
                  required
                />
              </PpField>

              <PpField
                label="API secret"
                required
                hint="Leave unchanged to keep the stored secret."
              >
                <div class="secret-input-wrapper">
                  <input
                    v-if="isReplacingSecret"
                    v-model="form.api_secret"
                    type="password"
                    placeholder="Enter new secret"
                    required
                  />
                  <input
                    v-else
                    v-model="form.api_secret"
                    type="password"
                    readonly
                  />
                  <div v-if="!isReplacingSecret" class="secret-pill-overlay">
                    <span class="encrypted-pill">🔒 Encrypted in DB</span>
                    <button type="button" class="btn-replace-secret" @click="handleReplaceSecret">
                      Replace
                    </button>
                  </div>
                </div>
              </PpField>
            </div>
          </div>

          <!-- Section 3: SOURCE CODE -->
          <div class="form-section">
            <div class="pp-label-section">SOURCE CODE (ENABLES CODE RISK SCAN)</div>

            <PpField
              label="Bench directory path"
              status-badge="✓ 4 apps found"
              status-type="success"
              hint="Used for Python AST scan, hooks & doc-event discovery."
            >
              <input
                v-model="form.bench_path"
                type="text"
                placeholder="/home/kesav/perfproof-bench"
              />
            </PpField>
          </div>

          <!-- Non-Production Confirmation Callout -->
          <div class="non-prod-callout">
            <label class="callout-checkbox-label">
              <input
                v-model="form.confirmed_non_prod"
                type="checkbox"
                class="callout-checkbox"
                required
              />
              <div class="callout-text">
                <span class="callout-title">I confirm this is a non-production environment</span>
                <span class="callout-desc">
                  Load tests create synthetic documents. Production URLs are blocked automatically.
                </span>
              </div>
            </label>
          </div>
        </form>

        <template #footer>
          <div class="card-footer-buttons">
            <button
              type="button"
              class="btn-footer-secondary"
              :disabled="isChecking"
              @click="handleRerunChecks"
            >
              <RefreshCw :size="14" :class="{ 'spin-icon': isChecking }" />
              <span>Re-run checks</span>
            </button>
            <button
              type="button"
              class="btn-footer-secondary"
              :disabled="isSaving"
              @click="handleSaveConnection"
            >
              <Save :size="14" />
              <span>Save connection</span>
            </button>
          </div>
          <span class="footer-timestamp">{{ lastVerifiedText }}</span>
        </template>
      </PpCard>

      <!-- Right Column: Pre-Flight Checks & Installed Apps -->
      <div class="right-column-stack">
        <!-- Pre-Flight Health Checks Card -->
        <PpCard>
          <template #header>
            <div class="card-header-flex">
              <div>
                <h3 class="pp-title-card">Pre-flight health checks</h3>
                <p class="pp-text-muted">What PerfProof found on the target</p>
              </div>
              <span class="badge-amber-pill">2 warnings</span>
            </div>
          </template>

          <div class="checks-list">
            <div
              v-for="check in preflightChecks"
              :key="check.id"
              class="check-row-item"
            >
              <div class="check-main-row" @click="check.explanation && toggleExplanation(check)">
                <div class="check-left">
                  <span
                    :class="['check-dot', check.status === 'ok' ? 'dot-green' : 'dot-amber']"
                  />
                  <span class="check-label">{{ check.label }}</span>
                </div>

                <div class="check-right">
                  <span v-if="check.value" class="check-val font-mono">{{ check.value }}</span>
                  <span v-if="check.badge" :class="['check-badge', `badge-${check.id}`]">
                    {{ check.badge }}
                  </span>
                </div>
              </div>

              <!-- Expandable Plain-English Explanation -->
              <div
                v-if="check.explanation && check.expanded"
                class="check-explanation-box"
              >
                {{ check.explanation }}
              </div>
            </div>
          </div>
        </PpCard>

        <!-- Installed Apps Table Card -->
        <PpCard>
          <template #header>
            <div class="card-header-flex">
              <h3 class="pp-title-card">Installed apps</h3>
              <span class="pp-text-helper">Custom-code risk</span>
            </div>
          </template>

          <div class="installed-apps-table-wrap">
            <table class="installed-apps-table">
              <thead>
                <tr>
                  <th>App</th>
                  <th>Version</th>
                  <th>Hooks</th>
                  <th style="text-align: right;">Risk</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="app in installedApps" :key="app.name">
                  <td class="font-medium text-ink">{{ app.name }}</td>
                  <td class="font-mono text-muted">{{ app.version }}</td>
                  <td class="text-muted">{{ app.hooks }}</td>
                  <td style="text-align: right;">
                    <PpSeverityTag :severity="app.risk" />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </PpCard>
      </div>
    </div>
  </div>
</template>

<style scoped>
.connections-screen {
  display: flex;
  flex-direction: column;
  gap: 18px;
  max-width: 1400px;
  margin: 0 auto;
}

.connections-grid {
  display: grid;
  grid-template-columns: 1fr 470px;
  gap: 18px;
  align-items: flex-start;
}

@media (max-width: 1200px) {
  .connections-grid {
    grid-template-columns: 1fr;
  }
}

.card-header-flex {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.connection-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.form-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.grid-2-inputs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

/* Secret Field Overlay */
.secret-input-wrapper {
  position: relative;
  width: 100%;
}

.secret-pill-overlay {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  display: flex;
  align-items: center;
  gap: 8px;
}

.encrypted-pill {
  font-size: 11px;
  font-weight: 600;
  color: var(--pp-success-text, #027A48);
  background: var(--pp-success-bg, #ECFDF3);
  border: 1px solid var(--pp-success-border, #A6F4C5);
  padding: 2px 7px;
  border-radius: 4px;
}

.btn-replace-secret {
  background: transparent;
  border: none;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--pp-brand, #4F46E5);
  cursor: pointer;
  padding: 2px 4px;
}

.btn-replace-secret:hover {
  text-decoration: underline;
}

/* Non-Production Confirmation Callout */
.non-prod-callout {
  background: var(--pp-success-bg, #ECFDF3);
  border: 1px solid var(--pp-success-border, #A6F4C5);
  border-radius: var(--pp-radius-md, 8px);
  padding: 12px 14px;
}

.callout-checkbox-label {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  cursor: pointer;
}

.callout-checkbox {
  margin-top: 2px;
  accent-color: var(--pp-success, #12B76A);
  width: 16px;
  height: 16px;
}

.callout-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.callout-title {
  font-size: 13px;
  font-weight: 700;
  color: var(--pp-success-text, #027A48);
}

.callout-desc {
  font-size: 11.5px;
  color: var(--pp-success-text, #027A48);
  line-height: 1.4;
}

/* Footer Actions */
.card-footer-buttons {
  display: flex;
  align-items: center;
  gap: 8px;
}

.btn-footer-secondary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: #FFFFFF;
  border: 1px solid #D0D5DD;
  border-radius: var(--pp-radius-md, 8px);
  color: #344054;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-footer-secondary:hover:not(:disabled) {
  background: #F8FAFC;
  border-color: #98A2B3;
}

.footer-timestamp {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
}

/* Right Column Stack */
.right-column-stack {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.badge-amber-pill {
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 9999px;
  background: #FFFAEB;
  color: #B54708;
  border: 1px solid #FEDF89;
}

/* Pre-Flight Checks List */
.checks-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.check-row-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.check-main-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  cursor: pointer;
}

.check-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.check-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}

.dot-green {
  background: #12B76A;
  box-shadow: 0 0 0 2px rgba(18, 183, 106, 0.2);
}

.dot-amber {
  background: #F79009;
  box-shadow: 0 0 0 2px rgba(247, 144, 9, 0.2);
}

.check-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--pp-ink, #0F172A);
}

.check-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.check-val {
  font-size: 12px;
  color: var(--pp-muted, #667085);
}

.check-badge {
  font-size: 10px;
  font-weight: 700;
  padding: 1.5px 6px;
  border-radius: 4px;
}

.badge-dev_mode {
  background: #FEF08A;
  color: #854D0E;
}

.badge-scheduler {
  background: #EFF8FF;
  color: #175CD3;
}

.check-explanation-box {
  background: #FFFAEB;
  border: 1px solid #FEDF89;
  color: #B54708;
  border-radius: 6px;
  padding: 8px 10px;
  font-size: 11.5px;
  line-height: 1.4;
  margin-left: 15px;
}

/* Installed Apps Table */
.installed-apps-table-wrap {
  overflow-x: auto;
}

.installed-apps-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.installed-apps-table th {
  padding: 8px 6px;
  text-align: left;
  font-size: 11px;
  font-weight: 600;
  color: var(--pp-muted, #667085);
  border-bottom: 1px solid var(--pp-divider, #EEF0F3);
}

.installed-apps-table td {
  padding: 9px 6px;
  border-bottom: 1px solid var(--pp-divider, #EEF0F3);
}

.installed-apps-table tr:last-child td {
  border-bottom: none;
}

.font-medium { font-weight: 600; }
.text-ink { color: var(--pp-ink, #0F172A); }
.text-muted { color: var(--pp-muted, #667085); }
.spin-icon { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
</style>
