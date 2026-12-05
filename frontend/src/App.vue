<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import { store, toggleThemeMode } from '@/store'
import HelpDrawer from '@/components/HelpDrawer.vue'
import ToastContainer from '@/components/ToastContainer.vue'
import {
  Activity,
  History,
  Bookmark,
  SlidersHorizontal,
  BookOpen,
  ChevronsUpDown,
  HelpCircle,
  Check,
  ShieldCheck,
  ShieldAlert,
  Menu,
  X,
  Sun,
  Moon,
  Wrench,
  Plus,
  Zap,
  ChevronRight
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

const siteDomain = ref('pp.localhost:8004')
const activeEnv = ref('Staging')
const frappeVersion = ref('Frappe v16')
const isConnected = ref(false)
const connections = ref([])
const siteMenuOpen = ref(false)
const siteSwitcherRef = ref(null)
const sidebarCollapsed = ref(false)

function closeSidebarOrDrawer() {
  if (typeof window !== 'undefined' && window.innerWidth <= 960) {
    store.mobileNavOpen = false
  } else {
    sidebarCollapsed.value = true
  }
}

function openSidebarOrDrawer() {
  if (typeof window !== 'undefined' && window.innerWidth <= 960) {
    store.mobileNavOpen = true
  } else {
    sidebarCollapsed.value = false
  }
}

const runNumber = ref('—')
const runsCount = ref(0)
const plansCount = ref(0)

const userName = ref('Administrator')
const userRole = ref('Workspace')
const userInitials = computed(() => {
  const parts = userName.value.trim().split(/\s+/)
  if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase()
  return (userName.value.slice(0, 2) || 'PP').toUpperCase()
})

const pageBreadcrumb = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Connect site'
  if (p.startsWith('/prerequisites')) return 'Prepare test data'
  if (p.startsWith('/load-test')) {
    if (route.query.tab === 'plans') return 'Saved plans'
    if (route.query.module === 'discovery') return 'API Catalogue'
    if (route.query.module === 'vabt') return 'VABT Suite'
    if (route.query.module === 'fleet') return 'Worker Fleet'
    if (route.query.module === 'slow_query') return 'Slow Query Explainer'
    return 'Configure load test'
  }
  if (p.startsWith('/reports')) return 'Go-live report'
  if (p.startsWith('/runs/')) return `Run ${route.params.name}`
  if (p.startsWith('/runs')) return 'Test runs'
  if (p.startsWith('/settings')) return 'Settings'
  return 'Connect site'
})

const isGoLiveFlow = computed(() => {
  const p = route.path
  if (p.startsWith('/connections') || p.startsWith('/prerequisites') || p.startsWith('/reports')) return true
  if (p.startsWith('/load-test') && !route.query.tab && !route.query.module) return true
  return false
})

// Step completion tracking
const step1Done = ref(false)
const step2Done = ref(false)
const step3Done = ref(false)
const step4Done = ref(false)

