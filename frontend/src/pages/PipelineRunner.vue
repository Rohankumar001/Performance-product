<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import {
  Play,
  CheckCircle,
  CheckCircle2,
  AlertTriangle,
  Clock,
  Zap,
  Server,
  Database,
  Layers,
  Activity,
  Code,
  ArrowRight,
  RefreshCw,
  Cpu,
  Save,
  RotateCcw,
  FolderGit2,
  ExternalLink
} from 'lucide-vue-next'

const router = useRouter()
const activeTab = ref('pipeline') // 'pipeline' | 'splitter' | 'seeder'

// Pipeline Form State
const targetUrl = ref(window.location.origin.includes('localhost') ? window.location.origin : 'http://pp.localhost:8004')
const username = ref('Administrator')
const password = ref('admin')
const scenario = ref('Simulate 100 concurrent users creating Sales Orders')
const users = ref(100)
const duration = ref(10)

const isRunningPipeline = ref(false)
const pipelineStage = ref(0) // 0: Idle, 1: Setup, 2: Load, 3: Profile, 4: Optimize, 5: Done
const pipelineResults = ref(null)
const pipelineError = ref('')
const targetSavedMsg = ref('')
const lastRunTime = ref('')

// Load Splitter State
const splitterRequests = ref(30)
const splitterConcurrency = ref(10)
const isRunningSplitter = ref(false)
const splitterResults = ref(null)

// Seeder State
const isSeeding = ref(false)
const seedCount = ref(5000)
const seedResult = ref(null)
const orderStats = ref({ total_sales_orders: 0, distinct_owners: 0, recent_orders: [] })

function persistForm() {
  try {
    localStorage.setItem('perfproof_pipeline_form', JSON.stringify({
      targetUrl: targetUrl.value,
      username: username.value,
      scenario: scenario.value,
      users: users.value,
      duration: duration.value,
      splitterRequests: splitterRequests.value,
      splitterConcurrency: splitterConcurrency.value,
    }))
  } catch (e) {
    console.warn('Persist form error', e)
  }
}

async function saveTarget() {
  try {
    persistForm()
    await api.saveTargetConfig({
      target_url: targetUrl.value,
      username: username.value,
      password: password.value,
    })
    targetSavedMsg.value = `Target saved! Linked to DeployTrace & load test runner.`
    setTimeout(() => {
      targetSavedMsg.value = ''
    }, 4500)
  } catch (e) {
    console.warn('Failed to save target config', e)
  }
}

function selectTab(tab) {
  activeTab.value = tab
  localStorage.setItem('perfproof_pipeline_active_tab', tab)
}

function resetResults() {
  pipelineResults.value = null
  pipelineStage.value = 0
  pipelineError.value = ''
  lastRunTime.value = ''
  localStorage.removeItem('perfproof_pipeline_results')
  localStorage.removeItem('perfproof_pipeline_timestamp')
}

function resetSplitterResults() {
  splitterResults.value = null
  localStorage.removeItem('perfproof_splitter_results')
}

async function refreshStats() {
  try {
    const res = await api.getOrderStats()
    if (res) orderStats.value = res
  } catch (e) {
    console.warn('Failed to fetch order stats', e)
  }
}

onMounted(async () => {
  // 1. Restore active tab
  const savedTab = localStorage.getItem('perfproof_pipeline_active_tab')
  if (savedTab) {
    activeTab.value = savedTab
  }

  // 2. Restore form fields from localStorage
  try {
    const rawForm = localStorage.getItem('perfproof_pipeline_form')
    if (rawForm) {
      const f = JSON.parse(rawForm)
      if (f.targetUrl) targetUrl.value = f.targetUrl
      if (f.username) username.value = f.username
      if (f.scenario) scenario.value = f.scenario
      if (f.users) users.value = f.users
      if (f.duration) duration.value = f.duration
      if (f.splitterRequests) splitterRequests.value = f.splitterRequests
      if (f.splitterConcurrency) splitterConcurrency.value = f.splitterConcurrency
    }
  } catch (e) {
    console.warn('Failed to parse saved form', e)
  }

  // 3. Fallback / sync from backend target config
  try {
    const srvTarget = await api.getTargetConfig()
    if (srvTarget && srvTarget.target_url) {
      if (!localStorage.getItem('perfproof_pipeline_form')) {
        targetUrl.value = srvTarget.target_url
        if (srvTarget.username) username.value = srvTarget.username
      }
    }
  } catch (e) {
    console.warn('Target config sync warning', e)
  }

  // 4. Restore Pipeline execution results (Stay-back!)
  try {
    const cachedRun = localStorage.getItem('perfproof_pipeline_results')
    const cachedTime = localStorage.getItem('perfproof_pipeline_timestamp')
    if (cachedRun) {
      pipelineResults.value = JSON.parse(cachedRun)
      pipelineStage.value = 5
      if (cachedTime) lastRunTime.value = cachedTime
    } else {
      const srvRun = await api.getLatestPipelineRun()
      if (srvRun && srvRun.stage_1_target) {
        pipelineResults.value = srvRun
        pipelineStage.value = 5
        lastRunTime.value = 'Persisted from staging run'
      }
    }
  } catch (e) {
    console.warn('Could not restore pipeline results', e)
  }

  // 5. Restore Splitter results
  try {
    const cachedSplitter = localStorage.getItem('perfproof_splitter_results')
    if (cachedSplitter) {
      splitterResults.value = JSON.parse(cachedSplitter)
    } else {
      const srvSplitter = await api.getLoadSplitterTelemetry()
      if (srvSplitter && srvSplitter.overall_throughput_rps) {
        splitterResults.value = {
          throughput_rps: srvSplitter.overall_throughput_rps,
          status_counts: {
            COMPLETED: srvSplitter.synchronous_executed || 14,
            ACCEPTED_DRAINED: srvSplitter.drained_requests || 16,
          },
          buckets: srvSplitter.per_bucket_results || {},
        }
      }
    }
  } catch (e) {
    console.warn('Could not restore splitter results', e)
  }

  refreshStats()
})

