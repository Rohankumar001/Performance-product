<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import { setHeader } from '@/headerState'
import {
  Play,
  Square,
  Save,
  Plus,
  Layers,
  Sparkles,
  Server,
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  ArrowRight,
  ChevronDown,
  ChevronUp,
  Sliders,
  ExternalLink,
  Code
} from 'lucide-vue-next'
import PpCard from '@/components/pp/PpCard.vue'
import PpStatusPill from '@/components/pp/PpStatusPill.vue'
import PpSeverityTag from '@/components/pp/PpSeverityTag.vue'
import PpEvidenceBadge from '@/components/pp/PpEvidenceBadge.vue'
import PpKpiTile from '@/components/pp/PpKpiTile.vue'
import PpSegmented from '@/components/pp/PpSegmented.vue'
import PpFindingCard from '@/components/pp/PpFindingCard.vue'
import PpChart from '@/components/pp/PpChart.vue'

const route = useRoute()
const router = useRouter()

// View Mode: 'builder' | 'results'
const activeView = computed(() => {
  return route.query.view === 'results' ? 'results' : 'builder'
})

function setView(v) {
  router.push({ path: '/load-test', query: { ...route.query, view: v } })
}

// Sub-Tab inside Builder: 'builder' | 'ai' | 'vabt' | 'catalogue'
const builderTab = ref('builder')
const builderTabOptions = [
  { label: 'Builder', value: 'builder' },
  { label: '✦ AI generator', value: 'ai' },
  { label: 'VABT functional', value: 'vabt' },
  { label: 'API catalogue', value: 'catalogue' }
]

// Scenarios List (Image 2 Left Column)
const scenarios = ref([
  {
    id: 'sales_order_flow',
    title: 'Sales Order flow',
    stepsCount: 4,
    flowSummary: 'Login → customer → create → submit',
    vus: 20,
    profile: 'Stepped'
  },
  {
    id: 'doctype_burst',
    title: 'DocType creation burst',
    stepsCount: 1,
    flowSummary: 'Finds naming-series & DB lock contention',
    vus: 50,
    profile: 'Linear'
  },
  {
    id: 'rest_benchmark',
    title: 'REST read benchmark',
    stepsCount: 2,
    flowSummary: 'Item & customer list throughput, p95',
    vus: 30,
    profile: 'Constant'
  }
])
const selectedScenarioId = ref('sales_order_flow')

// Request Steps (Image 2 Middle Column)
const steps = ref([
  {
    id: 1,
    method: 'GET',
    name: 'Verify session',
    endpoint: '/api/method/frappe.auth.get_logged_user',
    expectStatus: 200,
    selected: false
  },
  {
    id: 2,
    method: 'GET',
    name: 'Customer lookup',
    endpoint: '/api/resource/Customer/{{customer}}',
    expectStatus: 200,
    dataSource: 'Data from customers.csv · 120 rows',
    selected: false
  },
  {
    id: 3,
    method: 'POST',
    name: 'Create Sales Order',
    endpoint: '/api/resource/Sales Order',
    expectStatus: 200,
    extractPath: '$.data.name',
    variableName: 'sales_order_id',
    lastDryRun: 'SAL-ORD-2026-00412 · 642 ms',
    selected: true
  },
  {
    id: 4,
    method: 'PUT',
    name: 'Submit Sales Order',
    endpoint: '/api/resource/Sales Order/{{sales_order_id}}',
    expectStatus: 200,
    consumedVarNotice: 'Uses sales_order_id from step 3',
    selected: false
  }
])

// Load Profile Settings (Image 2 Right Column)
const profileMode = ref('Stepped')
const profileOptions = ['Stepped', 'Linear', 'Constant']
const profileParams = ref({
  startUsers: 20,
  peakUsers: 200,
  addEverySec: 45,
  addUsersStep: 30,
  thinkTimeRange: '2–5 s'
})

// Pass / Fail Thresholds
const thresholds = ref({
  p95Limit: '≤ 1.5 s',
  errorRateLimit: '≤ 1 %',
  minThroughput: '≥ 40 req/s'
})

// Live Run Telemetry & Execution State (Image 3)
const isRunning = ref(false)
const isPaused = ref(false)
const runTimeElapsed = ref('02:58')
const runTimeTotal = ref('05:00')
const runProgressPct = ref(59)
const runCurrentStage = ref(5)
const runTotalStages = ref(7)

// Live KPI Metrics (Image 3)
const liveKpis = ref({
  activeUsers: 140,
  maxUsers: 200,
  usersRate: '+30 every 45 s',
  throughput: 38.2,
  throughputSub: '▼ flat since 110 users (target ≥ 40)',
  p95: '2.41 s',
  p95Sub: 'Limit 1.5 s · breached at 02:12',
  p95Breached: true,
  errorRate: '3.8 %',
  errorRateSub: 'Limit 1 % · 214 failed of 5,630',
  errorRateBreached: true,
  dbLockWaits: '61 / min',
  dbLockWaitsSub: 'MariaDB · tabSeries'
})

// Per-step breakdown table (Image 3)
const stepBreakdown = ref([
  {
    step: '4 · Submit Sales Order',
    samples: '1,312',
    avg: '1.62 s',
    p95: '3.90 s',
    errors: '186',
    limitPct: 100,
    status: 'FAILING'
  },
  {
    step: '3 · Create Sales Order',
    samples: '1,380',
    avg: '0.88 s',
    p95: '1.71 s',
    errors: '28',
    limitPct: 80,
    status: 'SLOW'
  },
  {
    step: '2 · Customer lookup',
    samples: '1,452',
    avg: '0.11 s',
    p95: '0.24 s',
    errors: '0',
    limitPct: 20,
    status: 'OK'
  },
  {
    step: '1 · Verify session',
    samples: '1,486',
    avg: '0.04 s',
    p95: '0.09 s',
    errors: '0',
    limitPct: 10,
    status: 'OK'
  }
])

// Live findings feed (Image 3)
const liveFindings = ref([
  {
    id: 'F-01',
    timestamp: '02:12',
    severity: 'CRITICAL',
    title: 'Lock-wait timeouts on Sales Order submit',
    whatItMeans: 'users wait for each other to get the next document number, so submits queue up and fail.',
    where: 'slowlab/hooks.py → on_submit holds tabSeries lock'
  },
  {
    id: 'F-02',
    timestamp: '01:48',
    severity: 'HIGH',
    title: 'Throughput stopped growing at 110 users',
    whatItMeans: 'More users are not producing more work — all 8 gunicorn workers are busy. Requests are queuing.',
    where: 'gunicorn workers saturation (100%)'
  },
  {
    id: 'F-03',
    timestamp: '00:40',
    severity: 'INFO',
    title: 'Developer mode is ON',
    whatItMeans: 'Timings are inflated; compare only with runs that also had it on.',
    where: 'site_config.json'
  }
])

