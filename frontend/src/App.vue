<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import {
  themeState,
  ACCENTS,
  initTheme,
  toggleThemeMode,
  setThemeAccent
} from '@/theme'
import {
  Server,
  FileText,
  PlayCircle,
  CheckSquare,
  Sun,
  Moon,
  ShieldCheck,
  CheckCircle2,
  HelpCircle,
  BookOpen
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

const navItems = [
  {
    step: '1',
    name: '1. Connect your site',
    subtitle: 'Tell PerfProof which site to test',
    path: '/connections',
    icon: Server,
    badge: 'Connected'
  },
  {
    step: '2',
    name: '2. Prepare test data',
    subtitle: 'Test logins, customers & items',
    path: '/prerequisites',
    icon: CheckSquare,
    badge: 'All set'
  },
  {
    step: '3',
    name: '3. Run the load test',
    subtitle: 'Simulate many people at once',
    path: '/load-test',
    icon: PlayCircle,
    badge: 'Last run passed'
  },
  {
    step: '4',
    name: '4. Go-live report',
    subtitle: 'Are you ready? What to fix?',
    path: '/reports',
    icon: FileText,
    badge: 'Ready for go-live'
  },
]

const currentStep = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'STEP 1 OF 4'
  if (p.startsWith('/prerequisites')) return 'STEP 2 OF 4'
  if (p.startsWith('/load-test')) return 'STEP 3 OF 4'
  if (p.startsWith('/reports')) return 'STEP 4 OF 4'
  return 'STEP 1 OF 4'
})

const currentTitle = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Connect your site'
  if (p.startsWith('/prerequisites')) return 'Prepare test data'
  if (p.startsWith('/load-test')) return 'Run the load test'
  if (p.startsWith('/reports')) return 'Go-live report'
  return 'PerfProof AI'
})

const siteDomain = ref('pp.localhost:8004')
const activeEnv = ref('Local')
const isConnected = ref(true)
const appPills = ref(['frappe', 'erpnext', 'perfproof'])

const currentSubtitle = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Tell PerfProof which ERPNext site to test and how to sign in.'
  if (p.startsWith('/prerequisites')) return 'Inspect system prerequisites, generate virtual test users, and seed master catalogs.'
  if (p.startsWith('/load-test')) return 'Simulate many people at once with JMeter virtual users & distributed worker fleet.'
  if (p.startsWith('/reports')) return 'Executive go-live readiness verdict, SLA benchmarks & MariaDB slow query explainer.'
  return `Target: ${siteDomain.value} · Environment: ${activeEnv.value}`
})

