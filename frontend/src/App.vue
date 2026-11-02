<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import {
  Server,
  Layers,
  PlayCircle,
  Clock,
  AlertTriangle,
  FileText,
  Plus,
  Play,
  ArrowRight,
  CheckSquare
} from 'lucide-vue-next'
import PpEvidenceBadge from '@/components/pp/PpEvidenceBadge.vue'
import PpSegmented from '@/components/pp/PpSegmented.vue'
import { headerState } from '@/headerState'

const route = useRoute()
const router = useRouter()

const isRunActive = ref(false)
const siteDomain = ref('pp.localhost:8004')
const activeEnv = ref('Local')
const isConnected = ref(true)
const frappeVersion = ref('v16.54.0')
const appCount = ref(4)

const navGroups = [
  {
    title: 'SETUP',
    items: [
      { name: 'Connections', path: '/connections', icon: Server, badge: '1' },
      { name: 'Test Prerequisites', path: '/prerequisites', icon: CheckSquare, badge: '100 VU' }
    ]
  },
  {
    title: 'TEST',
    items: [
      { name: 'Test Plans', path: '/load-test', icon: Layers, badge: '3' },
      { name: 'Live Run', path: '/load-test?view=results', icon: PlayCircle, liveBadge: true },
      { name: 'Run History', path: '/runs', icon: Clock, badge: '14' }
    ]
  },
  {
    title: 'RESULTS',
    items: [
      { name: 'Findings', path: '/findings', icon: AlertTriangle, badge: '5', badgeColor: 'red' },
      { name: 'Readiness Report', path: '/reports', icon: FileText }
    ]
  }
]

const breadcrumb = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Setup / Connections'
  if (p.startsWith('/prerequisites')) return 'Setup / Test Prerequisites'
  if (p.startsWith('/load-test')) {
    if (route.query.view === 'results') return 'Run #15 · Sales Order Concurrency Flow'
    return 'Test / Test Plans'
  }
  if (p.startsWith('/runs') || p.startsWith('/run')) return 'Test / Run History'
  if (p.startsWith('/findings')) return 'Results / Findings'
  if (p.startsWith('/reports')) return 'Results / Readiness Report'
  return 'PerfProof'
})

const pageTitle = computed(() => {
  const p = route.path
  if (p.startsWith('/connections')) return 'Connect target site'
  if (p.startsWith('/prerequisites')) return 'Prerequisites & Master Seeding'
  if (p.startsWith('/load-test')) {
    if (route.query.view === 'results') return 'Live run'
    return 'Sales Order Concurrency Flow'
  }
  if (p.startsWith('/runs') || p.startsWith('/run')) return 'Run History & Diagnostics'
  if (p.startsWith('/findings')) return 'Performance Findings'
  if (p.startsWith('/reports')) return 'Go-live readiness'
  return 'PerfProof'
})