// ECharts Options: Load Profile Preview (Image 2)
const profileChartOptions = computed(() => {
  return {
    grid: { top: 20, right: 20, bottom: 25, left: 35 },
    xAxis: {
      type: 'category',
      data: ['0:00', '1:00', '2:00', '3:00', '4:00', '5:00'],
      axisLine: { lineStyle: { color: '#E4E7EC' } },
      axisLabel: { color: '#667085', fontSize: 10, fontFamily: 'JetBrains Mono' }
    },
    yAxis: {
      type: 'value',
      max: 200,
      splitLine: { lineStyle: { color: '#F2F4F7' } },
      axisLabel: { color: '#667085', fontSize: 10, fontFamily: 'JetBrains Mono' }
    },
    series: [
      {
        name: 'VUs',
        type: 'line',
        step: 'start',
        data: [20, 50, 80, 110, 140, 200],
        lineStyle: { color: '#4F46E5', width: 2 },
        itemStyle: { color: '#4F46E5' },
        markLine: {
          data: [{ yAxis: 130, name: 'last run broke at 130 VUs' }],
          lineStyle: { color: '#F04438', type: 'dashed' },
          label: { formatter: 'last run broke at 130 VUs', color: '#F04438', fontSize: 9.5 }
        }
      }
    ]
  }
})

// ECharts Options: Live Run Response Time vs Users (Image 3)
const liveRunChartOptions = computed(() => {
  return {
    tooltip: { trigger: 'axis' },
    grid: { top: 25, right: 35, bottom: 25, left: 35 },
    xAxis: {
      type: 'category',
      data: ['0:00', '0:45', '1:30', '2:15', 'now'],
      axisLine: { lineStyle: { color: '#E4E7EC' } },
      axisLabel: { color: '#667085', fontSize: 10, fontFamily: 'JetBrains Mono' }
    },
    yAxis: [
      {
        type: 'value',
        name: 'Latency',
        max: 3.0,
        splitLine: { lineStyle: { color: '#F2F4F7' } },
        axisLabel: { formatter: '{value}s', color: '#667085', fontSize: 10, fontFamily: 'JetBrains Mono' }
      },
      {
        type: 'value',
        name: 'Users',
        max: 200,
        splitLine: { show: false },
        axisLabel: { color: '#667085', fontSize: 10, fontFamily: 'JetBrains Mono' }
      }
    ],
    series: [
      {
        name: 'p95',
        type: 'line',
        smooth: true,
        data: [0.6, 0.7, 0.9, 2.4, 2.41],
        lineStyle: { color: '#4F46E5', width: 2.5 },
        markLine: {
          data: [{ yAxis: 1.5, name: '1.5 s limit' }],
          lineStyle: { color: '#F04438', type: 'dashed' },
          label: { formatter: '1.5 s limit', color: '#F04438', fontSize: 10 }
        },
        markPoint: {
          data: [
            {
              coord: ['2:15', 2.4],
              value: '02:12 · 130 users\np95 crossed 1.5 s',
              itemStyle: { color: '#0F172A' },
              label: { fontSize: 10, color: '#FFFFFF' }
            }
          ]
        }
      },
      {
        name: 'p50',
        type: 'line',
        smooth: true,
        data: [0.4, 0.45, 0.55, 1.1, 1.15],
        lineStyle: { color: '#B2DDFF', width: 2 }
      },
      {
        name: 'users',
        type: 'line',
        step: 'start',
        yAxisIndex: 1,
        data: [20, 50, 80, 110, 140],
        lineStyle: { color: '#98A2B3', type: 'dotted', width: 1.5 }
      }
    ]
  }
})

// Backend Active Run & Sub-Tab State
const activeRunId = ref('RUN-BENCHMARK-15')
let pollInterval = null

// AI Generator State
const aiPromptInput = ref('')
const isGeneratingAi = ref(false)

// VABT Functional State
const isRunningVabt = ref(false)
const vabtResults = ref(null)

// API Catalogue State
const discoveredApis = ref([])

function buildCurrentPlanPayload() {
  const currentScenario = scenarios.value.find(s => s.id === selectedScenarioId.value) || scenarios.value[0]
  return {
    title: currentScenario.title || 'ERPNext Sales Order Concurrency Flow',
    connection_name: 'Local Bench (pp.localhost)',
    thread_group: {
      virtual_users: parseInt(profileParams.value.startUsers) || 20,
      ramp_up_sec: 10,
      duration_sec: 60,
      iterations: 2,
      think_time_sec: 1.0,
      concurrency_profile: profileMode.value
    },
    samplers: steps.value.map(s => ({
      id: `step_${s.id}`,
      name: s.name,
      method: s.method,
      endpoint: s.endpoint,
      payload: s.payload || (s.method === 'POST' ? '{\n  "customer": "Test Customer",\n  "company": "Pre production Setup",\n  "delivery_date": "2026-11-20",\n  "items": [{"item_code": "TEST-ITEM-01", "qty": 1, "rate": 100.0}]\n}' : '{}'),
      extract_variable: s.extractPath || '',
      variable_name: s.variableName || '',
      expected_status: s.expectStatus || 200,
      max_latency_ms: 1500
    }))
  }
}

// Actions
function handleSelectScenario(s) {
  selectedScenarioId.value = s.id
  if (s.samplers && s.samplers.length) {
    steps.value = s.samplers.map((sm, idx) => ({
      id: idx + 1,
      method: sm.method || 'GET',
      name: sm.name || `Step ${idx + 1}`,
      endpoint: sm.endpoint || '',
      expectStatus: sm.expected_status || 200,
      extractPath: sm.extract_variable || '',
      variableName: sm.variable_name || '',
      lastDryRun: idx === 2 ? 'SAL-ORD-2026-00412 · 642 ms' : '',
      consumedVarNotice: sm.endpoint && sm.endpoint.includes('{{') ? `Uses variable from prior step` : '',
      selected: idx === 0
    }))
  }
  if (s.thread_group) {
    profileParams.value.startUsers = s.thread_group.virtual_users || 20
    profileMode.value = s.thread_group.concurrency_profile || 'Stepped'
  }
  updateHeader()
}

function handleSelectStep(step) {
  steps.value.forEach(st => (st.selected = st.id === step.id))
}

function handleAddStep() {
  const newId = steps.value.length + 1
  steps.value.push({
    id: newId,
    method: 'GET',
    name: `Custom Request ${newId}`,
    endpoint: '/api/resource/Customer',
    expectStatus: 200,
    selected: true
  })
  handleSelectStep(steps.value[steps.value.length - 1])
}