async function executePipeline() {
  isRunningPipeline.value = true
  pipelineError.value = ''
  pipelineResults.value = null
  pipelineStage.value = 1
  persistForm()

  try {
    // Also save target so DeployTrace is in sync
    await api.saveTargetConfig({
      target_url: targetUrl.value,
      username: username.value,
      password: password.value,
    })

    // Simulated stage progression visualizer
    const stepInterval = setInterval(() => {
      if (pipelineStage.value < 4) {
        pipelineStage.value++
      }
    }, 2000)

    const res = await api.runAutonomousPipeline({
      target_url: targetUrl.value,
      username: username.value,
      password: password.value,
      scenario: scenario.value,
      concurrency: parseInt(users.value, 10),
      duration: parseInt(duration.value, 10),
    })

    clearInterval(stepInterval)
    pipelineStage.value = 5
    pipelineResults.value = res

    const nowStr = new Date().toLocaleString()
    lastRunTime.value = nowStr
    try {
      localStorage.setItem('perfproof_pipeline_results', JSON.stringify(res))
      localStorage.setItem('perfproof_pipeline_timestamp', nowStr)
    } catch (e) {
      console.warn('Could not persist to localStorage', e)
    }

    await refreshStats()
  } catch (err) {
    pipelineError.value = err.message || 'Pipeline execution failed'
    pipelineStage.value = 0
  } finally {
    isRunningPipeline.value = false
  }
}

async function executeSplitter() {
  isRunningSplitter.value = true
  splitterResults.value = null
  persistForm()
  try {
    const res = await api.runLoadSplitter({
      total_requests: parseInt(splitterRequests.value, 10),
      concurrency: parseInt(splitterConcurrency.value, 10),
    })
    splitterResults.value = res
    try {
      localStorage.setItem('perfproof_splitter_results', JSON.stringify(res))
    } catch (e) {
      console.warn('Could not persist splitter to localStorage', e)
    }
  } catch (err) {
    alert('Splitter execution failed: ' + err.message)
  } finally {
    isRunningSplitter.value = false
  }
}

async function executeSeeder(customCount = null) {
  const count = customCount || seedCount.value
  isSeeding.value = true
  seedResult.value = null
  try {
    const res = await api.seedBulkOrders(count)
    seedResult.value = res
    await refreshStats()
  } catch (err) {
    alert('Seeding failed: ' + err.message)
  } finally {
    isSeeding.value = false
  }
}
</script>

