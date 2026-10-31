<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import {
  Server,
  LayoutGrid,
  Search,
  FileText,
  Zap,
  PlayCircle,
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

const navItems = [
  { name: 'Connections', path: '/connections', icon: Server },
  { name: 'Load Testing', path: '/load-test', icon: PlayCircle },
  { name: 'Overview', path: '/overview', icon: LayoutGrid },
  { name: 'Pipeline & Splitter', path: '/pipeline', icon: Zap },
  { name: 'Scanner & Risk Map', path: '/scanner', icon: Search },
  { name: 'Readiness Report', path: '/reports', icon: FileText },
]

const currentTitle = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Connection & Source Setup Wizard'
  if (p.startsWith('/load-test')) return 'JMeter Load Test & Performance Cockpit'
  if (p.startsWith('/pipeline')) return 'Autonomous Pipeline & Dynamic Load Splitter'
  if (p.startsWith('/scanner')) return 'Customization Scanner & Module Risk Map'
  if (p.startsWith('/reports')) return 'Go-Live Readiness Report'
  return 'Overview'
})

const siteDomain = ref('Not Connected')
const activeEnv = ref('Local')
const isConnected = ref(false)
const appPills = ref([])

const currentSubtitle = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Configure & verify target ERPNext/Frappe instances and source code'
  if (p.startsWith('/load-test')) return 'Virtual Users, HTTP Request Samplers, Dynamic Correlation & Aggregate Reports'
  if (p.startsWith('/pipeline')) return 'Autonomous Concurrency Load Splitter & Stepped Verification'
  if (p.startsWith('/scanner')) return 'Static AST Code Analysis, DocType Risk Map, and Vulnerability Scanner'
  if (p.startsWith('/reports')) return 'Executive Go-Live Readiness Verdict & Benchmark Comparison'
  return `Target: ${siteDomain.value} · Environment: ${activeEnv.value}`
})

onMounted(async () => {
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
            appPills.value = typeof active.detected_apps === 'string' ? JSON.parse(active.detected_apps) : active.detected_apps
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
        <div class="brand-avatar">P</div>
        <div class="brand-text">
          <h1>PerfProof</h1>
          <p>Go-live readiness for Frappe</p>
        </div>
      </div>

      <!-- Stage Site Card -->
      <div class="stage-site-card">
        <div class="stage-label">ACTIVE TARGET</div>
        <div class="stage-domain">{{ siteDomain }}</div>
        <div v-if="appPills.length" class="stage-pills">
          <span v-for="app in appPills" :key="app" class="stage-pill">{{ app }}</span>
        </div>
      </div>

      <!-- Navigation Menu -->
      <ul class="nav-menu">
        <li v-for="item in navItems" :key="item.path" class="nav-item">
          <RouterLink
            :to="item.path"
            class="nav-link"
            :class="{ active: route.path === item.path || (item.path !== '/overview' && route.path.startsWith(item.path)) }"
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
        Every figure is labelled Measured, Calculated or Verified. Production sites are blocked from testing.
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
          <span v-if="isConnected" class="btn-health">
            <span class="health-dot"></span>
            Connected · {{ activeEnv }}
          </span>
          <span v-else class="btn-health-offline">
            <span class="health-dot-offline"></span>
            Not Connected
          </span>
          <button class="btn-white" @click="router.push('/scanner')">Scan Codebase</button>
          <button class="btn-blue" @click="triggerNewLoadTest">Launch Load Test</button>
        </div>
      </header>

      <!-- Dynamic Page Body -->
      <main class="page-body">
        <RouterView />
      </main>
    </div>
  </div>
</template>