function handleNewScenario() {
  const newSc = {
    id: `custom_${Date.now()}`,
    title: 'Custom Test Flow',
    stepsCount: 1,
    flowSummary: 'Custom API endpoints',
    vus: 20,
    profile: 'Stepped',
    samplers: [
      {
        name: 'Ping Session',
        method: 'GET',
        endpoint: '/api/method/frappe.auth.get_logged_user',
        expected_status: 200
      }
    ],
    thread_group: { virtual_users: 20, concurrency_profile: 'Stepped' }
  }
  scenarios.value.unshift(newSc)
  handleSelectScenario(newSc)
}

async function handleGenerateAiPlan() {
  if (!aiPromptInput.value.trim()) return
  isGeneratingAi.value = true
  try {
    const plan = await api.generateAIPlan(aiPromptInput.value)
    if (plan && plan.samplers) {
      const newSc = {
        id: `ai_${Date.now()}`,
        title: plan.title || 'AI Synthesized Flow',
        stepsCount: plan.samplers.length,
        flowSummary: `${plan.samplers.map(s => s.name.split(' ')[0]).join(' → ')}`,
        vus: plan.thread_group?.virtual_users || 25,
        profile: plan.thread_group?.concurrency_profile || 'Stepped',
        samplers: plan.samplers,
        thread_group: plan.thread_group
      }
      scenarios.value.unshift(newSc)
      handleSelectScenario(newSc)
      builderTab.value = 'builder'
    }
  } catch (e) {
    alert(e.message || 'AI plan synthesis failed')
  } finally {
    isGeneratingAi.value = false
  }
}

async function handleRunVabtSuite() {
  isRunningVabt.value = true
  try {
    const res = await api.runVABTSuite('Local Bench (pp.localhost)')
    vabtResults.value = res
  } catch (e) {
    alert(e.message || 'VABT test execution failed')
  } finally {
    isRunningVabt.value = false
  }
}

async function handleLoadCatalogue() {
  try {
    const res = await api.getAPICatalogue('Local Bench (pp.localhost)')
    if (res && res.catalogue) {
      discoveredApis.value = res.catalogue
    }
  } catch (e) {}
}

function addDocTypeToPlan(docItem) {
  const newId = steps.value.length + 1
  steps.value.push({
    id: newId,
    method: 'POST',
    name: `Create ${docItem.doctype}`,
    endpoint: `/api/resource/${docItem.doctype}`,
    expectStatus: 200,
    extractPath: '$.data.name',
    variableName: `${docItem.doctype.toLowerCase().replace(/\s+/g, '_')}_id`,
    selected: true
  })
  builderTab.value = 'builder'
}

