<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import {
  ChevronRight,
  ChevronDown,
  HelpCircle,
  Check
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

const siteDomain = ref('pp.localhost:8004')
const activeEnv = ref('Staging')
const frappeVersion = ref('ERPNext v15')
const isConnected = ref(true)

const runNumber = ref(24)
const runsCount = ref(24)
const plansCount = ref(3)
const sitesCount = ref(2)

const userName = ref('Kesav T.')
const userRole = ref('Tridots Tech')
const userInitials = computed(() => {
  const parts = userName.value.split(' ')
  if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase()
  return (userName.value.slice(0, 2) || 'PP').toUpperCase()
})

const pageBreadcrumb = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Connect site'
  if (p.startsWith('/prerequisites')) return 'Prepare test data'
  if (p.startsWith('/load-test')) return 'Configure load test'
  if (p.startsWith('/reports')) return 'Go-live report'
  return 'Connect site'
})

// Step completion tracking
const step1Done = ref(true)
const step2Done = ref(false)
const step3Done = ref(false)
const step4Done = ref(false)

function isStepCurrent(step) {
  if (step === 1) return route.path.startsWith('/connections')
  if (step === 2) return route.path.startsWith('/prerequisites')
  if (step === 3) return route.path.startsWith('/load-test')
  if (step === 4) return route.path.startsWith('/reports')
  return false
}

function stepClass(step) {
  if (isStepCurrent(step)) return 'current'
  if (step === 1 && step1Done.value) return 'done'
  if (step === 2 && step2Done.value) return 'done'
  if (step === 3 && step3Done.value) return 'done'
  if (step === 4 && step4Done.value) return 'done'
  return 'todo'
}

function isStepMarkDone(step) {
  if (isStepCurrent(step)) return false
  if (step === 1) return step1Done.value
  if (step === 2) return step2Done.value
  if (step === 3) return step3Done.value
  if (step === 4) return step4Done.value
  return false
}

