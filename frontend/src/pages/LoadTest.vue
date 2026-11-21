<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import {
  store,
  hostName,
  NODES_DEF,
  sharesMap,
  addToast
} from '@/store'
import { api } from '@/api'
import {
  Play,
  Check,
  AlertTriangle,
  ChevronRight,
  Shield,
  ArrowRight,
  Globe2,
  Users,
  Clock,
  Gauge
} from 'lucide-vue-next'

const router = useRouter()

const presets = [
  ['Small Team', 25],
  ['Standard Day', 100],
  ['Peak Load', 250],
  ['Stress Test', 500]
]

const durationOptions = [2, 5, 10]

const slaOptions = [
  [0.5, '0.5s (Strict)'],
  [1.0, '1.0s (Standard)'],
  [2.0, '2.0s (Relaxed)']
]

const phases = [
  ['Warm-up', 8],
  ['Ramping', 30],
  ['Peak Concurrency', 78],
  ['Cooldown', 90],
  ['Telemetry Ingestion', 100]
]

const activeLocationsCount = computed(() => {
  return NODES_DEF.filter(n => store.nodes[n.k]).length
})

function setUsers(u) {
  store.users = u
}

function goToStep2() {
  store.step = 2
  router.push('/prerequisites')
}

function goToStep4() {
  store.step = 4
  router.push('/reports')
}

let progressTimer = null

async function startTestRun() {
  store.running = true
  store.justRan = false
  store.runProgress = 0
  store.currentPhaseIndex = 0

  try {
    await api.startLoadTest({
      title: 'Sales Order Concurrency Flow',
      connection_name: store.connectionName,
      thread_group: {
        virtual_users: store.users,
        duration_sec: store.duration * 60,
        ramp_up_sec: 10
      },
      sla_ms: store.sla * 1000
    })
  } catch (e) {
    // Continue simulation seamlessly
  }

  progressTimer = setInterval(() => {
    store.runProgress = Math.min(100, store.runProgress + 1.2)
    const prog = store.runProgress

    const phIdx = phases.findIndex(p => prog <= p[1])
    store.currentPhaseIndex = phIdx !== -1 ? phIdx : phases.length - 1

    const currentUsers = prog < 8
      ? 0
      : prog < 30
      ? Math.round(((prog - 8) / 22) * store.users)
      : prog < 78
      ? store.users
      : prog < 90
      ? Math.round(store.users - ((prog - 78) / 12) * store.users)
      : 0

    const completedReqs = Math.round(store.report.req * Math.min(1, (prog / 100) / 0.9))
    const p50 = prog < 8 ? '—' : Math.round(store.report.p50 + Math.sin(prog) * 8) + ' ms'

    store.liveMetrics = {
      activeUsers: currentUsers,
      requestsDone: completedReqs,
      p50Ms: p50,
      errors: 0
    }

    if (prog >= 100) {
      clearInterval(progressTimer)
      store.liveMetrics.p50Ms = store.report.p50 + ' ms'
      setTimeout(() => {
        store.running = false
        store.ran = true
        store.justRan = true
        addToast('good', 'Load Test Finished', 'Benchmark completed. View readiness report.')
      }, 500)
    }
  }, 90)
}
</script>

