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
  Zap
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

const navItems = [
  { name: 'Connections', path: '/connections', icon: Server },
  { name: 'Test Prerequisites', path: '/prerequisites', icon: CheckSquare },
  { name: 'Load Testing', path: '/load-test', icon: PlayCircle },
  { name: 'Readiness Report', path: '/reports', icon: FileText },
]

const currentTitle = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Connection & Source Setup Wizard'
  if (p.startsWith('/prerequisites')) return 'Test Prerequisites & Data Seeding'
  if (p.startsWith('/load-test')) return 'JMeter Load Test & Performance Cockpit'
  if (p.startsWith('/reports')) return 'Go-Live Readiness Report'
  return 'PerfProof AI'
})

const siteDomain = ref('Not Connected')
const activeEnv = ref('Local')
const isConnected = ref(false)
const appPills = ref([])

const currentSubtitle = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Configure & verify target ERPNext/Frappe instances and source code'
  if (p.startsWith('/prerequisites')) return 'Inspect system prerequisites, generate virtual test users, and seed master catalogs'
  if (p.startsWith('/load-test')) return 'Virtual Users, HTTP Request Samplers, Dynamic Correlation & Aggregate Reports'
  if (p.startsWith('/reports')) return 'Executive Go-Live Readiness Verdict & Benchmark Comparison'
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

function compareRuns() {
  router.push('/runs')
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
          <p>Go-Live Verification Platform</p>
        </div>
      </div>

      <!-- Stage Site Card -->
      <div class="stage-site-card">
        <div class="stage-label">ACTIVE TARGET</div>
        <div class="stage-domain">{{ siteDomain }}</div>
        <div v-if="appPills.length" class="stage-pills">
          <span v-for="app in appPills" :key="app" class="stage-pill mono">{{ app }}</span>
        </div>
      </div>

      <!-- Navigation Menu -->
      <ul class="nav-menu">
        <li v-for="item in navItems" :key="item.path" class="nav-item">
          <RouterLink
            :to="item.path"
            class="nav-link"
            :class="{ active: route.path === item.path || route.path.startsWith(item.path) }"
          >
            <div class="nav-link-content">
              <component :is="item.icon" :size="16" />
              <span>{{ item.name }}</span>
            </div>
            <span v-if="item.badge" class="nav-badge-red">{{ item.badge }}</span>
          </RouterLink>
        </li>
      </ul>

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
          <h2>{{ currentTitle }}</h2>
          <div class="navbar-subtitle">
            {{ currentSubtitle }}
          </div>
        </div>

        <div class="navbar-actions">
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
