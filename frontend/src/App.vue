<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import {
  Server,
  Database,
  Activity,
  FileCheck2,
  History,
  Bookmark,
  Globe,
  SlidersHorizontal,
  BookOpen,
  ChevronDown,
  HelpCircle,
  Check,
  ExternalLink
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
        <ChevronDown :size="14" class="muted" />
      </button>

      <div class="nav-label">Go-live check · Run #{{ runNumber }}</div>
      <nav class="steps">
        <RouterLink to="/connections" class="step" :class="stepClass(1)">
          <Server :size="16" class="step-icon" />
          <span class="step-title">Connect site</span>
          <span class="step-status">
            <span v-if="isStepMarkDone(1)" class="badge-done" title="Completed">
              <Check :size="11" />
            </span>
            <span v-else-if="isStepCurrent(1)" class="badge-cur">1</span>
            <span v-else class="badge-num">1</span>
          </span>
        </RouterLink>

        <RouterLink to="/prerequisites" class="step" :class="stepClass(2)">
          <Database :size="16" class="step-icon" />
          <span class="step-title">Prepare test data</span>
          <span class="step-status">
            <span v-if="isStepMarkDone(2)" class="badge-done" title="Completed">
              <Check :size="11" />
            </span>
            <span v-else-if="isStepCurrent(2)" class="badge-cur">2</span>
            <span v-else class="badge-num">2</span>
          </span>
        </RouterLink>

        <RouterLink to="/load-test" class="step" :class="stepClass(3)">
          <Activity :size="16" class="step-icon" />
          <span class="step-title">Configure load test</span>
          <span class="step-status">
            <span v-if="isStepMarkDone(3)" class="badge-done" title="Completed">
              <Check :size="11" />
            </span>
            <span v-else-if="isStepCurrent(3)" class="badge-cur">3</span>
            <span v-else class="badge-num">3</span>
          </span>
        </RouterLink>

        <RouterLink to="/reports" class="step" :class="stepClass(4)">
          <FileCheck2 :size="16" class="step-icon" />
          <span class="step-title">Go-live report</span>
          <span class="step-status">
            <span v-if="isStepMarkDone(4)" class="badge-done" title="Completed">
              <Check :size="11" />
            </span>
            <span v-else-if="isStepCurrent(4)" class="badge-cur">4</span>
            <span v-else class="badge-num">4</span>
          </span>
        </RouterLink>
      </nav>

      <div class="nav-label">Workspace</div>
      <nav class="nav">
        <RouterLink to="/reports" :class="{ active: route.path === '/reports' }">
          <History :size="16" class="nav-icon" />
          <span>Test runs</span>
          <span class="count">{{ runsCount }}</span>
        </RouterLink>

        <RouterLink to="/load-test" :class="{ active: route.path === '/load-test' }">
          <Bookmark :size="16" class="nav-icon" />
          <span>Saved plans</span>
          <span class="count">{{ plansCount }}</span>
        </RouterLink>

        <RouterLink to="/connections" :class="{ active: route.path === '/connections' }">
          <Globe :size="16" class="nav-icon" />
          <span>Sites</span>
          <span class="count">{{ sitesCount }}</span>
        </RouterLink>
      </nav>

      <div class="sidebar-foot">
        <nav class="nav">
          <RouterLink to="/connections">
            <SlidersHorizontal :size="16" class="nav-icon" />
            <span>Settings</span>
          </RouterLink>
          <a href="https://github.com/frappe/perfproof" target="_blank" rel="noopener">
            <BookOpen :size="16" class="nav-icon" />
            <span>Documentation</span>
            <ExternalLink :size="12" class="muted" style="margin-left: auto;" />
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
          <button class="icon-btn" title="Documentation & Help">
            <HelpCircle :size="16" />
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