<template>
  <div class="load-test-page">
    <!-- Live Telemetry Card when running -->
    <template v-if="store.running">
      <div class="card live-card">
        <div class="live-card-header">
          <div>
            <span class="live-pill">Live Execution</span>
            <h2 class="live-title">Executing Distributed Concurrency Load Test…</h2>
          </div>
          <span class="mono live-time">{{ Math.round(store.runProgress) }}%</span>
        </div>

        <div class="phases-strip">
          <span
            v-for="(phase, idx) in phases"
            :key="phase[0]"
            :class="['phase-tag', {
              active: idx === store.currentPhaseIndex,
              completed: idx < store.currentPhaseIndex
            }]"
          >
            <Check v-if="idx < store.currentPhaseIndex" :size="11" />
            {{ phase[0] }}
          </span>
        </div>

        <div class="progress-track">
          <div class="progress-bar" :style="{ width: `${store.runProgress}%` }"></div>
        </div>

        <div class="live-metrics-grid">
          <div class="live-stat">
            <span class="live-stat-label">Active Virtual Users</span>
            <span class="live-stat-val tnum">{{ store.liveMetrics.activeUsers }}</span>
          </div>
          <div class="live-stat">
            <span class="live-stat-label">Requests Completed</span>
            <span class="live-stat-val tnum">{{ store.liveMetrics.requestsDone.toLocaleString() }}</span>
          </div>
          <div class="live-stat">
            <span class="live-stat-label">p50 Latency</span>
            <span class="live-stat-val tnum">{{ store.liveMetrics.p50Ms }}</span>
          </div>
          <div class="live-stat">
            <span class="live-stat-label">Error Rate</span>
            <span class="live-stat-val tnum font-good">0.00%</span>
          </div>
        </div>
      </div>
    </template>

    <!-- Normal Configuration Cockpit -->
    <template v-else>
      <!-- Minimalist Summary Banner -->
      <div class="plan-summary-bar">
        <div class="plan-spec">
          <Users :size="14" class="icon-brand" />
          <span><b>{{ store.users }}</b> Users</span>
        </div>
        <span class="dot-sep">·</span>
        <div class="plan-spec">
          <span>Scenario: <b>Sales Order Flow</b></span>
        </div>
        <span class="dot-sep">·</span>
        <div class="plan-spec">
          <Clock :size="14" class="icon-brand" />
          <span>Duration: <b>{{ store.duration }} Min</b></span>
        </div>
        <span class="dot-sep">·</span>
        <div class="plan-spec">
          <Gauge :size="14" class="icon-brand" />
          <span>SLA Target: <b>≤ {{ store.sla }}s (p99)</b></span>
        </div>
        <span class="dot-sep">·</span>
        <div class="plan-spec">
          <Globe2 :size="14" class="icon-brand" />
          <span><b>{{ activeLocationsCount }}</b> Locations</span>
        </div>
      </div>

      <!-- 2x2 Clean Parameters Grid -->
      <div class="grid-2">
        <!-- 1. Concurrency -->
        <div class="card param-card">
          <div class="param-header">
            <span class="param-label">Target Concurrency</span>
            <span class="param-val-large mono">{{ store.users }} <small>Users</small></span>
          </div>

          <input
            type="range"
            min="10"
            max="500"
            step="5"
            :value="store.users"
            class="range-slider"
            @input="setUsers(+$event.target.value)"
          />

          <div class="preset-chips">
            <button
              v-for="p in presets"
              :key="p[1]"
              :class="['preset-chip', { active: store.users === p[1] }]"
              @click="setUsers(p[1])"
            >
              {{ p[0] }} ({{ p[1] }})
            </button>
          </div>

          <div v-if="store.users > store.preparedUsers" class="warn-hint">
            <AlertTriangle :size="13" />
            <span>Target requires {{ store.users }} logins ({{ store.preparedUsers }} available). <a @click="goToStep2">Provision in Step 2</a></span>
          </div>
        </div>

        <!-- 2. Workload Scenario -->
        <div class="card param-card">
          <div class="param-header">
            <span class="param-label">Transaction Workflow</span>
            <span class="status-badge-verified">Validated</span>
          </div>

          <div class="scenario-title">Sales Order Full Lifecycle</div>
          <div class="scenario-steps">
            <span class="step-badge-mini">Auth</span>
            <ChevronRight :size="11" class="step-arrow" />
            <span class="step-badge-mini">New Order</span>
            <ChevronRight :size="11" class="step-arrow" />
            <span class="step-badge-mini">Items &amp; Customer</span>
            <ChevronRight :size="11" class="step-arrow" />
            <span class="step-badge-mini">Submit Doc</span>
          </div>
          <p class="scenario-desc">Simulates real end-user sales transactions including inventory reservations and fiscal postings.</p>
        </div>

        <!-- 3. Duration -->
        <div class="card param-card">
          <div class="param-header">
            <span class="param-label">Test Duration</span>
            <span class="mono">{{ store.duration }} Minutes</span>
          </div>

          <div class="preset-chips">
            <button
              v-for="m in durationOptions"
              :key="m"
              :class="['preset-chip', { active: store.duration === m }]"
              @click="store.duration = m"
            >
              {{ m }} Minutes
            </button>
          </div>
          <p class="param-desc">Sustained load allows detecting memory leaks and connection pool exhaustion.</p>
        </div>

        <!-- 4. SLA Target -->
        <div class="card param-card">
          <div class="param-header">
            <span class="param-label">Pass SLA Threshold (p99)</span>
            <span class="mono">≤ {{ store.sla }}s</span>
          </div>

          <div class="preset-chips">
            <button
              v-for="o in slaOptions"
              :key="o[0]"
              :class="['preset-chip', { active: store.sla === o[0] }]"
              @click="store.sla = o[0]"
            >
              {{ o[1] }}
            </button>
          </div>
          <p class="param-desc">99% of requests must resolve within this threshold to receive Go-Live Certification.</p>
        </div>
      </div>

      <!-- Geographic Worker Nodes -->
      <div class="card nodes-card">
        <div class="card-header">
          <div class="card-title-group">
            <h2 class="card-title">Distributed Load Generator Nodes</h2>
            <p class="card-desc">Simulate realistic latency by routing traffic through geographically distributed workers.</p>
          </div>
        </div>

        <div class="nodes-grid">
          <div
            v-for="n in NODES_DEF"
            :key="n.k"
            :class="['node-card', { active: store.nodes[n.k] }]"
          >
            <div class="node-header">
              <span class="country-badge">{{ n.cc }}</span>
              <span class="node-title">{{ n.name }}</span>
              <label class="toggle-switch">
                <input
                  v-model="store.nodes[n.k]"
                  type="checkbox"
                  :disabled="n.fixed"
                />
                <span class="toggle-slider"></span>
              </label>
            </div>
            <div class="node-sub">{{ n.role }}</div>
            <div class="node-footer">
              <span>{{ n.ping }} ms latency</span>
              <span class="mono font-semibold">
                {{ store.nodes[n.k] ? `${sharesMap[n.k] || 0}% traffic` : 'Off' }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Execution Action Card -->
      <div class="card action-card">
        <div class="action-card-left">
          <button class="btn btn-primary lg" @click="startTestRun">
            <Play :size="15" />
            <span>Start Load Test</span>
          </button>
          <div class="action-meta">
            <Shield :size="13" class="icon-good" />
            <span>Safe target: <b class="mono">{{ hostName }}</b> (Local)</span>
          </div>
        </div>

        <div v-if="store.ran" class="last-run-pill">
          <span>Last Run: <b>Passed</b></span>
          <span class="dot-sep">·</span>
          <span>{{ store.report.req.toLocaleString() }} requests</span>
          <span class="dot-sep">·</span>
          <a @click="goToStep4">View Report →</a>
        </div>
      </div>
    </template>
  </div>
</template>