onMounted(async () => {
  initTheme()
  try {
    const conns = await api.listConnections()
    if (conns && conns.length) {
      const active = conns.find(c => c.connection_status === 'Connected') || conns[0]
      if (active) {
        siteDomain.value = (active.site_url || '').replace(/^https?:\/\//, '')
        activeEnv.value = active.environment_type || 'Local'
        isConnected.value = active.connection_status === 'Connected'
        if (active.detected_apps) {
          try {
            const raw = typeof active.detected_apps === 'string' ? JSON.parse(active.detected_apps) : active.detected_apps
            // Exclude slowlab from detected apps
            appPills.value = raw.filter(a => a !== 'slowlab')
          } catch (e) {}
        }
      }
    } else {
      const cfg = await api.getTargetConfig()
      if (cfg && cfg.target_url) {
        siteDomain.value = cfg.target_url.replace(/^https?:\/\//, '').split('/')[0]
      }
    }
  } catch (e) {
    // Keep default
  }
})

function triggerNewLoadTest() {
  router.push('/load-test')
}
</script>

<template>
  <div class="layout-container">
    <!-- Sidebar -->
    <aside class="app-sidebar">
      <!-- Brand Section -->
      <div class="brand-section">
        <div class="brand-avatar">
          <!-- Sleek Geometric Vector SVG Logomark -->
          <svg class="brand-svg" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect width="32" height="32" rx="8" class="brand-svg-bg" />
            <path d="M16 6L24.6603 11V21L16 26L7.33975 21V11L16 6Z" stroke="white" stroke-width="1.8" stroke-linejoin="round"/>
            <path d="M16 10L21 13V19L16 22L11 19V13L16 10Z" fill="white" fill-opacity="0.25"/>
            <circle cx="16" cy="16" r="3" fill="white"/>
          </svg>
        </div>
        <div class="brand-text">
          <div class="brand-title-wrap">
            <h1>PerfProof</h1>
            <span class="ai-pill">AI</span>
          </div>
          <p>Go-live readiness for Frappe</p>
        </div>
      </div>

      <!-- Stage Site Card -->
      <div class="stage-site-card">
        <div class="stage-label">TESTING THIS SITE</div>
        <div class="stage-domain">{{ siteDomain }}</div>
        <div class="stage-safe-pill">
          <span class="safe-dot"></span>
          <span>Local - safe to test</span>
          <span class="safe-help-q" title="Production sites are blocked to prevent accidental load generation">?</span>
        </div>
      </div>

      <!-- Checklist Section Header -->
      <div class="checklist-header">
        <span class="ch-title">YOUR GO-LIVE CHECK</span>
        <span class="ch-badge">4 of 4 done</span>
      </div>

      <!-- Stepped Navigation Menu -->
      <ul class="step-nav-menu">
        <li v-for="item in navItems" :key="item.path" class="step-nav-item">
          <RouterLink
            :to="item.path"
            class="step-nav-link"
            :class="{ active: route.path === item.path || route.path.startsWith(item.path) }"
          >
            <div class="step-icon-col">
              <div class="step-check-circle">
                <CheckCircle2 :size="14" class="step-check-icon" />
              </div>
            </div>
            <div class="step-text-col">
              <div class="step-name">{{ item.name }}</div>
              <div class="step-desc">{{ item.subtitle }}</div>
              <div class="step-badge-wrap">
                <span class="step-status-chip">{{ item.badge }}</span>
              </div>
            </div>
          </RouterLink>
        </li>
      </ul>

      <!-- Sidebar Help Links -->
      <div class="sidebar-help-links">
        <a href="#help" class="sb-help-link" @click.prevent>
          <HelpCircle :size="13" />
          <span>Help with this step</span>
        </a>
        <a href="#glossary" class="sb-help-link" @click.prevent>
          <BookOpen :size="13" />
          <span>What do these words mean?</span>
        </a>
      </div>

      <!-- Sidebar Disclaimer Footer -->
      <div class="sidebar-disclaimer">
        <div class="sidebar-foot-meta">
          <ShieldCheck :size="13" class="text-emerald" />
          <span>Enterprise v1.0 · Non-production safe</span>
        </div>
      </div>
    </aside>

    <!-- Main Content Wrapper -->
    <div class="main-wrapper">
      <!-- Persistent Top Navbar -->
      <header class="top-navbar">
        <div class="navbar-title">
          <div class="step-kicker">{{ currentStep }}</div>
          <h2>{{ currentTitle }}</h2>
          <div class="navbar-subtitle">
            {{ currentSubtitle }}
          </div>
        </div>

        <div class="navbar-actions">
          <!-- Explain Page Button -->
          <button class="btn-explain-page" title="View architectural details and recommendations for this step">
            <HelpCircle :size="14" />
            <span>Explain this page</span>
          </button>

          <div class="navbar-v-sep"></div>

          <!-- Theme & Accent Variant Switcher -->
          <div class="theme-variants-widget">
            <!-- 4 Color Accent Dots -->
            <div class="theme-dots" title="Theme Color Variant">
              <button
                v-for="acc in ACCENTS"
                :key="acc.id"
                :class="['theme-dot', `dot-${acc.id}`, { active: themeState.accent === acc.id }]"
                :title="acc.name"
                @click="setThemeAccent(acc.id)"
              ></button>
            </div>

            <div class="theme-v-sep"></div>

            <!-- Mode Switcher (Sun / Moon) -->
            <button
              class="theme-mode-toggle"
              :title="themeState.mode === 'dark' ? 'Switch to Studio Light' : 'Switch to Midnight Dark'"
              @click="toggleThemeMode"
            >
              <Sun v-if="themeState.mode === 'dark'" :size="15" />
              <Moon v-else :size="15" />
            </button>
          </div>

          <!-- Connection Health Status -->
          <span v-if="isConnected" class="btn-health">
            <span class="health-dot"></span>
            Connected · {{ activeEnv }}
          </span>
          <span v-else class="btn-health-offline">
            <span class="health-dot-offline"></span>
            Not Connected
          </span>

          <button class="btn-blue" @click="triggerNewLoadTest">
            Launch Load Test
          </button>
        </div>
      </header>

      <!-- Dynamic Page Body -->
      <main class="page-body">
        <RouterView />
      </main>
    </div>
  </div>
</template>