onMounted(async () => {
  try {
    const conns = await api.listConnections()
    if (conns && conns.length) {
      const active = conns.find(c => c.connection_status === 'Connected') || conns[0]
      if (active) {
        siteDomain.value = (active.site_url || 'http://pp.localhost:8004').replace(/^https?:\/\//, '')
        activeEnv.value = active.environment_type || 'Local'
        isConnected.value = active.connection_status === 'Connected'
      }
    }
  } catch (e) {
    // Keep defaults
  }
})

function handlePrimaryAction() {
  if (route.path.startsWith('/connections')) {
    router.push('/load-test')
  } else if (route.path.startsWith('/load-test')) {
    // Handled in page or trigger launch
    const ev = new CustomEvent('trigger-launch-load-test')
    window.dispatchEvent(ev)
  } else if (route.path.startsWith('/reports')) {
    window.print()
  } else {
    router.push('/load-test')
  }
}
</script>

<template>
  <div class="layout-container">
    <!-- 232px Dark Sidebar (Exact Mockup Match) -->
    <aside class="app-sidebar">
      <!-- Logo Block -->
      <div class="brand-section">
        <div class="brand-avatar">P</div>
        <div class="brand-text">
          <h1>PerfProof</h1>
          <p>Go-live readiness for Frappe</p>
        </div>
      </div>

      <!-- Active Target Card -->
      <div class="active-target-box">
        <div class="target-label">ACTIVE TARGET</div>
        <div class="target-domain font-mono">
          <span class="pulse-dot-green"></span>
          <span>{{ siteDomain }}</span>
        </div>
        <div class="target-meta">
          <span>Frappe {{ frappeVersion }} · {{ appCount }} apps</span>
        </div>
        <div class="target-pill-wrap">
          <span class="target-env-tag">LOCAL · NON-PROD</span>
        </div>
      </div>

      <!-- Grouped Navigation Menu -->
      <nav class="nav-groups-container">
        <div v-for="grp in navGroups" :key="grp.title" class="nav-group">
          <div class="nav-group-header">{{ grp.title }}</div>
          <ul class="nav-group-list">
            <li v-for="item in grp.items" :key="item.path" class="nav-item">
              <RouterLink
                :to="item.path"
                class="nav-link"
                :class="{
                  active: item.path === '/load-test?view=results'
                    ? (route.path === '/load-test' && route.query.view === 'results')
                    : (route.path === item.path && route.query.view !== 'results')
                }"
              >
                <div class="nav-link-left">
                  <component :is="item.icon" :size="15" class="nav-icon" />
                  <span class="nav-text">{{ item.name }}</span>
                </div>

                <!-- Right Badges -->
                <span
                  v-if="item.liveBadge && isRunActive"
                  class="badge-live-pulse font-mono"
                >
                  ● LIVE
                </span>
                <span
                  v-else-if="item.badge"
                  :class="['nav-count-badge font-mono', { 'badge-red': item.badgeColor === 'red' }]"
                >
                  {{ item.badge }}
                </span>
              </RouterLink>
            </li>
          </ul>
        </div>
      </nav>

      <!-- Sidebar Footer -->
      <div class="sidebar-footer">
        <span class="footer-legend-label">Every figure is labelled</span>
        <div class="evidence-legend-pills">
          <PpEvidenceBadge badge="MEASURED" />
          <PpEvidenceBadge badge="CALC" />
          <PpEvidenceBadge badge="VERIFIED" />
        </div>
        <p class="footer-disclaimer">Production sites are blocked from testing.</p>
      </div>
    </aside>

    <!-- Main Content Wrapper -->
    <div class="main-wrapper">
      <!-- 64px Top Header Bar (Exact Mockup Match) -->
      <header class="top-navbar">
        <div class="top-navbar-left">
          <div class="top-breadcrumb">{{ headerState.breadcrumb || breadcrumb }}</div>
          <div class="top-title-row">
            <h2 class="top-page-title">{{ headerState.title || pageTitle }}</h2>

            <!-- Inline Pill next to title (e.g. Draft / Running) -->
            <span
              v-if="headerState.pill"
              :class="['top-header-pill', `pill-${headerState.pill.type || 'gray'}`]"
            >
              <span v-if="headerState.pill.dot" :class="['dot-indicator', `dot-${headerState.pill.type || 'ok'}`]"></span>
              <span>{{ headerState.pill.text }}</span>
            </span>

            <!-- Inline Meta Chips (Image 4) -->
            <div v-if="headerState.chips && headerState.chips.length" class="top-chips-row">
              <span
                v-for="(chip, idx) in headerState.chips"
                :key="idx"
                :class="['top-header-chip', { 'site-chip': chip.isSite, 'font-mono': chip.mono }]"
              >
                {{ chip.text || chip }}
              </span>
            </div>
          </div>
        </div>

        <div class="top-navbar-right">
          <!-- Segmented Tabs (Image 2) -->
          <div v-if="headerState.segmented" class="top-segmented-wrap">
            <PpSegmented
              v-model="headerState.segmented.modelValue"
              :options="headerState.segmented.options"
              size="md"
              @update:modelValue="headerState.segmented.onChange"
            />
          </div>

          <!-- Timer & Stage Track (Image 3) -->
          <div v-if="headerState.timer" class="top-timer-group">
            <div class="timer-top-line font-mono">
              <span class="timer-digits">{{ headerState.timer.elapsed }} / {{ headerState.timer.total }}</span>
              <span class="timer-stage">{{ headerState.timer.stage }}</span>
            </div>
            <div class="timer-bar-track">
              <div class="timer-bar-fill" :style="{ width: `${headerState.timer.pct}%` }"></div>
            </div>
          </div>

          <!-- Action Buttons -->
          <template v-if="headerState.actions && headerState.actions.length">
            <button
              v-for="act in headerState.actions"
              :key="act.id || act.label"
              type="button"
              :class="[
                act.variant === 'primary' ? 'btn-top-primary' : (act.variant === 'danger' ? 'btn-top-danger' : 'btn-top-secondary')
              ]"
              @click="act.onClick"
            >
              <component :is="act.icon" v-if="act.icon" :size="14" :class="{ 'fill-current': act.fillIcon }" />
              <span>{{ act.label }}</span>
              <component :is="act.rightIcon" v-if="act.rightIcon" :size="14" />
            </button>
          </template>

          <!-- Fallback when no actions are registered -->
          <template v-else>
            <div v-if="isConnected" class="top-status-pill">
              <span class="status-dot-emerald"></span>
              <span>Connected · {{ activeEnv }}</span>
            </div>

            <button
              v-if="route.path.startsWith('/connections')"
              type="button"
              class="btn-top-secondary"
              @click="router.push('/connections?new=1')"
            >
              <Plus :size="14" />
              <span>New connection</span>
            </button>

            <button
              v-if="route.path.startsWith('/connections')"
              type="button"
              class="btn-top-primary"
              @click="handlePrimaryAction"
            >
              <span>Continue to Test Plan</span>
              <ArrowRight :size="14" />
            </button>
          </template>
        </div>
      </header>

      <!-- Dynamic Page Body -->
      <main class="page-body">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<style scoped>