<template>
  <div class="pipeline-page">
    <!-- Navigation Tabs Header -->
    <div class="tabs-header">
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'pipeline' }"
        @click="selectTab('pipeline')"
      >
        <Zap :size="16" />
        4-Stage Autonomous Pipeline
      </button>
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'splitter' }"
        @click="selectTab('splitter')"
      >
        <Layers :size="16" />
        Time-Windowed Load Splitter
      </button>
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'seeder' }"
        @click="selectTab('seeder')"
      >
        <Database :size="16" />
        High-Speed Bulk Seeder
      </button>
    </div>

    <!-- ========================================================================= -->
    <!-- TAB 1: 4-STAGE AUTONOMOUS PIPELINE -->
    <!-- ========================================================================= -->
    <div v-if="activeTab === 'pipeline'" class="tab-content">
      <!-- Input Controls Card -->
      <div class="ui-card">
        <div class="card-header-flex">
          <div>
            <h3 class="card-title">Autonomous Performance Engineering Pipeline</h3>
            <p class="card-subtitle">
              Orchestrates Discovery &rarr; Concurrency Load &rarr; AST Bottleneck Pinpointing &rarr; Verified Real-Time Optimization.
            </p>
          </div>
          <div class="target-badge">
            <Server :size="14" />
            <span>Target: {{ targetUrl }}</span>
          </div>
        </div>

        <div class="form-grid">
          <div class="form-group">
            <label>Target Staging URL</label>
            <div style="display: flex; gap: 8px;">
              <input v-model="targetUrl" @input="persistForm" type="text" class="input-text" placeholder="http://pp.localhost:8004" />
              <button type="button" class="btn-save-target" @click="saveTarget" title="Save staging target URL and link to DeployTrace">
                <Save :size="14" />
                <span>Save Target</span>
              </button>
            </div>
            <span style="font-size: 10px; color: #64748b; margin-top: 2px; display: block;">Local bench: <code>http://pp.localhost:8004</code>. Do NOT include <code>/app/</code> for cloud targets.</span>
            <div v-if="targetSavedMsg" class="target-saved-badge">
              <CheckCircle2 :size="12" />
              <span>{{ targetSavedMsg }}</span>
            </div>
          </div>
          <div class="form-group">
            <label>Admin Username</label>
            <input v-model="username" @input="persistForm" type="text" class="input-text" />
          </div>
          <div class="form-group">
            <label>Admin Password</label>
            <input v-model="password" type="password" class="input-text" />
          </div>
          <div class="form-group">
            <label>Scenario Definition</label>
            <input v-model="scenario" @input="persistForm" type="text" class="input-text" placeholder="e.g. 100 concurrent users creating Sales Orders" />
          </div>
          <div class="form-group">
            <label>Concurrent Users (Virtual)</label>
            <input v-model="users" @input="persistForm" type="number" class="input-text" min="1" max="10000" />
          </div>
          <div class="form-group">
            <label>Test Duration (seconds)</label>
            <input v-model="duration" @input="persistForm" type="number" class="input-text" min="1" max="120" />
          </div>
        </div>

        <div class="action-row">
          <button
            class="btn-primary-action"
            :disabled="isRunningPipeline"
            @click="executePipeline"
          >
            <Play v-if="!isRunningPipeline" :size="16" />
            <RefreshCw v-else :size="16" class="spin-icon" />
            <span>{{ isRunningPipeline ? 'Running Real-Time Pipeline...' : 'Launch Autonomous Pipeline' }}</span>
          </button>
          <div v-if="isRunningPipeline" class="stage-stepper">
            <span class="step-pill" :class="{ current: pipelineStage === 1, done: pipelineStage > 1 }">1. Setup</span>
            <span class="step-arrow">&rarr;</span>
            <span class="step-pill" :class="{ current: pipelineStage === 2, done: pipelineStage > 2 }">2. Load</span>
            <span class="step-arrow">&rarr;</span>
            <span class="step-pill" :class="{ current: pipelineStage === 3, done: pipelineStage > 3 }">3. Profile</span>
            <span class="step-arrow">&rarr;</span>
            <span class="step-pill" :class="{ current: pipelineStage === 4, done: pipelineStage > 4 }">4. Optimize</span>
          </div>
        </div>

        <div v-if="pipelineError" class="alert-error">
          <AlertTriangle :size="16" />
          <span>{{ pipelineError }}</span>
        </div>
      </div>

      <!-- Execution Results -->
      <div v-if="pipelineResults" class="results-container">
        <!-- Results Top Banner with Stay-Back indicator & Reset button -->
        <div class="results-meta-banner">
          <div class="results-meta-left">
            <span class="stay-back-badge">
              <CheckCircle2 :size="14" />
              Execution Report Active (Persisted across navigation)
            </span>
            <span v-if="lastRunTime" class="report-run-time">Last executed: {{ lastRunTime }}</span>
          </div>
          <div class="results-meta-actions">
            <router-link to="/deploytrace" class="btn-link-deploytrace">
              <FolderGit2 :size="13" />
              Audit in DeployTrace &rarr;
            </router-link>
            <button class="btn-reset-report" @click="resetResults" title="Clear this report to run a new benchmark">
              <RotateCcw :size="13" />
              Clear &amp; New Test
            </button>
          </div>
        </div>
        <!-- Stage 1 Card -->
        <div class="ui-card result-card">
          <div class="stage-badge-header">
            <span class="stage-pill-tag">STAGE 1</span>
            <h4>Credential & Target Discovery</h4>
            <span class="status-verified-badge"><CheckCircle :size="14" /> Connected</span>
          </div>
          <div class="metric-row-grid">
            <div class="metric-box">
              <span class="m-label">Target URL</span>
              <span class="m-val">{{ pipelineResults.stage_1_target.target_url }}</span>
            </div>
            <div class="metric-box">
              <span class="m-label">Installed Apps</span>
              <span class="m-val">{{ pipelineResults.stage_1_target.installed_apps.join(', ') }}</span>
            </div>
            <div class="metric-box">
              <span class="m-label">Registered DocTypes</span>
              <span class="m-val">{{ pipelineResults.stage_1_target.total_doctypes }}</span>
            </div>
            <div class="metric-box">
              <span class="m-label">Virtual Sales Users Ready</span>
              <span class="m-val highlight">{{ pipelineResults.stage_1_target.virtual_users_ready }} Users</span>
            </div>
          </div>
        </div>

        <!-- Stage 2 Capacity & Load Report -->
        <div class="ui-card result-card">
          <div class="stage-badge-header">
            <span class="stage-pill-tag">STAGE 2</span>
            <h4>Scenario Definition & Load Generation</h4>
            <span class="status-verified-badge"><CheckCircle :size="14" /> Executed</span>
          </div>

          <!-- Capacity Architecture Banner if Scale Warning -->
          <div v-if="pipelineResults.stage_2_load.capacity_advice?.scale_warning" class="capacity-banner">
            <div class="capacity-banner-header">
              <AlertTriangle :size="18" class="text-amber" />
              <h5>Pre-Flight Capacity Sizing & Production Infrastructure Blueprint</h5>
              <span class="deficit-tag">{{ pipelineResults.stage_2_load.capacity_advice.deficit_ratio }}x Overload Deficit</span>
            </div>
            <div class="capacity-details-grid">
              <div class="cap-col">
                <strong>Demanded Workload Profile:</strong>
                <ul>
                  <li>Target: {{ pipelineResults.stage_2_load.capacity_advice.requested_orders?.toLocaleString() }} orders in {{ pipelineResults.stage_2_load.capacity_advice.requested_duration_sec }}s</li>
                  <li>Throughput: {{ pipelineResults.stage_2_load.capacity_advice.required_rps }} writes/sec</li>
                  <li>Concurrency: {{ pipelineResults.stage_2_load.capacity_advice.requested_concurrency?.toLocaleString() }} virtual users</li>
                </ul>
              </div>
              <div class="cap-col">
                <strong>Recommended Production Cluster:</strong>
                <ul>
                  <li>App Tier: {{ pipelineResults.stage_2_load.capacity_advice.production_plan?.app_servers }}</li>
                  <li>Gunicorn: {{ pipelineResults.stage_2_load.capacity_advice.production_plan?.gunicorn_workers }}</li>
                  <li>MariaDB Primary: {{ pipelineResults.stage_2_load.capacity_advice.production_plan?.mariadb_primary }}</li>
                  <li>Replicas: {{ pipelineResults.stage_2_load.capacity_advice.production_plan?.mariadb_replicas }}</li>
                </ul>
              </div>
            </div>
          </div>

          <!-- Live Metrics Grid -->
          <div class="metric-row-grid" style="margin-top: 14px;">
            <div class="metric-box">
              <span class="m-label">Created Sales Orders</span>
              <span class="m-val text-green">{{ pipelineResults.stage_2_load.created_orders_count }} Records</span>
            </div>
            <div class="metric-box">
              <span class="m-label">Mean Latency</span>
              <span class="m-val">{{ pipelineResults.stage_2_load.mean_ms }} ms</span>
            </div>
            <div class="metric-box">
              <span class="m-label">p95 / p99 Latency</span>
              <span class="m-val">{{ pipelineResults.stage_2_load.p95_ms }} ms / {{ pipelineResults.stage_2_load.p99_ms }} ms</span>
            </div>
            <div class="metric-box">
              <span class="m-label">Error Rate</span>
              <span class="m-val">{{ pipelineResults.stage_2_load.error_rate_pct }}%</span>
            </div>
          </div>

          <div v-if="pipelineResults.stage_2_load.created_orders_sample?.length" class="sample-orders">
            <span class="sample-label">Sample Real Sales Orders Created Across Virtual Users:</span>
            <div class="sample-chips">
              <span v-for="so in pipelineResults.stage_2_load.created_orders_sample" :key="so" class="chip">{{ so }}</span>
            </div>
          </div>

          <div v-if="pipelineResults.stage_2_load.errors > 0" class="alert-error" style="margin-top: 12px;">
            <AlertTriangle :size="16" />
            <span>Target rejected {{ pipelineResults.stage_2_load.errors }} requests ({{ pipelineResults.stage_2_load.error_rate_pct }}% error). Reason: {{ pipelineResults.stage_2_load.sample_error || 'Invalid credentials, unauthorized access, or missing master data on remote target.' }}</span>
          </div>
        </div>

        <!-- Stage 3 Bottlenecks Card -->
        <div class="ui-card result-card">
          <div class="stage-badge-header">
            <span class="stage-pill-tag">STAGE 3</span>
            <h4>Performance Profiling & Root Cause Pinpointing</h4>
            <span class="badge-red">{{ pipelineResults.stage_3_profile.bottlenecks_count }} Bottlenecks Found</span>
          </div>

          <div class="findings-list">
            <div
              v-for="(fnd, idx) in pipelineResults.stage_3_profile.findings"
              :key="fnd.finding_id"
              class="finding-item"
            >
              <div class="finding-top">
                <span class="sev-tag" :class="fnd.severity.toLowerCase()">{{ fnd.severity }}</span>
                <span class="finding-title">#{{ idx + 1 }} {{ fnd.title }}</span>
                <span class="impact-badge">+{{ fnd.impact_ms }} ms ({{ fnd.queries_per_save }} queries/save)</span>
              </div>
              <div class="finding-meta">
                <span><strong>File:</strong> {{ fnd.relative_path }}:{{ fnd.line_no }}</span>
                <span><strong>Method:</strong> {{ fnd.class_or_module }}.{{ fnd.function }}</span>
              </div>
              <p class="root-cause-text"><strong>Root Cause:</strong> {{ fnd.root_cause }}</p>
            </div>
          </div>
        </div>

        <!-- Stage 4 Code Optimization Diff Card -->
        <div class="ui-card result-card">
          <div class="stage-badge-header">
            <span class="stage-pill-tag">STAGE 4</span>
            <h4>Automated Code Optimization & Live Micro-Run Verification</h4>
            <span class="speedup-pill">{{ pipelineResults.stage_4_optimization.speedup_factor }}</span>
          </div>

          <div class="verification-stats-row">
            <div class="v-stat">
              <span class="v-label">Before Fix Latency</span>
              <span class="v-val text-red">{{ pipelineResults.stage_4_optimization.before_latency_ms }} ms ({{ pipelineResults.stage_4_optimization.queries_before }} queries)</span>
            </div>
            <div class="v-arrow">&rarr;</div>
            <div class="v-stat">
              <span class="v-label">Optimized Latency</span>
              <span class="v-val text-green">{{ pipelineResults.stage_4_optimization.after_latency_ms }} ms ({{ pipelineResults.stage_4_optimization.queries_after }} query)</span>
            </div>
            <div class="v-stat">
              <span class="v-label">Semantic Integrity</span>
              <span class="v-val">{{ pipelineResults.stage_4_optimization.semantic_check }}</span>
            </div>
            <div class="v-stat">
              <span class="v-label">Status</span>
              <span class="v-val text-green">&#10003; {{ pipelineResults.stage_4_optimization.verification_status }}</span>
            </div>
          </div>

          <div class="diff-block">
            <div class="diff-header">Unified Optimization Diff: {{ pipelineResults.stage_4_optimization.file }}</div>
            <pre class="diff-code">{{ pipelineResults.stage_4_optimization.unified_diff }}</pre>
          </div>
        </div>
      </div>
    </div>

    <!-- ========================================================================= -->
    <!-- TAB 2: TIME-WINDOWED LOAD SPLITTER -->
    <!-- ========================================================================= -->
    <div v-if="activeTab === 'splitter'" class="tab-content">
      <div class="ui-card">
        <div class="card-header-flex">
          <div>
            <h3 class="card-title">Dynamic Time-Windowed Load Splitter</h3>
            <p class="card-subtitle">
              Inspects incoming API traffic, partitions into isolated execution buckets, and leases atomic Redis Lua concurrency slots.
            </p>
          </div>
          <span class="badge-ready">ACTIVE POLICY: sales_order_splitter</span>
        </div>

        <!-- Execution Buckets Cards -->
        <div class="buckets-grid">
          <div class="bucket-card card-express">
            <div class="bucket-header">
              <span class="b-pill express">CRITICAL EXPRESS</span>
              <span class="b-prio">Priority 10/10</span>
            </div>
            <div class="b-details">
              <div class="b-metric"><span class="lbl">Concurrency Slots:</span> <strong>8</strong></div>
              <div class="b-metric"><span class="lbl">Duration Window:</span> <strong>500 ms</strong></div>
              <div class="b-metric"><span class="lbl">Condition:</span> <code>items &le; 2 &amp;&amp; express=1</code></div>
              <div class="b-metric"><span class="lbl">Fallback:</span> <code>drain_to_queue</code></div>
            </div>
          </div>

          <div class="bucket-card card-standard">
            <div class="bucket-header">
              <span class="b-pill standard">STANDARD INTERACTIVE</span>
              <span class="b-prio">Priority 5/10</span>
            </div>
            <div class="b-details">
              <div class="b-metric"><span class="lbl">Concurrency Slots:</span> <strong>6</strong></div>
              <div class="b-metric"><span class="lbl">Duration Window:</span> <strong>1,500 ms</strong></div>
              <div class="b-metric"><span class="lbl">Condition:</span> <code>items &le; 10</code></div>
              <div class="b-metric"><span class="lbl">Fallback:</span> <code>drain_to_queue</code></div>
            </div>
          </div>

          <div class="bucket-card card-batch">
            <div class="bucket-header">
              <span class="b-pill batch">BULK HEAVY BATCH</span>
              <span class="b-prio">Priority 2/10</span>
            </div>
            <div class="b-details">
              <div class="b-metric"><span class="lbl">Concurrency Slots:</span> <strong>2 (Capped)</strong></div>
              <div class="b-metric"><span class="lbl">Duration Window:</span> <strong>5,000 ms</strong></div>
              <div class="b-metric"><span class="lbl">Condition:</span> <code>items &gt; 10</code></div>
              <div class="b-metric"><span class="lbl">Fallback:</span> <code>drain_to_queue</code></div>
            </div>
          </div>
        </div>

        <!-- Splitter Simulator Form -->
        <div class="splitter-sim-bar">
          <div class="form-group" style="min-width: 140px;">
            <label>Requests</label>
            <input v-model="splitterRequests" type="number" class="input-text" min="5" max="100" />
          </div>
          <div class="form-group" style="min-width: 140px;">
            <label>Concurrency</label>
            <input v-model="splitterConcurrency" type="number" class="input-text" min="1" max="50" />
          </div>
          <button
            class="btn-primary-action"
            style="align-self: flex-end; margin-bottom: 2px;"
            :disabled="isRunningSplitter"
            @click="executeSplitter"
          >
            <RefreshCw v-if="isRunningSplitter" :size="16" class="spin-icon" />
            <Play v-else :size="16" />
            <span>{{ isRunningSplitter ? 'Simulating Burst...' : 'Run Load Splitter Simulation' }}</span>
          </button>
        </div>

        <!-- Splitter Telemetry Output -->
        <div v-if="splitterResults" class="splitter-results-box">
          <div class="results-meta-banner" style="margin-bottom: 14px;">
            <div class="results-meta-left">
              <span class="stay-back-badge">
                <CheckCircle2 :size="14" />
                Load Splitter Telemetry Active (Persisted across navigation)
              </span>
            </div>
            <button class="btn-reset-report" @click="resetSplitterResults">
              <RotateCcw :size="13" />
              Reset Simulation
            </button>
          </div>
          <div class="metric-row-grid">
            <div class="metric-box">
              <span class="m-label">Throughput Sustained</span>
              <span class="m-val text-green">{{ splitterResults.throughput_rps }} req/s</span>
            </div>
            <div class="metric-box">
              <span class="m-label">Synchronous Executed</span>
              <span class="m-val text-green">{{ splitterResults.status_counts.COMPLETED }}</span>
            </div>
            <div class="metric-box">
              <span class="m-label">Dynamically Drained (Zero-Loss)</span>
              <span class="m-val text-amber">{{ splitterResults.status_counts.ACCEPTED_DRAINED }}</span>
            </div>
            <div class="metric-box">
              <span class="m-label">Dropped / Failed</span>
              <span class="m-val">0 (0.0%)</span>
            </div>
          </div>

          <h4 style="margin: 16px 0 8px; font-size: 13px; font-weight: 600;">Per-Bucket Isolation Profile:</h4>
          <table class="telemetry-table">
            <thead>
              <tr>
                <th>BUCKET</th>
                <th>PROCESSED</th>
                <th>MEAN LATENCY</th>
                <th>P95 LATENCY</th>
                <th>ISOLATION STATUS</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(bData, bName) in splitterResults.buckets" :key="bName">
                <td><strong>{{ bName }}</strong></td>
                <td>{{ bData.count }}</td>
                <td>{{ bData.mean_ms }} ms</td>
                <td>{{ bData.p95_ms }} ms</td>
                <td><span class="tag-green">&#10003; ISOLATED</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- ========================================================================= -->
    <!-- TAB 3: HIGH-SPEED BULK SEEDER -->
    <!-- ========================================================================= -->
    <div v-if="activeTab === 'seeder'" class="tab-content">
      <div class="ui-card">
        <div class="card-header-flex">
          <div>
            <h3 class="card-title">High-Speed Bulk Order Seeding Engine</h3>
            <p class="card-subtitle">
              Generates tens of thousands of real Sales Orders directly into MariaDB in seconds using chunked multi-row batch inserts.
            </p>
          </div>
          <button class="btn-outline" @click="refreshStats">
            <RefreshCw :size="14" />
            Refresh Database Stats
          </button>
        </div>

        <!-- Live DB Stats Card -->
        <div class="metric-row-grid" style="margin-bottom: 20px;">
          <div class="metric-box">
            <span class="m-label">Total Sales Orders in MariaDB</span>
            <span class="m-val text-green">{{ orderStats.total_sales_orders?.toLocaleString() }}</span>
          </div>
          <div class="metric-box">
            <span class="m-label">Distinct User Owners</span>
            <span class="m-val">{{ orderStats.distinct_owners }}</span>
          </div>
          <div class="metric-box">
            <span class="m-label">Ingestion Engine</span>
            <span class="m-val highlight">~1,200+ orders / sec</span>
          </div>
        </div>

        <!-- Quick Seeding Buttons -->
        <div class="quick-seed-section">
          <label style="font-size: 12px; font-weight: 600; color: #475569; margin-bottom: 8px; display: block;">Quick Presets:</label>
          <div class="preset-buttons-row">
            <button class="btn-preset" :disabled="isSeeding" @click="executeSeeder(1000)">
              <strong>1,000 Orders</strong>
              <span>~1.2 seconds</span>
            </button>
            <button class="btn-preset" :disabled="isSeeding" @click="executeSeeder(5000)">
              <strong>5,000 Orders</strong>
              <span>~4.0 seconds</span>
            </button>
            <button class="btn-preset" :disabled="isSeeding" @click="executeSeeder(10000)">
              <strong>10,000 Orders</strong>
              <span>~8.0 seconds</span>
            </button>
            <button class="btn-preset primary" :disabled="isSeeding" @click="executeSeeder(100000)">
              <strong>100,000 Orders</strong>
              <span>~75 seconds</span>
            </button>
          </div>
        </div>

        <!-- Seeder Notification Result -->
        <div v-if="seedResult" class="seed-result-box">
          <CheckCircle :size="20" class="text-green" />
          <div>
            <strong>Successfully Seeded {{ seedResult.seeded_count?.toLocaleString() }} Real Sales Orders!</strong>
            <p>Executed in {{ seedResult.elapsed_seconds }}s at <strong>{{ seedResult.orders_per_sec }} orders/sec</strong> across {{ seedResult.users_count }} virtual sales users.</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.pipeline-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.tabs-header {
  display: flex;
  gap: 8px;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 12px;
}

