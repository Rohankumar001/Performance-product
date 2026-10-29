<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  LayoutGrid,
  Search,
  SlidersHorizontal,
  BarChart2,
  Sparkles,
  Layers,
  GitBranch,
  FileText,
  Zap,
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

const navItems = [
  { name: 'Overview', path: '/overview', icon: LayoutGrid },
  { name: 'Pipeline & Splitter', path: '/pipeline', icon: Zap },
  { name: 'Scanner & Risk Map', path: '/scanner', icon: Search },
  { name: 'Scenario Builder', path: '/scenarios', icon: SlidersHorizontal },
  { name: 'Insights', path: '/findings', icon: BarChart2, badge: '23' },
  { name: 'AI Fix Lab', path: '/fixlab', icon: Sparkles },
  { name: 'Capacity & Plan', path: '/capacity', icon: Layers },
  { name: 'DeployTrace', path: '/deploytrace', icon: GitBranch },
  { name: 'Readiness Report', path: '/reports', icon: FileText },
]

const currentTitle = computed(() => {
  const p = route.path
  if (p.startsWith('/pipeline')) return 'Autonomous Pipeline & Dynamic Load Splitter'
  if (p.startsWith('/scanner')) return 'Customization Scanner & Module Risk Map'
  if (p.startsWith('/scenarios')) return 'AI Scenario Builder'
  if (p.startsWith('/findings') || p.startsWith('/insights')) return 'Insights'
  if (p.startsWith('/fixlab')) return 'AI Fix Lab'
  if (p.startsWith('/capacity')) return 'Capacity Planning & Sizing'
  if (p.startsWith('/deploytrace')) return 'DeployTrace'
  if (p.startsWith('/reports')) return 'Go-Live Readiness Report'
  return 'Overview'
})

const siteDomain = 'erp-stage.acme.local'
const appPills = ['Frappe v15.42', 'erpnext', 'hrms', 'india_compliance', 'acme_custom']

function triggerNewLoadTest() {
  router.push('/pipeline')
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
          <h1>PerfProof AI</h1>
          <p>Go-live readiness for Frappe</p>
        </div>
      </div>

      <!-- Stage Site Card -->
      <div class="stage-site-card">
        <div class="stage-label">STAGE SITE</div>
        <div class="stage-domain">{{ siteDomain }}</div>
        <div class="stage-pills">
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
        Sample data. Every figure is labelled Measured, Calculated or Verified. Production sites are blocked from testing.
      </div>
    </aside>

    <!-- Main Content Wrapper -->
    <div class="main-wrapper">
      <!-- Persistent Top Navbar -->
      <header class="top-navbar">
        <div class="navbar-title">
          <h2>{{ currentTitle }}</h2>
          <div class="navbar-subtitle">
            Run #14 · Month-end close · 320 users · 22 Sep 2026, 14:10
          </div>
        </div>
        <div class="navbar-actions">
          <span class="btn-health">
            <span class="health-dot"></span>
            Stage healthy
          </span>
          <button class="btn-white" @click="compareRuns">Compare runs</button>
          <button class="btn-blue" @click="triggerNewLoadTest">New load test</button>
        </div>
      </header>

      <!-- Dynamic Page Body -->
      <main class="page-body">
        <RouterView />
      </main>
    </div>
  </div>
</template>