.layout-container {
  display: flex;
  height: 100vh;
  overflow: hidden;
  background-color: var(--pp-bg, #F5F6F8);
}

/* 232px Dark Sidebar */
.app-sidebar {
  width: 232px;
  height: 100vh;
  background-color: var(--pp-sidebar-bg, #0B1220);
  border-right: 1px solid var(--pp-sidebar-border, #1E293B);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  color: var(--pp-sidebar-text, #94A3B8);
  overflow-y: auto;
  position: sticky;
  top: 0;
  z-index: 100;
}

/* Brand Section */
.brand-section {
  padding: 18px 16px 14px 16px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-avatar {
  width: 32px;
  height: 32px;
  background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%);
  color: #FFFFFF;
  border-radius: 7px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 15px;
  flex-shrink: 0;
  box-shadow: 0 2px 6px rgba(37, 99, 235, 0.35);
}

.brand-text h1 {
  font-size: 14.5px;
  font-weight: 800;
  color: #FFFFFF;
  line-height: 1.2;
  letter-spacing: -0.01em;
  margin: 0;
}

.brand-text p {
  font-size: 11px;
  color: #64748B;
  margin: 1px 0 0 0;
}

/* Active Target Card */
.active-target-box {
  margin: 0 12px 14px 12px;
  padding: 10px 12px;
  background-color: var(--pp-sidebar-card, #141E33);
  border: 1px solid #1E293B;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.target-label {
  font-size: 9.5px;
  font-weight: 700;
  color: #64748B;
  letter-spacing: 0.07em;
  text-transform: uppercase;
}

.target-domain {
  font-size: 12px;
  font-weight: 700;
  color: #FFFFFF;
  display: flex;
  align-items: center;
  gap: 6px;
  word-break: break-all;
}

.pulse-dot-green {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: #10B981;
  box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.25);
  flex-shrink: 0;
}

.target-meta {
  font-size: 10.5px;
  color: #94A3B8;
  margin-top: 1px;
}

.target-pill-wrap {
  margin-top: 4px;
}

.target-env-tag {
  display: inline-block;
  font-size: 9px;
  font-weight: 700;
  padding: 1.5px 6px;
  background-color: #064E3B;
  color: #34D399;
  border-radius: 4px;
  letter-spacing: 0.04em;
}

/* Navigation Groups */
.nav-groups-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 0 10px;
  flex: 1;
}

.nav-group-header {
  font-size: 10.5px;
  font-weight: 700;
  color: #64748B;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  padding: 0 8px 4px 8px;
}

.nav-group-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 7px 10px;
  border-radius: 6px;
  font-size: 12.5px;
  font-weight: 500;
  color: #94A3B8;
  text-decoration: none;
  transition: all 0.12s ease;
}

.nav-link:hover {
  background-color: #141E33;
  color: #FFFFFF;
}

.nav-link.active {
  background-color: #1E293B;
  color: #FFFFFF;
  font-weight: 600;
}

.nav-link-left {
  display: flex;
  align-items: center;
  gap: 9px;
}

.nav-icon {
  color: #64748B;
  transition: color 0.12s ease;
}

.nav-link.active .nav-icon,
.nav-link:hover .nav-icon {
  color: #38BDF8;
}

.nav-count-badge {
  font-size: 10px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 9999px;
  background: #1E293B;
  color: #94A3B8;
}

.badge-red {
  background: #B42318;
  color: #FFFFFF;
}

.badge-live-pulse {
  font-size: 9.5px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 9999px;
  background: #FEF3F2;
  color: #D92D20;
  border: 1px solid #FECDCA;
  animation: pulse-badge 1.5s infinite;
}

@keyframes pulse-badge {
  0% { opacity: 1; }
  50% { opacity: 0.6; }
  100% { opacity: 1; }
}

/* Sidebar Footer */
.sidebar-footer {
  padding: 14px 12px;
  border-top: 1px solid #1E293B;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.footer-legend-label {
  font-size: 10.5px;
  color: #64748B;
}

.evidence-legend-pills {
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
}

.footer-disclaimer {
  font-size: 10px;
  color: #64748B;
  margin: 4px 0 0 0;
  line-height: 1.35;
}

/* Main Content Wrapper */
.main-wrapper {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  height: 100vh;
  overflow-y: auto;
  background-color: var(--pp-bg, #F5F6F8);
}

/* 64px Top Navbar */
.top-navbar {
  height: 64px;
  background: #FFFFFF;
  border-bottom: 1px solid var(--pp-border, #E4E7EC);
  padding: 0 28px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0;
  position: sticky;
  top: 0;
  z-index: 50;
}

.top-navbar-left {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.top-breadcrumb {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
  font-weight: 500;
}

.top-page-title {
  font-size: 18px;
  font-weight: 700;
  color: var(--pp-ink, #0F172A);
  margin: 0;
  letter-spacing: -0.01em;
  line-height: 1.2;
}

.top-navbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.top-status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 9px;
  background: #ECFDF3;
  border: 1px solid #A6F4C5;
  color: #027A48;
  font-size: 12px;
  font-weight: 600;
  border-radius: 9999px;
}

.status-dot-emerald {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #12B76A;
}

.btn-top-secondary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  background: #FFFFFF;
  border: 1px solid #D0D5DD;
  border-radius: var(--pp-radius-md, 8px);
  color: #344054;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-top-secondary:hover {
  background: #F8FAFC;
  border-color: #98A2B3;
}

.btn-top-primary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  background: var(--pp-brand, #4F46E5);
  border: 1px solid var(--pp-brand, #4F46E5);
  border-radius: var(--pp-radius-md, 8px);
  color: #FFFFFF;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.05);
}

.btn-top-primary:hover {
  background: var(--pp-brand-hover, #4338CA);
}

.top-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.top-header-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 9px;
  font-size: 11.5px;
  font-weight: 600;
  border-radius: 9999px;
}
.top-header-pill.pill-gray {
  background: #F2F4F7;
  color: #475467;
  border: 1px solid #E4E7EC;
}
.top-header-pill.pill-bad {
  background: #FEF3F2;
  color: #B42318;
  border: 1px solid #FECDCA;
}
.top-header-pill.pill-ok {
  background: #ECFDF3;
  color: #027A48;
  border: 1px solid #A6F4C5;
}

.dot-indicator {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
.dot-bad {
  background: #F04438;
  box-shadow: 0 0 0 2px rgba(240, 68, 56, 0.2);
  animation: pulse-badge 1.5s infinite;
}
.dot-ok {
  background: #12B76A;
}

.top-chips-row {
  display: flex;
  align-items: center;
  gap: 6px;
}
.top-header-chip {
  font-size: 11.5px;
  font-weight: 500;
  color: #475467;
  background: #F2F4F7;
  padding: 2px 8px;
  border-radius: 6px;
  border: 1px solid #E4E7EC;
}
.top-header-chip.site-chip {
  background: #EFF8FF;
  border-color: #B2DDFF;
  color: #175CD3;
  font-weight: 600;
}

.top-segmented-wrap {
  display: flex;
  align-items: center;
}

.top-timer-group {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 140px;
}
.timer-top-line {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11.5px;
  color: #475467;
}
.timer-digits {
  color: #0F172A;
  font-weight: 600;
}
.timer-stage {
  color: #667085;
}
.timer-bar-track {
  height: 4px;
  background: #EEF2F6;
  border-radius: 9999px;
  overflow: hidden;
}
.timer-bar-fill {
  height: 100%;
  background: var(--pp-brand, #4F46E5);
  border-radius: 9999px;
  transition: width 0.3s ease;
}

.btn-top-danger {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  background: #FFFFFF;
  border: 1px solid #FDA29B;
  border-radius: var(--pp-radius-md, 8px);
  color: #B42318;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}
.btn-top-danger:hover {
  background: #FEF3F2;
  border-color: #F04438;
}

.page-body {
  padding: 22px 28px;
  flex: 1;
}
</style>