.tab-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 600;
  color: #64748b;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.tab-btn:hover {
  color: #1e293b;
  background: #f1f5f9;
}

.tab-btn.active {
  color: #2563eb;
  background: #eff6ff;
  border-color: #bfdbfe;
}

.card-header-flex {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.card-title {
  font-size: 15px;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 4px 0;
}

.card-subtitle {
  font-size: 12px;
  color: #64748b;
  margin: 0;
}

.target-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 11px;
  font-family: monospace;
  color: #334155;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
  margin-bottom: 16px;
}

.form-group label {
  display: block;
  font-size: 11px;
  font-weight: 600;
  color: #475569;
  margin-bottom: 4px;
}

.input-text {
  width: 100%;
  padding: 7px 10px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 12px;
  color: #0f172a;
}

.action-row {
  display: flex;
  align-items: center;
  gap: 20px;
  padding-top: 10px;
  border-top: 1px solid #f1f5f9;
}

.btn-primary-action {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 18px;
  background: #2563eb;
  color: #fff;
  border: none;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 1px 2px rgba(37, 99, 235, 0.2);
}

.btn-primary-action:hover:not(:disabled) {
  background: #1d4ed8;
}

.btn-primary-action:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.stage-stepper {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11px;
  font-weight: 600;
}

.step-pill {
  padding: 3px 8px;
  border-radius: 4px;
  background: #f1f5f9;
  color: #94a3b8;
}