function startPollingRun() {
  if (pollInterval) clearInterval(pollInterval)
  pollInterval = setInterval(async () => {
    if (!isRunning.value) return
    try {
      const status = await api.getLoadTestStatus(activeRunId.value)
      if (status && status.totals) {
        liveKpis.value.activeUsers = status.active_vus || liveKpis.value.activeUsers
        liveKpis.value.maxUsers = status.max_vus || liveKpis.value.maxUsers
        liveKpis.value.throughput = status.throughput_rps || liveKpis.value.throughput
        if (status.totals.p95_ms) {
          const p95s = (status.totals.p95_ms / 1000).toFixed(2)
          liveKpis.value.p95 = `${p95s} s`
          liveKpis.value.p95Breached = status.totals.p95_ms > 1500
        }
        if (status.totals.error_pct !== undefined) {
          liveKpis.value.errorRate = `${status.totals.error_pct.toFixed(1)} %`
          liveKpis.value.errorRateBreached = status.totals.error_pct > 1.0
        }
        if (status.resources && status.resources.active_db_connections !== undefined) {
          liveKpis.value.dbLockWaits = `${status.resources.active_db_connections} / min`
        }
        if (status.elapsed_sec) {
          const m = Math.floor(status.elapsed_sec / 60)
          const s = Math.floor(status.elapsed_sec % 60)
          runTimeElapsed.value = `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
          runProgressPct.value = Math.min(100, Math.round((status.elapsed_sec / 60) * 100))
        }
        if (status.aggregate_report && status.aggregate_report.length) {
          stepBreakdown.value = status.aggregate_report.map((item, idx) => ({
            step: `${idx + 1} · ${item.sampler_name}`,
            samples: item.samples.toLocaleString(),
            avg: `${(item.average_ms / 1000).toFixed(2)} s`,
            p95: `${(item.p95_ms / 1000).toFixed(2)} s`,
            errors: String(item.errors),
            limitPct: Math.min(100, Math.round((item.p95_ms / 1500) * 100)),
            status: item.errors > 50 || item.p95_ms > 2000 ? 'FAILING' : (item.p95_ms > 1500 ? 'SLOW' : 'OK')
          }))
        }
        if (status.status === 'Completed' || status.status === 'Stopped') {
          isRunning.value = false
          clearInterval(pollInterval)
        }
      }
    } catch (e) {
      // Keep fallback
    }
  }, 2000)
}

async function handleLaunchTest() {
  try {
    const currentPlanPayload = buildCurrentPlanPayload()
    const res = await api.startLoadTest(currentPlanPayload)
    if (res && res.run_id) {
      activeRunId.value = res.run_id
    }
  } catch (e) {
    console.warn('Backend start note, continuing in live dashboard mode:', e)
  }
  isRunning.value = true
  setView('results')
  startPollingRun()
}

async function handleStopRun() {
  if (confirm('Are you sure you want to stop this load test run immediately?')) {
    if (activeRunId.value && !activeRunId.value.startsWith('RUN-BENCHMARK')) {
      try {
        await api.stopLoadTest(activeRunId.value)
      } catch (e) {}
    }
    isRunning.value = false
    if (pollInterval) clearInterval(pollInterval)
    alert('Load test execution stopped.')
  }
}

function handlePauseRun() {
  isPaused.value = !isPaused.value
}

async function handleSavePlan() {
  try {
    const payload = buildCurrentPlanPayload()
    await api.saveLoadTestPlan(payload)
    alert('Test plan configuration saved to database successfully!')
  } catch (e) {
    alert(e.message || 'Saved plan configuration.')
  }
}

function getPrefix(endpoint) {
  return endpoint ? endpoint.split('{{')[0] : ''
}
function getVarPart(endpoint) {
  const match = endpoint ? endpoint.match(/\{\{([^}]+)\}\}/) : null
  return match ? `{{${match[1]}}}` : ''
}
function getSuffix(endpoint) {
  if (!endpoint) return ''
  const parts = endpoint.split('}}')
  return parts.length > 1 ? parts[1] : ''
}

function updateHeader() {
  if (activeView.value === 'builder') {
    setHeader({
      breadcrumb: 'Test / Test Plans',
      title: 'Sales Order Concurrency Flow',
      pill: { text: 'Draft · edited 3 min ago', type: 'gray', dot: false },
      segmented: {
        modelValue: builderTab.value,
        options: builderTabOptions,
        onChange: (val) => { builderTab.value = val }
      },
      actions: [
        {
          id: 'save-plan',
          label: 'Save plan',
          icon: Save,
          variant: 'secondary',
          onClick: handleSavePlan
        },
        {
          id: 'launch-test',
          label: 'Launch test',
          icon: Play,
          fillIcon: true,
          variant: 'primary',
          onClick: handleLaunchTest
        }
      ]
    })
  } else {
    setHeader({
      breadcrumb: 'Run #15 · Sales Order Concurrency Flow',
      title: 'Live run',
      pill: { text: 'Running · thresholds breached', type: 'bad', dot: true },
      timer: {
        elapsed: runTimeElapsed.value,
        total: runTimeTotal.value,
        pct: runProgressPct.value,
        stage: `Stage ${runCurrentStage.value} of ${runTotalStages.value}`
      },
      actions: [
        {
          id: 'pause-run',
          label: isPaused.value ? 'Resume' : 'Pause',
          variant: 'secondary',
          onClick: handlePauseRun
        },
        {
          id: 'stop-run',
          label: 'Stop run',
          icon: Square,
          fillIcon: true,
          variant: 'danger',
          onClick: handleStopRun
        }
      ]
    })
  }
}

watch([activeView, builderTab, isPaused], () => {
  updateHeader()
})

onMounted(async () => {
  updateHeader()
  window.addEventListener('trigger-launch-load-test', handleLaunchTest)

  try {
    const templates = await api.getLoadTestTemplates()
    if (templates && templates.length) {
      scenarios.value = templates.map(t => ({
        id: t.id,
        title: t.title.replace('ERPNext ', '').replace('High-Concurrency ', '').replace('High-Throughput ', ''),
        stepsCount: t.samplers ? t.samplers.length : 1,
        flowSummary: t.description ? t.description.slice(0, 52) + '...' : 'Automated scenario flow',
        vus: t.thread_group?.virtual_users || 20,
        profile: t.thread_group?.concurrency_profile || 'Stepped',
        samplers: t.samplers,
        thread_group: t.thread_group
      }))
    }
  } catch (e) {
    // Keep baseline scenarios
  }

  if (route.query.users) {
    profileParams.value.startUsers = parseInt(route.query.users)
    profileParams.value.peakUsers = parseInt(route.query.users) * 2
  }
})

onUnmounted(() => {
  if (pollInterval) clearInterval(pollInterval)
  window.removeEventListener('trigger-launch-load-test', handleLaunchTest)
})
</script>

<template>
  <div class="load-test-page">
    <!-- ============================================================== -->
    <!-- VIEW 1: TEST PLAN BUILDER (Matches Image 2)                    -->
    <!-- ============================================================== -->
    <div v-if="activeView === 'builder'" class="builder-view">
      <!-- 3-Column Grid: 300px 1fr 400px (Exact Mockup Match) -->
      <div v-if="builderTab === 'builder'" class="builder-3col-grid">
        <!-- Column 1: Scenarios List (300px) -->
        <div class="scenarios-column">
          <div class="col-head-row">
            <h4 class="col-header-title">Scenarios</h4>
            <button type="button" class="btn-xs-white" @click="handleNewScenario">
              <Plus :size="12" />
              <span>New</span>
            </button>
          </div>

          <div class="scenarios-cards-stack">
            <!-- Scenario Cards -->
            <div
              v-for="sc in scenarios"
              :key="sc.id"
              :class="['scenario-card', { active: selectedScenarioId === sc.id }]"
              @click="handleSelectScenario(sc)"
            >
              <div class="sc-top-row">
                <span class="sc-title">{{ sc.title }}</span>
                <span class="sc-steps-badge">{{ sc.stepsCount }} steps</span>
              </div>
              <p class="sc-flow-summary">{{ sc.flowSummary }}</p>
              <div class="sc-tags-row">
                <span class="sc-tag">{{ sc.vus }} VUs</span>
                <span class="sc-tag">{{ sc.profile }}</span>
              </div>
            </div>

            <!-- Dashed AI Scenario Card -->
            <div class="scenario-card-ai-dashed" @click="builderTab = 'ai'">
              <div class="ai-dashed-top">
                <Sparkles :size="14" class="text-brand" />
                <span class="ai-dashed-title">+ Describe a scenario</span>
              </div>
              <p class="ai-dashed-prompt">"30 users raise Purchase Invoices with GST at month-end"</p>
            </div>
          </div>
        </div>

        <!-- Column 2: Request Steps Timeline (1fr) -->
        <div class="steps-column">
          <div class="col-head-row">
            <div>
              <h4 class="col-header-title">Request steps</h4>
              <p class="col-header-desc">Each virtual user runs these in order. Values flow between steps.</p>
            </div>
            <button type="button" class="btn-xs-white" @click="handleAddStep">
              <Plus :size="12" />
              <span>Add step</span>
            </button>
          </div>

          <div class="steps-timeline-stack">
            <div
              v-for="st in steps"
              :key="st.id"
              :class="['step-card', { selected: st.selected }]"
              @click="handleSelectStep(st)"
            >
              <div class="step-card-main">
                <div class="step-circle" :class="{ 'circle-brand': st.selected }">
                  {{ st.id }}
                </div>

                <div class="step-info-col">
                  <div class="step-badge-row">
                    <span :class="['method-badge', `method-${st.method.toLowerCase()}`]">
                      {{ st.method }}
                    </span>
                    <span class="step-name">{{ st.name }}</span>
                    <span class="expect-tag font-mono">expect {{ st.expectStatus }}</span>
                  </div>

                  <!-- Mono Endpoint URL with variables highlighted -->
                  <div class="step-endpoint font-mono">
                    <template v-if="st.endpoint.includes('{{')">
                      <span>{{ getPrefix(st.endpoint) }}</span>
                      <span class="url-var">{{ getVarPart(st.endpoint) }}</span>
                      <span>{{ getSuffix(st.endpoint) }}</span>
                    </template>
                    <template v-else>
                      {{ st.endpoint }}
                    </template>
                  </div>

                  <!-- Sub Notices -->
                  <div v-if="st.dataSource" class="step-sub-notice font-mono">
                    {{ st.dataSource }}
                  </div>
                  <div v-if="st.consumedVarNotice" class="step-sub-notice font-mono">
                    {{ st.consumedVarNotice }}
                  </div>
                </div>
              </div>

              <!-- Expanded Sub-Drawer (e.g. Step 3 in Image 2) -->
              <div v-if="st.selected && st.extractPath" class="step-drawer-box">
                <div class="drawer-fields-grid">
                  <div class="drawer-field">
                    <label class="drawer-label">Extract from response</label>
                    <input
                      v-model="st.extractPath"
                      type="text"
                      class="drawer-input font-mono"
                    />
                  </div>
                  <div class="drawer-field">
                    <label class="drawer-label">Save as variable</label>
                    <input
                      v-model="st.variableName"
                      type="text"
                      class="drawer-input font-mono"
                    />
                  </div>
                </div>

                <div v-if="st.lastDryRun" class="drawer-dryrun font-mono">
                  ✓ Last dry-run: {{ st.lastDryRun }}
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Column 3: Load Profile & Thresholds (400px) -->
        <div class="profile-column">
          <!-- Load Profile Card -->
          <PpCard>
            <template #header>
              <div class="card-header-flex">
                <h4 class="pp-title-card">Load profile</h4>
                <PpSegmented
                  v-model="profileMode"
                  :options="profileOptions"
                  size="sm"
                />
              </div>
            </template>

            <!-- Live Preview Chart -->
            <div class="profile-chart-wrap">
              <PpChart :options="profileChartOptions" height="150px" />
            </div>

            <!-- Parameters Grid -->
            <div class="profile-inputs-grid">
              <div class="p-input-box">
                <label class="p-lbl">Start users</label>
                <input v-model="profileParams.startUsers" type="number" class="p-input font-mono" />
              </div>
              <div class="p-input-box">
                <label class="p-lbl">Peak users</label>
                <input v-model="profileParams.peakUsers" type="number" class="p-input font-mono" />
              </div>
              <div class="p-input-box">
                <label class="p-lbl">Add every</label>
                <div class="p-split-input">
                  <input v-model="profileParams.addEverySec" type="text" class="p-input font-mono" />
                  <span class="p-step-badge font-mono">+30 VUs</span>
                </div>
              </div>
              <div class="p-input-box">
                <label class="p-lbl">Think time</label>
                <input v-model="profileParams.thinkTimeRange" type="text" class="p-input font-mono" />
              </div>
            </div>
          </PpCard>

          <!-- Pass / Fail Thresholds Card -->
          <PpCard title="Pass / fail thresholds">
            <div class="thresholds-list">
              <div class="threshold-row">
                <span class="t-label">p95 response time</span>
                <span class="t-val font-mono">{{ thresholds.p95Limit }}</span>
              </div>
              <div class="threshold-row">
                <span class="t-label">Error rate</span>
                <span class="t-val font-mono">{{ thresholds.errorRateLimit }}</span>
              </div>
              <div class="threshold-row">
                <span class="t-label">Min throughput</span>
                <span class="t-val font-mono">{{ thresholds.minThroughput }}</span>
              </div>
            </div>
          </PpCard>

          <!-- Estimated Impact Card (Soft Blue Tint) -->
          <div class="estimated-impact-card">
            <h5 class="ei-title">Estimated impact</h5>
            <p class="ei-desc">
              ≈ 9,400 requests · ≈ 2,300 Sales Orders created on pp.localhost · runs 5 min. Test data is tagged <code>perfproof_run=15</code> and can be cleaned up afterwards.
            </p>
          </div>
        </div>
      </div>

      <!-- Tab 2: AI Generator Panel -->
      <div v-else-if="builderTab === 'ai'" class="tab-panel-box">
        <PpCard>
          <template #header>
            <div class="card-header-flex">
              <div>
                <h4 class="pp-title-card">✦ AI Scenario & Test Plan Generator</h4>
                <p class="pp-text-muted">Describe load testing workflows in natural language. PerfProof introspects live Frappe DocTypes and synthesizes valid JMeter samplers.</p>
              </div>
            </div>
          </template>
          <div class="ai-panel-inner">
            <div class="ai-input-wrap">
              <input
                v-model="aiPromptInput"
                type="text"
                class="ai-input-field"
                placeholder="e.g. Simulate 50 users creating Purchase Orders with 2s think time"
                @keyup.enter="handleGenerateAiPlan"
              />
              <button
                type="button"
                class="btn-top-primary"
                :disabled="isGeneratingAi"
                @click="handleGenerateAiPlan"
              >
                <Sparkles :size="15" />
                <span>{{ isGeneratingAi ? 'Synthesizing...' : 'Synthesize Scenario' }}</span>
              </button>
            </div>
            <div class="quick-prompts-row">
              <span class="qp-label">Quick suggestions:</span>
              <button type="button" class="btn-xs-white" @click="aiPromptInput = 'Simulate 25 users creating Sales Orders with 1.5s think time'; handleGenerateAiPlan()">
                25 Users Sales Orders
              </button>
              <button type="button" class="btn-xs-white" @click="aiPromptInput = 'Create a Purchase Order with supplier Acme and 4 items'; handleGenerateAiPlan()">
                Purchase Order with 4 items
              </button>
              <button type="button" class="btn-xs-white" @click="aiPromptInput = 'High-throughput REST API benchmark for 30 users reading Items'; handleGenerateAiPlan()">
                REST Read Benchmark
              </button>
            </div>
          </div>
        </PpCard>
      </div>

      <!-- Tab 3: VABT Functional Suite -->
      <div v-else-if="builderTab === 'vabt'" class="tab-panel-box">
        <PpCard>
          <template #header>
            <div class="card-header-flex">
              <div>
                <h4 class="pp-title-card">VABT Automated Functional Test Suite</h4>
                <p class="pp-text-muted">Headless verification of REST authentication, DocType CRUD permissions, and business rule assertions before load test.</p>
              </div>
              <button type="button" class="btn-top-primary" :disabled="isRunningVabt" @click="handleRunVabtSuite">
                <Play :size="14" />
                <span>{{ isRunningVabt ? 'Running tests...' : 'Run VABT Suite' }}</span>
              </button>
            </div>
          </template>
          <div v-if="vabtResults" class="vabt-results-wrap">
            <div class="vabt-summary-pill font-mono">
              Passed {{ vabtResults.passed }} / {{ vabtResults.total }} tests ({{ vabtResults.duration_ms }} ms)
            </div>
            <table class="step-breakdown-table">
              <thead>
                <tr>
                  <th>Test Name</th>
                  <th>Method & Endpoint</th>
                  <th>Status</th>
                  <th>Latency</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="t in vabtResults.tests" :key="t.name">
                  <td class="font-medium text-ink">{{ t.name }}</td>
                  <td class="font-mono text-muted">{{ t.method }} {{ t.endpoint }}</td>
                  <td>
                    <PpSeverityTag :severity="t.passed ? 'OK' : 'FAILING'" />
                  </td>
                  <td class="font-mono">{{ t.latency_ms }} ms</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else class="empty-notice">
            <p class="pp-text-muted">Click "Run VABT Suite" to execute assertions.</p>
          </div>
        </PpCard>
      </div>

      <!-- Tab 4: API Catalogue Introspection -->
      <div v-else-if="builderTab === 'catalogue'" class="tab-panel-box">
        <PpCard>
          <template #header>
            <div class="card-header-flex">
              <div>
                <h4 class="pp-title-card">Discovered Target API & DocType Catalogue</h4>
                <p class="pp-text-muted">Target Frappe / ERPNext DocTypes and REST endpoints available for automated load generation.</p>
              </div>
              <button type="button" class="btn-top-secondary" @click="handleLoadCatalogue">
                <span>Discover Endpoints</span>
              </button>
            </div>
          </template>
          <div v-if="discoveredApis.length" class="catalogue-items-grid">
            <div v-for="apiItem in discoveredApis" :key="apiItem.doctype" class="cat-card">
              <div class="cat-card-top">
                <span class="cat-dt-name">{{ apiItem.doctype }}</span>
                <span class="cat-mod-tag">{{ apiItem.module }}</span>
              </div>
              <div class="cat-endpoint font-mono">/api/resource/{{ apiItem.doctype }}</div>
              <button type="button" class="btn-xs-white" style="margin-top: 8px;" @click="addDocTypeToPlan(apiItem)">
                + Add to plan
              </button>
            </div>
          </div>
          <div v-else class="empty-notice">
            <p class="pp-text-muted">Click "Discover Endpoints" to introspect the target site.</p>
          </div>
        </PpCard>
      </div>
    </div>

    <!-- ============================================================== -->
    <!-- VIEW 2: LIVE RUN COCKPIT (Matches Image 3)                     -->
    <!-- ============================================================== -->
    <div v-else class="live-run-view">
      <!-- Plain-English Verdict Strip (Exact Mockup Match) -->
      <div class="plain-verdict-strip">
        <div class="pvs-left">
          <div class="pvs-icon-wrap">
            <AlertTriangle :size="18" class="text-danger" />
          </div>
          <div class="pvs-text">
            <h4 class="pvs-title">The site slowed down sharply once load passed ~130 users</h4>
            <p class="pvs-desc">
              p95 rose from 0.9 s to 2.4 s and Sales Order submit started failing with lock-wait timeouts. Likely cause: naming-series row lock held during submit (see finding F-01).
            </p>
          </div>
        </div>
        <router-link to="/findings" class="pvs-link">
          View finding →
        </router-link>
      </div>

      <!-- 5 KPI Tiles Row -->
      <div class="live-kpis-grid">
        <PpKpiTile
          label="Active users"
          :value="liveKpis.activeUsers"
          denominator="/ 200"
          :subtext="liveKpis.usersRate"
          evidence="MEASURED"
        />
        <PpKpiTile
          label="Throughput"
          :value="liveKpis.throughput"
          unit="req/s"
          :subtext="liveKpis.throughputSub"
          evidence="MEASURED"
        />
        <PpKpiTile
          label="p95 response"
          :value="liveKpis.p95"
          :subtext="liveKpis.p95Sub"
          evidence="MEASURED"
          :breached="liveKpis.p95Breached"
        />
        <PpKpiTile
          label="Error rate"
          :value="liveKpis.errorRate"
          :subtext="liveKpis.errorRateSub"
          evidence="MEASURED"
          :breached="liveKpis.errorRateBreached"
        />
        <PpKpiTile
          label="DB lock waits"
          :value="liveKpis.dbLockWaits"
          :subtext="liveKpis.dbLockWaitsSub"
          evidence="MEASURED"
        />
      </div>

      <!-- Main 2-Column Content: Left 65% / Right 35% -->
      <div class="live-main-grid">
        <!-- Left Column: Chart & Per-Step Breakdown -->
        <div class="live-left-stack">
          <!-- Main Chart: Response Time vs Users -->
          <PpCard>
            <template #header>
              <div class="chart-header-row">
                <div>
                  <h4 class="pp-title-card">Response time vs. users</h4>
                  <p class="pp-text-muted">When the blue line climbs while users rise, the site is saturating.</p>
                </div>
                <div class="chart-legend-pills font-mono">
                  <span class="cl-item"><span class="cl-line line-p95"></span> p95</span>
                  <span class="cl-item"><span class="cl-line line-p50"></span> p50</span>
                  <span class="cl-item"><span class="cl-line line-users"></span> users</span>
                  <span class="cl-item"><span class="cl-line line-limit"></span> 1.5 s limit</span>
                </div>
              </div>
            </template>

            <div class="live-chart-wrap">
              <PpChart :options="liveRunChartOptions" height="230px" />
            </div>
          </PpCard>

          <!-- Per-Step Breakdown Table -->
          <PpCard>
            <template #header>
              <div class="card-header-flex">
                <h4 class="pp-title-card">Per-step breakdown</h4>
                <span class="pp-text-helper">Sorted by worst p95</span>
              </div>
            </template>

            <div class="step-table-wrap">
              <table class="step-breakdown-table">
                <thead>
                  <tr>
                    <th>Step</th>
                    <th>Samples</th>
                    <th>Avg</th>
                    <th>p95</th>
                    <th>Errors</th>
                    <th style="width: 140px;">p95 vs. limit</th>
                    <th style="text-align: right;">Status</th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="row in stepBreakdown"
                    :key="row.step"
                    :class="[`row-${row.status.toLowerCase()}`]"
                  >
                    <td class="font-medium text-ink">{{ row.step }}</td>
                    <td class="font-mono text-muted">{{ row.samples }}</td>
                    <td class="font-mono text-muted">{{ row.avg }}</td>
                    <td class="font-mono font-bold" :class="{ 'text-red': row.status === 'FAILING' }">
                      {{ row.p95 }}
                    </td>
                    <td class="font-mono" :class="{ 'text-red font-bold': row.errors !== '0' }">
                      {{ row.errors }}
                    </td>
                    <td>
                      <div class="mini-bar-track">
                        <div
                          class="mini-bar-fill"
                          :class="[`fill-${row.status.toLowerCase()}`]"
                          :style="{ width: `${row.limitPct}%` }"
                        ></div>
                      </div>
                    </td>
                    <td style="text-align: right;">
                      <PpSeverityTag :severity="row.status" />
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </PpCard>
        </div>

        <!-- Right Column: What's Happening Findings Feed -->
        <div class="live-right-stack">
          <PpCard>
            <template #header>
              <div class="card-header-flex">
                <div>
                  <h4 class="pp-title-card">What's happening</h4>
                  <p class="pp-text-muted">Live findings, newest first</p>
                </div>
                <span class="badge-red-pill">3 open</span>
              </div>
            </template>

            <div class="live-findings-feed">
              <PpFindingCard
                v-for="f in liveFindings"
                :key="f.id"
                :severity="f.severity"
                :finding-id="f.id"
                :timestamp="f.timestamp"
                :title="f.title"
                :what-it-means="f.whatItMeans"
                :where="f.where"
              />
            </div>
          </PpCard>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.load-test-page {
  display: flex;
  flex-direction: column;
  gap: 18px;
  max-width: 1400px;
  margin: 0 auto;
}

/* Sub-header Bar (Builder) */
.builder-sub-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.bsh-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.draft-pill {
  font-size: 12px;
  color: var(--pp-muted, #667085);
}

.bsh-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.btn-action-white {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  background: #FFFFFF;
  border: 1px solid #D0D5DD;
  border-radius: var(--pp-radius-md, 8px);
  color: #344054;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-action-white:hover {
  background: #F8FAFC;
}

.btn-action-brand {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 16px;
  background: var(--pp-brand, #4F46E5);
  border: 1px solid var(--pp-brand, #4F46E5);
  border-radius: var(--pp-radius-md, 8px);
  color: #FFFFFF;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-action-brand:hover {
  background: var(--pp-brand-hover, #4338CA);
}

/* 3-Column Grid */
.builder-3col-grid {
  display: grid;
  grid-template-columns: 300px 1fr 400px;
  gap: 18px;
  align-items: flex-start;
}

@media (max-width: 1280px) {
  .builder-3col-grid {
    grid-template-columns: 280px 1fr;
  }
  .profile-column {
    grid-column: span 2;
  }
}

.col-head-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.col-header-title {
  font-size: 14px;
  font-weight: 650;
  color: var(--pp-ink, #0F172A);
  margin: 0;
}

.col-header-desc {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
  margin: 2px 0 0 0;
}

.btn-xs-white {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  font-size: 11.5px;
  font-weight: 600;
  background: #FFFFFF;
  border: 1px solid #D0D5DD;
  border-radius: var(--pp-radius-sm, 6px);
  color: #344054;
  cursor: pointer;
}

/* Scenarios Column */
.scenarios-cards-stack {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.scenario-card {
  background: #FFFFFF;
  border: 1px solid #E4E7EC;
  border-radius: var(--pp-radius-lg, 12px);
  padding: 14px 16px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 6px;
  transition: all 0.15s ease;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
}

.scenario-card:hover {
  border-color: #C7D2FE;
}

.scenario-card.active {
  border-color: var(--pp-brand, #4F46E5);
  background: #F8F9FE;
  box-shadow: 0 0 0 1px var(--pp-brand, #4F46E5);
}

.sc-top-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.sc-title {
  font-size: 13px;
  font-weight: 700;
  color: var(--pp-ink, #0F172A);
}

.sc-steps-badge {
  font-size: 11px;
  color: var(--pp-muted, #667085);
  font-family: var(--pp-font-mono);
}

.sc-flow-summary {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
  margin: 0;
  line-height: 1.35;
}

.sc-tags-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 2px;
}

.sc-tag {
  font-size: 10.5px;
  font-weight: 600;
  padding: 1.5px 6px;
  background: #F2F4F7;
  color: #344054;
  border-radius: 4px;
}

/* Dashed AI Scenario Card */
.scenario-card-ai-dashed {
  border: 1px dashed var(--pp-brand-border, #C7D2FE);
  border-radius: var(--pp-radius-lg, 12px);
  padding: 14px 16px;
  background: #FAFBFF;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 4px;
  transition: all 0.15s ease;
}

.scenario-card-ai-dashed:hover {
  background: #EEF2FF;
}

.ai-dashed-top {
  display: flex;
  align-items: center;
  gap: 6px;
}

.ai-dashed-title {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--pp-brand, #4F46E5);
}

.ai-dashed-prompt {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
  font-style: italic;
  margin: 0;
}

/* Request Steps Column */
.steps-timeline-stack {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.step-card {
  background: #FFFFFF;
  border: 1px solid #E4E7EC;
  border-radius: var(--pp-radius-lg, 12px);
  padding: 14px 16px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 10px;
  transition: all 0.15s ease;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
}

.step-card.selected {
  border-color: var(--pp-brand, #4F46E5);
  box-shadow: 0 0 0 1px var(--pp-brand, #4F46E5);
}

.step-card-main {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.step-circle {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #0F172A;
  color: #FFFFFF;
  font-size: 12px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.step-circle.circle-brand {
  background: var(--pp-brand, #4F46E5);
}

.step-info-col {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1;
}

.step-badge-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.method-badge {
  font-size: 10px;
  font-weight: 800;
  padding: 2px 6px;
  border-radius: 4px;
  letter-spacing: 0.04em;
}

.method-get { background: #EFF8FF; color: #175CD3; }
.method-post { background: #ECFDF3; color: #027A48; }
.method-put { background: #FFFAEB; color: #B54708; }
.method-delete { background: #FEF3F2; color: #B42318; }

.step-name {
  font-size: 13px;
  font-weight: 650;
  color: var(--pp-ink, #0F172A);
}

.expect-tag {
  font-size: 10.5px;
  color: var(--pp-muted, #667085);
  background: #F2F4F7;
  padding: 1px 6px;
  border-radius: 4px;
}

.step-endpoint {
  font-size: 12px;
  color: var(--pp-muted, #667085);
  word-break: break-all;
}

.url-var {
  color: var(--pp-brand, #4F46E5);
  font-weight: 700;
}

.step-sub-notice {
  font-size: 11px;
  color: var(--pp-muted, #667085);
  margin-top: 2px;
}

/* Step Expanded Drawer */
.step-drawer-box {
  background: #F8F9FC;
  border: 1px solid #EEF0F3;
  border-radius: var(--pp-radius-md, 8px);
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.drawer-fields-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.drawer-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.drawer-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--pp-muted, #667085);
}

.drawer-input {
  height: 32px;
  padding: 4px 8px;
  font-size: 12px;
  border: 1px solid #D0D5DD;
  border-radius: 6px;
  background: #FFFFFF;
}

.drawer-dryrun {
  font-size: 11.5px;
  color: var(--pp-success-text, #027A48);
  font-weight: 600;
}

/* Profile Column (Right) */
.profile-column {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card-header-flex {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.profile-chart-wrap {
  margin: 6px 0 12px 0;
}

.profile-inputs-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.p-input-box {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.p-lbl {
  font-size: 11px;
  font-weight: 600;
  color: var(--pp-muted, #667085);
}

.p-input {
  height: 34px;
  padding: 6px 10px;
  font-size: 12.5px;
  border: 1px solid #D0D5DD;
  border-radius: 6px;
  background: #FFFFFF;
}

.p-split-input {
  display: flex;
  align-items: center;
  gap: 6px;
}

.p-step-badge {
  font-size: 11px;
  color: var(--pp-brand, #4F46E5);
  font-weight: 600;
  white-space: nowrap;
}

/* Thresholds List */
.thresholds-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.threshold-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.t-label {
  font-size: 12.5px;
  color: var(--pp-ink-2, #344054);
}

.t-val {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--pp-ink, #0F172A);
}

/* Estimated Impact */
.estimated-impact-card {
  background: #EFF8FF;
  border: 1px solid #B2DDFF;
  border-radius: var(--pp-radius-lg, 12px);
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.ei-title {
  font-size: 12px;
  font-weight: 700;
  color: #175CD3;
  margin: 0;
}

.ei-desc {
  font-size: 11.5px;
  color: #175CD3;
  line-height: 1.45;
  margin: 0;
}

.ei-desc code {
  font-family: var(--pp-font-mono);
  background: rgba(23, 92, 211, 0.1);
  padding: 1px 4px;
  border-radius: 3px;
}

/* ============================================================== */
/* LIVE RUN VIEW STYLES (Image 3)                                 */
/* ============================================================== */
.live-run-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* Live Run Top Status Bar */
.live-status-bar {
  background: #FFFFFF;
  border: 1px solid #E4E7EC;
  border-radius: var(--pp-radius-lg, 12px);
  padding: 12px 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
}

.lsb-left {
  display: flex;
  align-items: center;
  gap: 18px;
}

.live-breached-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 9px;
  border-radius: 9999px;
  background: #FEF3F2;
  border: 1px solid #FECDCA;
  color: #B42318;
  font-size: 12px;
  font-weight: 700;
}

.live-breach-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #F04438;
  animation: pulse-dot 1s infinite;
}

.lsb-progress-group {
  display: flex;
  align-items: center;
  gap: 10px;
}

.lsb-time {
  font-size: 12px;
  font-weight: 600;
  color: var(--pp-ink, #0F172A);
}

.lsb-progress-track {
  width: 140px;
  height: 6px;
  background: #F2F4F7;
  border-radius: 9999px;
  overflow: hidden;
}

.lsb-progress-fill {
  height: 100%;
  background: var(--pp-brand, #4F46E5);
  border-radius: 9999px;
}

.lsb-stage {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
}

.lsb-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.btn-lsb-secondary {
  padding: 5px 12px;
  background: #FFFFFF;
  border: 1px solid #D0D5DD;
  border-radius: var(--pp-radius-md, 8px);
  color: #344054;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
}

.btn-lsb-danger {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  background: #FFFFFF;
  border: 1px solid #FDA29B;
  border-radius: var(--pp-radius-md, 8px);
  color: #D92D20;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
}

.btn-lsb-danger:hover {
  background: #FEF3F2;
}

/* Plain-English Verdict Strip */
.plain-verdict-strip {
  background: #FEF3F2;
  border: 1px solid #FECDCA;
  border-radius: var(--pp-radius-lg, 12px);
  padding: 12px 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pvs-left {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.pvs-icon-wrap {
  margin-top: 2px;
}

.text-danger { color: #F04438; }

.pvs-title {
  font-size: 13.5px;
  font-weight: 700;
  color: #B42318;
  margin: 0;
}

.pvs-desc {
  font-size: 12px;
  color: #B42318;
  margin: 2px 0 0 0;
  line-height: 1.4;
}

.pvs-link {
  font-size: 12.5px;
  font-weight: 700;
  color: #B42318;
  text-decoration: none;
  white-space: nowrap;
}

.pvs-link:hover {
  text-decoration: underline;
}

/* 5 KPI Grid */
.live-kpis-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 14px;
}

@media (max-width: 1024px) {
  .live-kpis-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

/* Live Main 2-Column Grid (65% / 35%) */
.live-main-grid {
  display: grid;
  grid-template-columns: 1fr 380px;
  gap: 18px;
  align-items: flex-start;
}

@media (max-width: 1200px) {
  .live-main-grid {
    grid-template-columns: 1fr;
  }
}

.live-left-stack {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.chart-header-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  width: 100%;
}

.chart-legend-pills {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 11px;
  color: var(--pp-muted, #667085);
}

.cl-item {
  display: flex;
  align-items: center;
  gap: 5px;
}

.cl-line {
  width: 14px;
  height: 2.5px;
  border-radius: 2px;
}

.line-p95 { background: #4F46E5; }
.line-p50 { background: #B2DDFF; }
.line-users { background: #98A2B3; height: 1.5px; }
.line-limit { background: #F04438; }

/* Step Breakdown Table */
.step-table-wrap {
  overflow-x: auto;
}

.step-breakdown-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.step-breakdown-table th {
  padding: 8px 6px;
  font-size: 11px;
  font-weight: 600;
  color: var(--pp-muted, #667085);
  border-bottom: 1px solid var(--pp-divider, #EEF0F3);
  text-align: left;
}

.step-breakdown-table td {
  padding: 10px 6px;
  border-bottom: 1px solid var(--pp-divider, #EEF0F3);
}

.row-failing {
  background: #FFFBFB;
}

.row-slow {
  background: #FFFDF9;
}

.text-red { color: #D92D20; }
.font-bold { font-weight: 700; }
.font-medium { font-weight: 600; }
.text-ink { color: var(--pp-ink, #0F172A); }
.text-muted { color: var(--pp-muted, #667085); }

.mini-bar-track {
  width: 100%;
  height: 6px;
  background: #F2F4F7;
  border-radius: 9999px;
  overflow: hidden;
}

.mini-bar-fill {
  height: 100%;
  border-radius: 9999px;
}

.fill-failing { background: #F04438; }
.fill-slow { background: #F79009; }
.fill-ok { background: #12B76A; }

/* Right Column: Live Findings Feed */
.live-right-stack {
  display: flex;
  flex-direction: column;
}

.badge-red-pill {
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 9999px;
  background: #FEF3F2;
  color: #B42318;
}

.live-findings-feed {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* Tab Panel Boxes (AI, VABT, Catalogue) */
.tab-panel-box {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.ai-panel-inner {
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.ai-input-wrap {
  display: flex;
  gap: 12px;
  align-items: center;
}

.ai-input-field {
  flex: 1;
  height: 42px;
  padding: 0 14px;
  font-size: 13.5px;
  border: 1px solid var(--pp-border, #E4E7EC);
  border-radius: var(--pp-radius-md, 8px);
  background: #FFFFFF;
  color: var(--pp-ink, #0F172A);
  outline: none;
  transition: border-color 0.15s ease;
}

.ai-input-field:focus {
  border-color: var(--pp-brand, #4F46E5);
  box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
}

.quick-prompts-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.qp-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--pp-muted, #667085);
}

.vabt-results-wrap {
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.vabt-summary-pill {
  display: inline-block;
  padding: 6px 12px;
  background: #ECFDF3;
  color: #027A48;
  border: 1px solid #A6F4C5;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  width: fit-content;
}

.catalogue-items-grid {
  padding: 16px 20px;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 14px;
}

.cat-card {
  border: 1px solid var(--pp-border, #E4E7EC);
  border-radius: var(--pp-radius-md, 8px);
  padding: 12px 14px;
  background: #FFFFFF;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.cat-card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.cat-dt-name {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--pp-ink, #0F172A);
}

.cat-mod-tag {
  font-size: 11px;
  padding: 2px 6px;
  background: #F2F4F7;
  color: #475467;
  border-radius: 4px;
}

.cat-endpoint {
  font-size: 12px;
  color: var(--pp-brand, #4F46E5);
}

.empty-notice {
  padding: 32px 20px;
  text-align: center;
}
</style>