onMounted(async () => {
  try {
    const conns = await api.listConnections()
    if (conns && conns.length) {
      sitesCount.value = conns.length
      const active = conns.find(c => c.connection_status === 'Connected') || conns[0]
      if (active) {
        siteDomain.value = (active.site_url || 'pp.localhost:8004').replace(/^https?:\/\//, '')
        activeEnv.value = active.environment_type || 'Staging'
        frappeVersion.value = active.detected_frappe_version ? `Frappe ${active.detected_frappe_version}` : 'ERPNext v15'
        isConnected.value = active.connection_status === 'Connected'
        step1Done.value = isConnected.value
      }
    }
    
    // Check prerequisites status
    try {
      const prereqs = await api.checkPrerequisites('Sales Order', 100)
      if (prereqs && prereqs.all_ready) {
        step2Done.value = true
      }
    } catch (_) {}

    // Check saved plans count
    try {
      const plans = await api.listLoadTestPlans()
      if (plans && Array.isArray(plans)) {
        plansCount.value = plans.length
      }
    } catch (_) {}

    // Check user info from Frappe boot
    if (window.boot && window.boot.user) {
      userName.value = window.boot.user.full_name || window.boot.user.name || 'Kesav T.'
    }
  } catch (e) {
    console.warn('App initialization error', e)
  }
})

function goToConnections() {
  router.push('/connections')
}
</script>

<template>
  <div class="app">
    <!-- App Sidebar: 248px -->
    <aside class="sidebar">
      <div class="brand">
        <div class="logo">
          <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <path d="M7 5v14l11-7z"/>
          </svg>
        </div>
        <span>PerfProof</span>
      </div>

      <button class="site-switch" @click="goToConnections" title="Switch active target site">
        <span class="dot" :class="isConnected ? 'dot-green' : 'dot-gray'"></span>
        <span class="site-text">
          <span class="mono">{{ siteDomain }}</span>
          <span class="site-env">{{ activeEnv }} · {{ frappeVersion }}</span>
        </span>
        <svg class="ic muted" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
          <path d="m7 15 5 5 5-5"/>
          <path d="m7 9 5-5 5 5"/>
        </svg>
      </button>

      <div class="nav-label">Go-live check · Run #{{ runNumber }}</div>
      <nav class="steps">
        <RouterLink to="/connections" class="step" :class="stepClass(1)">
          <span class="step-mark">
            <svg v-if="isStepMarkDone(1)" class="ic" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20 6 9 17l-5-5"/>
            </svg>
            <span v-else>1</span>
          </span>
          <span>Connect site</span>
        </RouterLink>

        <RouterLink to="/prerequisites" class="step" :class="stepClass(2)">
          <span class="step-mark">
            <svg v-if="isStepMarkDone(2)" class="ic" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20 6 9 17l-5-5"/>
            </svg>
            <span v-else>2</span>
          </span>
          <span>Prepare test data</span>
        </RouterLink>

        <RouterLink to="/load-test" class="step" :class="stepClass(3)">
          <span class="step-mark">
            <svg v-if="isStepMarkDone(3)" class="ic" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20 6 9 17l-5-5"/>
            </svg>
            <span v-else>3</span>
          </span>
          <span>Configure load test</span>
        </RouterLink>

        <RouterLink to="/reports" class="step" :class="stepClass(4)">
          <span class="step-mark">
            <svg v-if="isStepMarkDone(4)" class="ic" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20 6 9 17l-5-5"/>
            </svg>
            <span v-else>4</span>
          </span>
          <span>Go-live report</span>
        </RouterLink>
      </nav>

      <div class="nav-label">Workspace</div>
      <nav class="nav">
        <RouterLink to="/reports">
          <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="9"/>
            <path d="M12 7v5l3 2"/>
          </svg>
          <span>Test runs</span>
          <span class="count">{{ runsCount }}</span>
        </RouterLink>

        <RouterLink to="/load-test">
          <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/>
            <path d="M14 3v5h5"/>
          </svg>
          <span>Saved plans</span>
          <span class="count">{{ plansCount }}</span>
        </RouterLink>

        <RouterLink to="/connections">
          <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <rect x="3" y="4" width="18" height="7" rx="1.5"/>
            <rect x="3" y="13" width="18" height="7" rx="1.5"/>
            <path d="M7 7.5h.01M7 16.5h.01"/>
          </svg>
          <span>Sites</span>
          <span class="count">{{ sitesCount }}</span>
        </RouterLink>
      </nav>

      <div class="sidebar-foot">
        <nav class="nav">
          <RouterLink to="/connections">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/>
              <circle cx="15" cy="6" r="2"/>
              <circle cx="9" cy="12" r="2"/>
              <circle cx="17" cy="18" r="2"/>
            </svg>
            <span>Settings</span>
          </RouterLink>
          <a href="https://github.com/frappe/perfproof" target="_blank" rel="noopener">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M4 19.5V5a2 2 0 0 1 2-2h14v16H6.5A2.5 2.5 0 0 0 4 21.5"/>
              <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>
            </svg>
            <span>Documentation</span>
          </a>
        </nav>
        <div class="user">
          <div class="avatar">{{ userInitials }}</div>
          <div>
            <div class="u-name">{{ userName }}</div>
            <div class="u-role">{{ userRole }}</div>
          </div>
        </div>
      </div>
    </aside>

    <!-- Main Content Shell -->
    <div class="main">
      <!-- Top Bar: 52px, white, bottom border -->
      <header class="topbar">
        <div class="crumbs">
          <span v-if="route.path.startsWith('/reports')">Test runs</span>
          <span v-else>Go-live check</span>
          <span class="sep">/</span>
          <span>Run #{{ runNumber }}</span>
          <span class="sep">/</span>
          <span class="cur">{{ pageBreadcrumb }}</span>
        </div>
        <div class="top-actions">
          <span class="env-tag">
            <span class="dot" :class="isConnected ? 'dot-green' : 'dot-gray'"></span>
            Non-production
          </span>
          <button class="icon-btn" title="Help">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="9"/>
              <path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6"/>
              <path d="M12 17h.01"/>
            </svg>
          </button>
        </div>
      </header>

      <!-- Page View -->
      <div class="scroll">
        <RouterView />
      </div>
    </div>
  </div>
</template>