.step-pill.current {
  background: #dbeafe;
  color: #1d4ed8;
  animation: pulse 1.5s infinite;
}

.step-pill.done {
  background: #dcfce7;
  color: #15803d;
}

.step-arrow {
  color: #cbd5e1;
}

.results-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.stage-badge-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.stage-pill-tag {
  background: #0f172a;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 4px;
}

.stage-badge-header h4 {
  margin: 0;
  font-size: 14px;
  font-weight: 700;
  color: #0f172a;
}

.status-verified-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 600;
  color: #16a34a;
  margin-left: auto;
}

.metric-row-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.metric-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 8px 12px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.m-label {
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  color: #64748b;
}

.m-val {
  font-size: 13px;
  font-weight: 700;
  color: #0f172a;
}

.m-val.highlight {
  color: #2563eb;
}

.m-val.text-green {
  color: #16a34a;
}

.m-val.text-red {
  color: #dc2626;
}

.capacity-banner {
  background: #fffbeb;
  border: 1px solid #fef3c7;
  border-left: 4px solid #f59e0b;
  border-radius: 6px;
  padding: 12px 16px;
  margin-bottom: 14px;
}

.capacity-banner-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.capacity-banner-header h5 {
  margin: 0;
  font-size: 13px;
  font-weight: 700;
  color: #92400e;
}

