<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import {
  ChevronRight,
  ChevronDown,
  HelpCircle,
  Check,
  Search,
  Bell,
  ExternalLink,
  ShieldAlert,
  Server,
  Layers,
  PlayCircle,
  FileText,
  Sliders,
  Settings as SettingsIcon,
  BookOpen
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

const userName = ref('Administrator')
const userRole = ref('System Manager')
const userInitials = computed(() => {
  const parts = userName.value.split(' ')
  if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase()
  return (userName.value.slice(0, 2) || 'AD').toUpperCase()
})

const pageBreadcrumb = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Connect site'
  if (p.startsWith('/prerequisites')) return 'Prepare test data'
  if (p.startsWith('/load-test')) return 'Configure load test'
  if (p.startsWith('/reports')) return 'Go-live report'
  if (p.startsWith('/settings')) return 'Settings'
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

    try {
      const prereqs = await api.checkPrerequisites('Sales Order', 100)
      if (prereqs && prereqs.all_ready) {
        step2Done.value = true
      }
    } catch (_) {}

    try {
      const plans = await api.listLoadTestPlans()
      if (plans && Array.isArray(plans)) {
        plansCount.value = plans.length
      }
    } catch (_) {}

    if (window.boot && window.boot.user) {
      userName.value = window.boot.user.full_name || window.boot.user.name || 'Administrator'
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
  <div class="frappe-app">
    <!-- Frappe Standard Desk Topbar (Navbar: 48px) -->
    <header class="frappe-navbar">
      <div class="navbar-left">
        <!-- Frappe Logo / Brand -->
        <a href="/app" class="navbar-brand-logo" title="Back to Frappe Desk">
          <svg class="frappe-logo-icon" width="22" height="22" viewBox="0 0 24 24" fill="none">
            <rect width="24" height="24" rx="5" fill="#171717"/>
            <path d="M7 6h10v3.2H10.4v2.6h5.4v3.2h-5.4V18H7V6z" fill="#FFFFFF"/>
          </svg>
        </a>

        <!-- Workspace Title / Breadcrumb dropdown -->
        <div class="navbar-app-title">
          <span class="desk-breadcrumb">Desk</span>
          <span class="desk-breadcrumb-sep">/</span>
          <span class="app-current">PerfProof</span>
          <ChevronDown class="ic-xs text-muted" />
        </div>

        <!-- Frappe Awesomebar (Global Search) -->
        <div class="navbar-search">
          <Search class="search-icon" />
          <input
            type="text"
            class="search-input"
            placeholder="Search or type a command (Ctrl + G)"
            readonly
          />
          <span class="search-kbd">Ctrl + G</span>
        </div>
      </div>

      <div class="navbar-right">
        <!-- Switch to Desk Button -->
        <a href="/app" class="btn btn-default btn-xs desk-switch-btn" title="Open Frappe Desk (/app)">
          <ExternalLink class="ic-xs" />
          <span>Desk</span>
        </a>

        <!-- Environment Indicator Pill -->
        <span class="indicator-pill green" title="Production safeguarded">
          <span class="indicator-dot"></span>
          <span>Non-production</span>
        </span>

        <!-- Notification Bell -->
        <button class="navbar-icon-btn" title="Notifications">
          <Bell class="ic-sm" />
        </button>

        <!-- Help Icon -->
        <button class="navbar-icon-btn" title="Documentation & Help">
          <HelpCircle class="ic-sm" />
        </button>

        <div class="navbar-divider"></div>

        <!-- User Avatar & Dropdown -->
        <div class="user-avatar-badge" :title="userName">
          <span class="avatar-initials">{{ userInitials }}</span>
          <span class="avatar-name">{{ userName }}</span>
        </div>
      </div>
    </header>

    <!-- Frappe Standard Layout (Sidebar + Main) -->
    <div class="frappe-layout">
      <!-- Frappe Standard Desk Sidebar: 220px -->
      <aside class="frappe-sidebar">
        <!-- Target Site Profile Card -->
        <div class="target-site-card" @click="goToConnections" title="Switch active target site">
          <div class="site-header-row">
            <span class="indicator-dot" :class="isConnected ? 'bg-green' : 'bg-gray'"></span>
            <span class="site-url mono">{{ siteDomain }}</span>
          </div>
          <div class="site-sub-row">
            <span>{{ activeEnv }}</span>
            <span>·</span>
            <span>{{ frappeVersion }}</span>
          </div>
        </div>

        <!-- Section: Go-live Steps -->
        <div class="sidebar-section-title">GO-LIVE STEPS</div>
        <nav class="sidebar-nav">
          <RouterLink to="/connections" class="sidebar-nav-item" :class="stepClass(1)">
            <span class="step-num">
              <Check v-if="isStepMarkDone(1)" class="ic-xs" />
              <span v-else>1</span>
            </span>
            <span class="nav-text">Connect site</span>
          </RouterLink>

          <RouterLink to="/prerequisites" class="sidebar-nav-item" :class="stepClass(2)">
            <span class="step-num">
              <Check v-if="isStepMarkDone(2)" class="ic-xs" />
              <span v-else>2</span>
            </span>
            <span class="nav-text">Prepare test data</span>
          </RouterLink>

          <RouterLink to="/load-test" class="sidebar-nav-item" :class="stepClass(3)">
            <span class="step-num">
              <Check v-if="isStepMarkDone(3)" class="ic-xs" />
              <span v-else>3</span>
            </span>
            <span class="nav-text">Configure load test</span>
          </RouterLink>

          <RouterLink to="/reports" class="sidebar-nav-item" :class="stepClass(4)">
            <span class="step-num">
              <Check v-if="isStepMarkDone(4)" class="ic-xs" />
              <span v-else>4</span>
            </span>
            <span class="nav-text">Go-live report</span>
          </RouterLink>
        </nav>

        <!-- Section: Workspace -->
        <div class="sidebar-section-title">WORKSPACE</div>
        <nav class="sidebar-nav">
          <RouterLink to="/reports" class="sidebar-nav-item">
            <FileText class="ic-sm" />
            <span class="nav-text">Test runs</span>
            <span class="nav-badge">{{ runsCount }}</span>
          </RouterLink>

          <RouterLink to="/load-test" class="sidebar-nav-item">
            <Sliders class="ic-sm" />
            <span class="nav-text">Saved plans</span>
            <span class="nav-badge">{{ plansCount }}</span>
          </RouterLink>

          <RouterLink to="/connections" class="sidebar-nav-item">
            <Server class="ic-sm" />
            <span class="nav-text">Sites</span>
            <span class="nav-badge">{{ sitesCount }}</span>
          </RouterLink>

          <RouterLink to="/settings" class="sidebar-nav-item">
            <SettingsIcon class="ic-sm" />
            <span class="nav-text">Settings</span>
          </RouterLink>
        </nav>

        <!-- Sidebar Footer -->
        <div class="sidebar-bottom">
          <a
            href="https://github.com/frappe/perfproof"
            target="_blank"
            rel="noopener"
            class="sidebar-nav-item foot-link"
          >
            <BookOpen class="ic-sm" />
            <span class="nav-text">Documentation</span>
          </a>
        </div>
      </aside>

      <!-- Main Content Area -->
      <main class="frappe-main">
        <RouterView />
      </main>
    </div>
  </div>
</template>
