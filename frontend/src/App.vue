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
  Zap,
  Play
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

const navItems = [
  {
    step: '1',
    name: 'Connect Site',
    path: '/connections',
    icon: Server,
    badge: 'Connected'
  },
  {
    step: '2',
    name: 'Prepare Test Data',
    path: '/prerequisites',
    icon: CheckSquare,
    badge: 'Ready'
  },
  {
    step: '3',
    name: 'Run Load Test',
    path: '/load-test',
    icon: PlayCircle,
    badge: 'Cockpit'
  },
  {
    step: '4',
    name: 'Go-Live Report',
    path: '/reports',
    icon: FileText,
    badge: 'Certified'
  },
]

const currentTitle = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Site Connection'
  if (p.startsWith('/prerequisites')) return 'Test Prerequisites & Master Data'
  if (p.startsWith('/load-test')) return 'JMeter Load Test & Distributed Cockpit'
  if (p.startsWith('/reports')) return 'Go-Live Readiness Report'
  return 'PerfProof AI'
})

const siteDomain = ref('pp.localhost:8004')
const activeEnv = ref('Local')
const isConnected = ref(true)

const currentSubtitle = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Configure target ERPNext/Frappe instance and source directory link'
  if (p.startsWith('/prerequisites')) return 'Synthesize virtual users, customer records, and verify master catalogs'
  if (p.startsWith('/load-test')) return 'Simulate concurrent user traffic with distributed JMeter load generators'
  if (p.startsWith('/reports')) return 'Executive readiness verdict, SLA benchmarks, and automated slow query analysis'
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
    <!-- Clean Minimalist Sidebar -->
    <aside class="app-sidebar">
      <!-- Brand Section -->
      <div class="brand-section">
        <div class="brand-avatar">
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
          <p>Enterprise Readiness Platform</p>
        </div>
      </div>

      <!-- Target Site Chip -->
      <div class="stage-site-card">
        <div class="stage-label">TARGET INSTANCE</div>
        <div class="stage-domain">{{ siteDomain }}</div>
        <div class="stage-safe-pill">
          <span class="safe-dot"></span>
          <span>{{ activeEnv }} · Safe Environment</span>
        </div>
      </div>

      <!-- Navigation Menu -->
      <div class="nav-section-title">VERIFICATION PIPELINE</div>
      <ul class="nav-menu">
        <li v-for="(item, idx) in navItems" :key="item.path" class="nav-item">
          <RouterLink
            :to="item.path"
            class="nav-link"
            :class="{ active: route.path === item.path || route.path.startsWith(item.path) }"
          >
            <div class="nav-link-content">
              <span class="nav-step-num">{{ idx + 1 }}</span>
              <component :is="item.icon" :size="15" />
              <span>{{ item.name }}</span>
            </div>
            <span v-if="item.badge" class="nav-badge-status">{{ item.badge }}</span>
          </RouterLink>
        </li>
      </ul>

      <!-- Sidebar Footer -->
      <div class="sidebar-disclaimer">
        <div class="sidebar-foot-meta">
          <ShieldCheck :size="13" class="text-emerald" />
          <span>v1.0 · Non-production isolated</span>
        </div>
      </div>
    </aside>

    <!-- Main Content Area -->
    <div class="main-wrapper">
      <!-- Top Header Navbar -->
      <header class="top-navbar">
        <div class="navbar-title">
          <h2>{{ currentTitle }}</h2>
          <div class="navbar-subtitle">{{ currentSubtitle }}</div>
        </div>

        <div class="navbar-actions">
          <!-- Theme & Accent Variant Switcher -->
          <div class="theme-variants-widget">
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

            <button
              class="theme-mode-toggle"
              :title="themeState.mode === 'dark' ? 'Switch to Studio Light' : 'Switch to Midnight Dark'"
              @click="toggleThemeMode"
            >
              <Sun v-if="themeState.mode === 'dark'" :size="14" />
              <Moon v-else :size="14" />
            </button>
          </div>

          <!-- Connection Status Badge -->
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

      <!-- Page Content -->
      <main class="page-body">
        <RouterView />
      </main>
    </div>
  </div>
</template>