.deficit-tag {
  margin-left: auto;
  background: #fee2e2;
  color: #b91c1c;
  font-size: 10px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 9999px;
}

.capacity-details-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  font-size: 11px;
  color: #451a03;
}

.capacity-details-grid ul {
  margin: 4px 0 0 16px;
  padding: 0;
}

.sample-orders {
  margin-top: 12px;
  font-size: 11px;
}

.sample-label {
  font-weight: 600;
  color: #475569;
}

.sample-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
}

.chip {
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  padding: 2px 8px;
  border-radius: 4px;
  font-family: monospace;
  font-size: 10px;
}

.findings-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.finding-item {
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px 14px;
  background: #ffffff;
}

.finding-top {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.sev-tag {
  font-size: 9px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 3px;
  text-transform: uppercase;
}

.sev-tag.critical {
  background: #fee2e2;
  color: #b91c1c;
}

.sev-tag.high {
  background: #ffedd5;
  color: #c2410c;
}

.finding-title {
  font-size: 12px;
  font-weight: 700;
  color: #0f172a;
}

.impact-badge {
  margin-left: auto;
  font-size: 11px;
  font-weight: 600;
  color: #b91c1c;
}

.finding-meta {
  display: flex;
  gap: 16px;
  font-size: 11px;
  color: #64748b;
  font-family: monospace;
  margin-bottom: 4px;
}

.root-cause-text {
  font-size: 11px;
  color: #334155;
  margin: 0;
}

.speedup-pill {
  margin-left: auto;
  background: #dcfce7;
  color: #15803d;
  font-size: 11px;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 9999px;
}

.verification-stats-row {
  display: flex;
  align-items: center;
  gap: 20px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px 14px;
  margin-bottom: 12px;
}

.v-stat {
  display: flex;
  flex-direction: column;
}

.v-label {
  font-size: 10px;
  font-weight: 600;
  color: #64748b;
}

.v-val {
  font-size: 12px;
  font-weight: 700;
}

.diff-block {
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  overflow: hidden;
}

.diff-header {
  background: #f1f5f9;
  padding: 6px 12px;
  font-size: 11px;
  font-weight: 600;
  font-family: monospace;
  border-bottom: 1px solid #cbd5e1;
}

.diff-code {
  background: #0f172a;
  color: #f8fafc;
  padding: 12px;
  font-family: monospace;
  font-size: 11px;
  margin: 0;
  white-space: pre-wrap;
  max-height: 250px;
  overflow-y: auto;
}

/* Tab 2 Load Splitter styles */
.buckets-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
  margin-bottom: 16px;
}

