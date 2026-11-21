<script setup>
import { computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  store,
  hostName,
  stepStatuses,
  completedStepsCount,
  addToast,
  ACCENTS,
  initTheme,
  toggleThemeMode,
  setThemeAccent
} from '@/store'
import { api } from '@/api'
import HelpDrawer from '@/components/HelpDrawer.vue'
import HowModal from '@/components/HowModal.vue'
import ToastContainer from '@/components/ToastContainer.vue'
import {
  Check,
  Shield,
  HelpCircle,
  ArrowRight,
  ArrowLeft,
  Download,
  Sun,
  Moon,
  Sparkles,
  ShieldCheck
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

const routeStepMap = {
  '/connections': 1,
  '/prerequisites': 2,
  '/load-test': 3,
  '/reports': 4,
}

const stepRouteMap = {
  1: '/connections',
  2: '/prerequisites',
  3: '/load-test',
  4: '/reports',
}

watch(
  () => route.path,
  (newPath) => {
    for (const [p, s] of Object.entries(routeStepMap)) {
      if (newPath === p || newPath.startsWith(p)) {
        store.step = s
        break
      }
    }
  },
  { immediate: true }
)

const currentStep = computed(() => {
  return stepStatuses.value[store.step - 1] || stepStatuses.value[0]
})

const prevStep = computed(() => {
  return store.step > 1 ? stepStatuses.value[store.step - 2] : null
})

function goToStep(n) {
  if (store.running && n !== 3) {
    addToast('warn', 'A test is running', 'Please wait for it to finish.')
    return
  }
  store.step = n
  const targetRoute = stepRouteMap[n] || '/connections'
  router.push(targetRoute)
  window.scrollTo(0, 0)
}

function openHelp(tab = 'step') {
  store.helpDrawerTab = tab
  store.helpDrawerOpen = true
}

function handleFooterNext() {
  if (store.step === 1) {
    goToStep(2)
  } else if (store.step === 2) {
    goToStep(3)
  } else if (store.step === 3) {
    if (!store.ran) return
    goToStep(4)
  } else if (store.step === 4) {
    const pdfUrl = api.downloadExecutivePdfUrl()
    window.open(pdfUrl, '_blank')
  }
}

const footerHint = computed(() => {
  if (store.step === 1) {
    return store.isConnected ? 'Target connected and verified.' : 'Configure and test target connection.'
  }
  if (store.step === 2) {
    return store.users <= store.preparedUsers
      ? 'All prerequisites verified.'
      : 'Auto-provision missing test users for realistic load.'
  }
  if (store.step === 3) {
    return store.running ? 'Load test running…' : store.ran ? 'Benchmark completed successfully.' : 'Click Start to execute load test.'
  }
  if (store.step === 4) {
    return 'Go-live readiness certificate generated.'
  }
  return ''
})

onMounted(async () => {
  initTheme()
  try {
    const conns = await api.listConnections()
    if (conns && conns.length > 0) {
      const active = conns.find(c => c.connection_status === 'Connected') || conns[0]
      if (active) {
        store.connectionName = active.connection_name || store.connectionName
        store.url = active.site_url || store.url
        store.siteName = active.site_name || store.siteName
        store.environment = active.environment_type === 'Production' ? 'Production' : (active.environment_type || 'Local')
        store.isConnected = active.connection_status === 'Connected'
        if (active.detected_apps) {
          try {
            const raw = typeof active.detected_apps === 'string' ? JSON.parse(active.detected_apps) : active.detected_apps
            const clean = raw.filter(a => a !== 'slowlab')
            store.installedApps = clean.map(name => [name, ''])
          } catch (e) {}
        }
      }
    }
  } catch (e) {
    // Keep local defaults
  }
})
</script>

<template>
  <div class="app-container">
    <!-- Sidebar -->
    <aside class="side">
      <!-- Product Brand Header -->
      <div class="brand">
        <div class="brand-logo-wrap">
          <!-- Sleek Geometric Precision SVG Logomark -->
          <svg class="brand-svg" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect width="32" height="32" rx="8" class="brand-svg-bg" />
            <path d="M16 6L24.6603 11V21L16 26L7.33975 21V11L16 6Z" stroke="white" stroke-width="1.8" stroke-linejoin="round"/>
            <path d="M16 10L21 13V19L16 22L11 19V13L16 10Z" fill="white" fill-opacity="0.25"/>
            <circle cx="16" cy="16" r="3" fill="white"/>
          </svg>
        </div>
        <div class="brand-text">
          <div class="brand-title-row">
            <span class="brand-title">PerfProof</span>
            <span class="brand-ai-badge">AI</span>
          </div>
          <span class="brand-tag">Go-Live Verification</span>
        </div>
      </div>

      <!-- Target Site Compact Badge -->
      <div class="target-box">
        <div class="target-meta">
          <span class="status-dot"></span>
          <span class="target-host mono">{{ hostName }}</span>
        </div>
        <span class="target-env">Local Bench</span>
      </div>

      <!-- Checklist Navigation -->
      <div class="nav-section">
        <div class="nav-header">
          <span>Readiness Checklist</span>
          <span class="nav-progress">{{ completedStepsCount }}/4 Done</span>
        </div>

        <nav class="steps-nav">
          <button
            v-for="s in stepStatuses"
            :key="s.n"
            :class="['step-item', `s-${s.state}`, { active: store.step === s.n }]"
            @click="goToStep(s.n)"
          >
            <span class="step-num">
              <Check v-if="s.state === 'done'" :size="12" />
              <span v-else>{{ s.n }}</span>
            </span>
            <div class="step-info">
              <span class="step-title">{{ s.title }}</span>
            </div>
            <span :class="['step-chip', `c-${s.state}`]">{{ s.chip }}</span>
          </button>
        </nav>
      </div>

      <!-- Sidebar Footer: Product Info & Doc Link -->
      <div class="side-footer">
        <div class="safe-tag">
          <ShieldCheck :size="13" />
          <span>Enterprise v1.0</span>
        </div>
        <button class="help-btn" @click="openHelp('step')">
          <HelpCircle :size="14" />
          <span>Documentation</span>
        </button>
      </div>
    </aside>

    <!-- Main Content Area -->
    <div class="main">
      <!-- Topbar with Step info and Theme Variant Switcher -->
      <header class="topbar">
        <div class="topbar-main">
          <div class="crumb">Step {{ currentStep.n }} of 4 · Workflow</div>
          <h1 class="topbar-title">{{ currentStep.title }}</h1>
          <p class="lede">{{ currentStep.lede }}</p>
        </div>

        <div class="topbar-right">
          <!-- Theme & Accent Variant Controls -->
          <div class="theme-variants-bar">
            <!-- Accent Color Variant Dots -->
            <div class="accent-dots" title="Theme Color Variant">
              <button
                v-for="acc in ACCENTS"
                :key="acc.id"
                :class="['accent-dot', `acc-${acc.id}`, { active: store.themeAccent === acc.id }]"
                :title="acc.name"
                @click="setThemeAccent(acc.id)"
              ></button>
            </div>

            <div class="theme-divider"></div>

            <!-- Light / Dark Mode Toggle -->
            <button
              class="theme-mode-btn"
              :title="store.themeMode === 'dark' ? 'Switch to Studio Light' : 'Switch to Midnight Dark'"
              @click="toggleThemeMode"
            >
              <Sun v-if="store.themeMode === 'dark'" :size="15" />
              <Moon v-else :size="15" />
            </button>
          </div>

          <!-- Target Connection Pill -->
          <div class="site-pill">
            <span class="status-dot"></span>
            <span class="mono">{{ hostName }}</span>
            <span class="env-pill">Connected</span>
          </div>
        </div>
      </header>

      <!-- Page Content -->
      <main class="content">
        <RouterView />
      </main>

      <!-- Footer Navigation Bar -->
      <footer class="foot-nav">
        <button
          v-if="store.step > 1"
          class="btn btn-ghost"
          @click="goToStep(store.step - 1)"
        >
          <ArrowLeft :size="14" />
          Back: {{ prevStep?.title }}
        </button>
        <div v-else></div>

        <span class="fn-hint">{{ footerHint }}</span>

        <!-- Step 1 Primary -->
        <button
          v-if="store.step === 1"
          class="btn btn-primary"
          :disabled="!store.isConnected"
          @click="handleFooterNext"
        >
          Proceed to Prerequisites
          <ArrowRight :size="14" />
        </button>

        <!-- Step 2 Primary -->
        <button
          v-else-if="store.step === 2"
          class="btn btn-primary"
          @click="handleFooterNext"
        >
          Proceed to Load Test
          <ArrowRight :size="14" />
        </button>

        <!-- Step 3 Primary -->
        <button
          v-else-if="store.step === 3"
          class="btn btn-primary"
          :disabled="store.running || !store.ran"
          @click="handleFooterNext"
        >
          <template v-if="store.running">Test running…</template>
          <template v-else-if="store.ran">
            View Readiness Report
            <ArrowRight :size="14" />
          </template>
          <template v-else>Run Load Test</template>
        </button>

        <!-- Step 4 Primary -->
        <a
          v-else-if="store.step === 4"
          class="btn btn-primary"
          :href="store.report.pdfUrl"
          target="_blank"
          rel="noopener"
        >
          <Download :size="14" />
          Download PDF Certificate
        </a>
      </footer>
    </div>

    <!-- Modals, Drawers & Toasts -->
    <HelpDrawer />
    <HowModal />
    <ToastContainer />
  </div>
</template>