function isStepCurrent(step) {
  if (step === 1) return route.path.startsWith('/connections')
  if (step === 2) return route.path.startsWith('/prerequisites')
  if (step === 3) return route.path.startsWith('/load-test') && !route.query.tab && !route.query.module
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

function applyActiveConnection(conn) {
  if (!conn) return
  store.activeConnectionName = conn.name || conn.connection_name || ''
  siteDomain.value = (conn.site_url || 'pp.localhost:8004').replace(/^https?:\/\//, '').replace(/\/+$/, '')
  activeEnv.value = conn.environment_type || 'Staging'
  frappeVersion.value = conn.detected_frappe_version ? `Frappe ${conn.detected_frappe_version}` : 'Frappe'
  isConnected.value = conn.connection_status === 'Connected'
  step1Done.value = isConnected.value
}

function selectSiteFromSwitcher(conn) {
  applyActiveConnection(conn)
  siteMenuOpen.value = false
}

function goToManageSites() {
  siteMenuOpen.value = false
  router.push('/connections')
}

function handleOutsideClick(e) {
  if (siteMenuOpen.value && siteSwitcherRef.value && !siteSwitcherRef.value.contains(e.target)) {
    siteMenuOpen.value = false
  }
}

function handleGlobalKeydown(e) {
  if (e.key === 'Escape') {
    siteMenuOpen.value = false
    store.mobileNavOpen = false
  }
}

onMounted(async () => {
  window.addEventListener('click', handleOutsideClick)
  window.addEventListener('keydown', handleGlobalKeydown)

  try {
    const conns = await api.listConnections()
    if (conns && conns.length) {
      connections.value = conns
      store.connectionsList = conns
      const active =
        conns.find(c => c.name === store.activeConnectionName) ||
        conns.find(c => c.connection_status === 'Connected') ||
        conns[0]
      if (active) {
        applyActiveConnection(active)
      }
    }

    try {
      const prereqs = await api.checkPrerequisites('Sales Order', 100)
      if (prereqs && prereqs.all_ready) {
        step2Done.value = true
      }
    } catch (_) {}

    try {
      const runs = await api.listRuns()
      if (runs && Array.isArray(runs)) {
        runsCount.value = runs.length
        if (runs.length > 0 && runs[0].name) {
          runNumber.value = runs[0].name
          step3Done.value = true
          step4Done.value = true
        }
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
      userRole.value = window.boot.user.role_profile_name || 'System Manager'
    }
  } catch (e) {
    console.warn('App initialization error', e)
  }
})

onUnmounted(() => {
  window.removeEventListener('click', handleOutsideClick)
  window.removeEventListener('keydown', handleGlobalKeydown)
})

function openDocs() {
  const p = route.path
  if (p.startsWith('/prerequisites')) store.step = 2
  else if (p.startsWith('/load-test')) store.step = 3
  else if (p.startsWith('/reports')) store.step = 4
  else store.step = 1
  store.helpDrawerTab = 'step'
  store.helpDrawerOpen = true
  store.mobileNavOpen = false
}

function openGlossary() {
  store.helpDrawerTab = 'glossary'
  store.helpDrawerOpen = true
  store.mobileNavOpen = false
}

watch(
  () => route.fullPath,
  () => {
    const p = route.path
    if (p.startsWith('/prerequisites')) store.step = 2
    else if (p.startsWith('/load-test')) store.step = 3
    else if (p.startsWith('/reports')) store.step = 4
    else if (p.startsWith('/connections')) store.step = 1
    store.mobileNavOpen = false
  },
  { immediate: true }
)

const isProduction = computed(() => activeEnv.value === 'Production')
const isToolsRoute = computed(() => {
  return route.path.startsWith('/load-test') && Boolean(route.query.module)
})
const isSavedPlansRoute = computed(() => {
  return route.path.startsWith('/load-test') && route.query.tab === 'plans'
})
</script>

<template>
  <div class="app" :class="{ 'is-collapsed': sidebarCollapsed }">
    <!-- Mobile Sidebar Backdrop -->
    <div
      v-if="store.mobileNavOpen"
      class="sidebar-backdrop"
      @click="store.mobileNavOpen = false"
    ></div>

    <!-- App Sidebar -->
    <aside class="sidebar" :class="{ 'is-open': store.mobileNavOpen }" aria-label="Primary navigation">
      <div class="sidebar-top-row">
        <RouterLink to="/connections" class="brand">
          <div class="logo" aria-hidden="true">
            <Zap :size="15" />
          </div>
          <div class="brand-copy">
            <span class="brand-name">PerfProof</span>
            <span class="brand-sub">Go-Live Readiness</span>
          </div>
        </RouterLink>
        <button
          type="button"
          class="icon-btn mobile-close-btn"
          aria-label="Collapse sidebar"
          title="Collapse sidebar"
          @click="closeSidebarOrDrawer"
        >
          <X :size="16" />
        </button>
      </div>

      <!-- Interactive Site Switcher -->
      <div ref="siteSwitcherRef" class="site-switcher-wrap">
        <button
          type="button"
          class="site-switch"
          :aria-expanded="siteMenuOpen"
          title="Switch active target site"
          @click="siteMenuOpen = !siteMenuOpen"
        >
          <span
            class="dot"
            :class="isConnected ? (isProduction ? 'dot-red' : 'dot-green') : 'dot-gray'"
          ></span>
          <span class="site-text">
            <span class="mono">{{ siteDomain }}</span>
            <span class="site-env">{{ activeEnv }} · {{ frappeVersion }}</span>
          </span>
          <ChevronsUpDown :size="14" class="muted ic" />
        </button>

        <div v-if="siteMenuOpen" class="site-menu" role="menu">
          <div class="site-menu-label">Target sites</div>
          <button
            v-for="conn in connections"
            :key="conn.name"
            type="button"
            class="site-menu-item"
            :class="{ active: store.activeConnectionName === conn.name }"
            role="menuitem"
            @click="selectSiteFromSwitcher(conn)"
          >
            <span
              class="dot"
              :class="conn.connection_status === 'Connected' ? 'dot-green' : 'dot-gray'"
            ></span>
            <span class="site-menu-copy">
              <span class="site-menu-name">{{ conn.connection_name }}</span>
              <span class="mono site-menu-url">
                {{ (conn.site_url || '').replace(/^https?:\/\//, '') }}
              </span>
            </span>
            <Check v-if="store.activeConnectionName === conn.name" :size="14" class="site-menu-check" />
          </button>
          <div v-if="!connections.length" class="site-menu-empty">
            No saved sites yet.
          </div>
          <div class="site-menu-foot">
            <button type="button" class="site-menu-manage" @click="goToManageSites">
              <Plus :size="13" />
              <span>Manage or add sites</span>
            </button>
          </div>
        </div>
      </div>

      <!-- Go-Live Guided Flow -->
      <div class="nav-label">
        <span>Go-live workflow</span>
        <span v-if="runNumber !== '—'" class="nav-label-pill mono">{{ runNumber }}</span>
      </div>
      <nav class="steps" aria-label="Go-live steps">
        <RouterLink to="/connections" class="step" :class="stepClass(1)">
          <span class="step-mark">
            <Check v-if="isStepMarkDone(1)" :size="11" />
            <span v-else>1</span>
          </span>
          <span class="step-title">Connect site</span>
        </RouterLink>

        <RouterLink to="/prerequisites" class="step" :class="stepClass(2)">
          <span class="step-mark">
            <Check v-if="isStepMarkDone(2)" :size="11" />
            <span v-else>2</span>
          </span>
          <span class="step-title">Prepare test data</span>
        </RouterLink>

        <RouterLink to="/load-test" class="step" :class="stepClass(3)">
          <span class="step-mark">
            <Check v-if="isStepMarkDone(3)" :size="11" />
            <span v-else>3</span>
          </span>
          <span class="step-title">Configure load test</span>
        </RouterLink>

        <RouterLink to="/reports" class="step" :class="stepClass(4)">
          <span class="step-mark">
            <Check v-if="isStepMarkDone(4)" :size="11" />
            <span v-else>4</span>
          </span>
          <span class="step-title">Go-live report</span>
        </RouterLink>
      </nav>

      <!-- Workspace & Utilities -->
      <div class="nav-label">Workspace</div>
      <nav class="nav" aria-label="Workspace">
        <RouterLink to="/runs" :class="{ active: route.path.startsWith('/runs') }">
          <History :size="15" class="nav-icon" />
          <span>Test runs</span>
          <span class="count">{{ runsCount }}</span>
        </RouterLink>

        <RouterLink
          :to="{ path: '/load-test', query: { tab: 'plans' } }"
          :class="{ active: isSavedPlansRoute }"
        >
          <Bookmark :size="15" class="nav-icon" />
          <span>Saved plans</span>
          <span class="count">{{ plansCount }}</span>
        </RouterLink>

        <RouterLink
          :to="{ path: '/load-test', query: { module: 'discovery' } }"
          :class="{ active: isToolsRoute }"
        >
          <Wrench :size="15" class="nav-icon" />
          <span>API &amp; DB tools</span>
        </RouterLink>

        <RouterLink to="/settings" :class="{ active: route.path.startsWith('/settings') }">
          <SlidersHorizontal :size="15" class="nav-icon" />
          <span>Settings</span>
        </RouterLink>
      </nav>

      <!-- Footer -->
      <div class="sidebar-foot">
        <nav class="nav" aria-label="Resources">
          <button type="button" class="nav-btn" @click="openGlossary">
            <BookOpen :size="15" class="nav-icon" />
            <span>Glossary &amp; guide</span>
          </button>
          <button type="button" class="nav-btn" @click="toggleThemeMode">
            <Sun v-if="store.themeMode === 'dark'" :size="15" class="nav-icon" />
            <Moon v-else :size="15" class="nav-icon" />
            <span>{{ store.themeMode === 'dark' ? 'Light theme' : 'Dark theme' }}</span>
          </button>
        </nav>

        <div class="user">
          <div class="avatar" aria-hidden="true">{{ userInitials }}</div>
          <div class="user-copy">
            <div class="u-name">{{ userName }}</div>
            <div class="u-role">{{ userRole }}</div>
          </div>
        </div>
      </div>
    </aside>

    <!-- Main Content Shell -->
    <div class="main">
      <header class="topbar">
        <div class="topbar-left">
          <button
            type="button"
            class="icon-btn mobile-menu-btn"
            aria-label="Open navigation"
            title="Show sidebar"
            @click="openSidebarOrDrawer"
          >
            <Menu :size="18" />
          </button>

          <div class="crumbs">
            <span class="crumb-root">{{ isGoLiveFlow ? 'Go-live check' : 'Workspace' }}</span>
            <ChevronRight :size="13" class="sep" />
            <span v-if="runNumber !== '—' && isGoLiveFlow" class="crumb-run mono">{{ runNumber }}</span>
            <ChevronRight v-if="runNumber !== '—' && isGoLiveFlow" :size="13" class="sep" />
            <span class="cur">{{ pageBreadcrumb }}</span>
          </div>
        </div>

        <div class="top-actions">
          <span
            class="env-tag"
            :class="{ prod: isProduction }"
            :title="isProduction ? 'Production sites are blocked for safety' : 'Safe non-production environment'"
          >
            <ShieldAlert v-if="isProduction" :size="13" />
            <ShieldCheck v-else :size="13" />
            <span>{{ isProduction ? 'Production · Blocked' : `${activeEnv} · Safe` }}</span>
          </span>

          <button
            type="button"
            class="icon-btn"
            :title="store.themeMode === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'"
            @click="toggleThemeMode"
          >
            <Sun v-if="store.themeMode === 'dark'" :size="16" />
            <Moon v-else :size="16" />
          </button>

          <button
            type="button"
            class="btn btn-ghost btn-sm top-help-btn"
            title="Open step-by-step guide and glossary"
            @click="openDocs"
          >
            <HelpCircle :size="15" />
            <span>Help</span>
          </button>
        </div>
      </header>

      <div class="scroll">
        <RouterView />
      </div>
    </div>

    <HelpDrawer />
    <ToastContainer />
  </div>
</template>