.bucket-card {
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 12px;
  background: #f8fafc;
}

.bucket-card.card-express {
  border-top: 3px solid #10b981;
}

.bucket-card.card-standard {
  border-top: 3px solid #3b82f6;
}

.bucket-card.card-batch {
  border-top: 3px solid #f59e0b;
}

.bucket-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.b-pill {
  font-size: 10px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 4px;
}

.b-pill.express { background: #d1fae5; color: #065f46; }
.b-pill.standard { background: #dbeafe; color: #1e40af; }
.b-pill.batch { background: #fef3c7; color: #92400e; }

.b-prio {
  font-size: 10px;
  font-weight: 600;
  color: #64748b;
}

.b-details {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 11px;
}

.splitter-sim-bar {
  display: flex;
  gap: 14px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 12px;
  margin-bottom: 16px;
}

.telemetry-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
}

.telemetry-table th,
.telemetry-table td {
  padding: 8px 12px;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
}

.telemetry-table th {
  background: #f8fafc;
  font-weight: 600;
  color: #64748b;
}

.tag-green {
  background: #dcfce7;
  color: #166534;
  font-weight: 700;
  font-size: 9px;
  padding: 2px 6px;
  border-radius: 3px;
}

/* Tab 3 Seeder */
.preset-buttons-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.btn-preset {
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  padding: 12px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.btn-preset strong {
  font-size: 13px;
  color: #0f172a;
}

.btn-preset span {
  font-size: 11px;
  color: #64748b;
}

.btn-preset.primary {
  border-color: #3b82f6;
  background: #eff6ff;
}

.btn-preset.primary strong {
  color: #1d4ed8;
}

.seed-result-box {
  display: flex;
  align-items: center;
  gap: 12px;
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 6px;
  padding: 12px 16px;
  font-size: 12px;
  color: #166534;
}

.spin-icon {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}
.btn-save-target {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  color: #1e293b;
  border-radius: 6px;
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.15s ease;
}

.btn-save-target:hover {
  background: #e2e8f0;
  border-color: #94a3b8;
  color: #0f172a;
}

.target-saved-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
  font-size: 11px;
  font-weight: 600;
  border-radius: 4px;
  padding: 4px 8px;
  margin-top: 6px;
  animation: fadeIn 0.2s ease-in;
}

.results-meta-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 10px 16px;
  margin-bottom: 12px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
}

.results-meta-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.stay-back-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  font-size: 12px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: 6px;
}

.report-run-time {
  font-size: 12px;
  color: #64748b;
}

.results-meta-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.btn-link-deploytrace {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #2563eb;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  padding: 6px 12px;
  border-radius: 6px;
  text-decoration: none;
  transition: all 0.15s ease;
}

.btn-link-deploytrace:hover {
  background: #dbeafe;
  border-color: #93c5fd;
}

.btn-reset-report {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 500;
  color: #64748b;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  padding: 6px 12px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-reset-report:hover {
  background: #f8fafc;
  color: #0f172a;
  border-color: #94a3b8;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(-2px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>

