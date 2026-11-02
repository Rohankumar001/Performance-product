<script setup>
import { ref, onMounted } from 'vue'
import {
  Download,
  Share2,
  GitCompare,
  CheckCircle2,
  AlertTriangle
} from 'lucide-vue-next'
import { setHeader } from '@/headerState'
import PpCard from '@/components/pp/PpCard.vue'
import PpVerdictBanner from '@/components/pp/PpVerdictBanner.vue'
import PpBeforeAfterRow from '@/components/pp/PpBeforeAfterRow.vue'
import PpKpiTile from '@/components/pp/PpKpiTile.vue'
import PpSeverityTag from '@/components/pp/PpSeverityTag.vue'

// Report Chips Header
const reportMeta = ref({
  siteHost: 'erp-stage.acme.local',
  runsCompared: 'Run #14 vs #9',
  scenarioName: 'Month-end close',
  reportDate: '2 Nov 2026'
})

// Checklist State
const checklist = ref([
  {
    id: 1,
    title: 'Apply production capacity plan',
    detail: '3 app servers + 1 DB + 1 report replica, then re-run verification',
    owner: 'Infra',
    due: 'Due 8 Nov',
    done: false
  },
  {
    id: 2,
    title: 'Fix naming-series lock in Sales Invoice',
    detail: 'Lock held across commit — finding F-01',
    owner: 'Dev',
    due: 'In review',
    done: false
  }
])

const closedCount = ref(0)

function toggleCheck(item) {
  item.done = !item.done
  closedCount.value = checklist.value.filter(c => c.done).length
}

// Mini Findings Summary
const miniFindings = ref([
  { id: 'F-01', sev: 'CRITICAL', title: 'Naming-series lock across commit', status: 'Open' },
  { id: 'F-02', sev: 'HIGH', title: 'Worker pool saturates at 8 workers', status: 'Plan' },
  { id: 'F-04', sev: 'MEDIUM', title: 'N+1 query in GST invoice print', status: 'Fixed' },
  { id: 'F-05', sev: 'MEDIUM', title: 'Missing index on Stock Ledger posting_date', status: 'Fixed' }
])

function handleDownloadPDF() {
  window.print()
}

function handleShare() {
  navigator.clipboard.writeText(window.location.href)
  alert('Report link copied to clipboard!')
}
</script>

<template>
  <div class="readiness-page">
    <!-- Top Meta Chips Action Bar (Matches Image 4 Top) -->
    <div class="report-top-chips-bar">
      <div class="chips-left">
        <span class="report-chip font-mono site-chip">{{ reportMeta.siteHost }}</span>
        <span class="report-chip font-mono">{{ reportMeta.runsCompared }}</span>
        <span class="report-chip">{{ reportMeta.scenarioName }}</span>
        <span class="report-chip font-mono">{{ reportMeta.reportDate }}</span>
      </div>

      <div class="actions-right">
        <button type="button" class="btn-rep-secondary">
          <GitCompare :size="13" />
          <span>Compare runs</span>
        </button>
        <button type="button" class="btn-rep-secondary" @click="handleShare">
          <Share2 :size="13" />
          <span>Share link</span>
        </button>
        <button type="button" class="btn-rep-primary" @click="handleDownloadPDF">
          <Download :size="14" />
          <span>Download PDF</span>
        </button>
      </div>
    </div>

    <!-- Main 2-Column Grid -->
    <div class="report-main-grid">
      <!-- Left Column (Main Analysis) -->
      <div class="report-left-stack">
        <!-- 1. Verdict Hero Banner with Capacity Bar -->
        <PpVerdictBanner
          verdict-status="warn"
          verdict-label="READY WITH 2 CONDITIONS"
          headline="Safe for 450 concurrent users"
          sub-headline="after 2 conditions are closed"
          description="Expected peak at go-live is 320 users, so there is 40% headroom. Above ~520 users, Sales Invoice submit slows past the 1.5 s limit."
          :peak="320"
          :safe="450"
          :break-point="520"
          :max="600"
        />

        <!-- 2. Before vs. After Fixes Card -->
        <PpCard>
          <template #header>
            <div class="card-header-flex">
              <div>
                <h4 class="pp-title-card">Before vs. after fixes</h4>
                <p class="pp-text-muted">p95 response time for critical workflows · shorter is better</p>
              </div>
              <div class="ba-legend font-mono">
                <span class="ba-leg-item"><span class="leg-box box-before"></span> Before (run #9)</span>
                <span class="ba-leg-item"><span class="leg-box box-after"></span> After (run #14)</span>
              </div>
            </div>
          </template>

          <div class="ba-rows-list">
            <PpBeforeAfterRow
              title="Sales Order save + submit"
              before-sec="1.90"
              after-sec="0.64"
              speedup="2.9x"
            />
            <PpBeforeAfterRow
              title="GST tax invoice PDF"
              before-sec="3.60"
              after-sec="1.10"
              speedup="3.3x"
            />
            <PpBeforeAfterRow
              title="Stock Ledger report"
              subtitle="full-table scan removed"
              before-sec="4.80"
              after-sec="0.18"
              speedup="26x"
            />
          </div>
        </PpCard>

        <!-- 3. Summary 4 KPI Tiles -->
        <div class="report-kpis-grid">
          <PpKpiTile
            label="Requests tested"
            value="48,210"
            evidence="MEASURED"
          />
          <PpKpiTile
            label="Error rate at 450"
            value="0.3 %"
            evidence="MEASURED"
          />
          <PpKpiTile
            label="p95 at 450"
            value="1.21 s"
            evidence="MEASURED"
          />
          <PpKpiTile
            label="Headroom vs. peak"
            value="+40 %"
            evidence="CALC"
          />
        </div>
      </div>

      <!-- Right Column (Checklist, Findings, Test Conditions) -->
      <div class="report-right-stack">
        <!-- Card 1: Must be done before go-live -->
        <PpCard>
          <template #header>
            <div class="card-header-flex">
              <div>
                <h4 class="pp-title-card">Must be done before go-live</h4>
                <p class="pp-text-muted">Verdict becomes "Ready" when both are closed</p>
              </div>
              <span class="counter-pill font-mono">{{ closedCount }} / 2</span>
            </div>
          </template>

          <div class="checklist-items-stack">
            <div
              v-for="item in checklist"
              :key="item.id"
              class="checklist-row"
              @click="toggleCheck(item)"
            >
              <input
                type="checkbox"
                :checked="item.done"
                class="chk-input"
              />
              <div class="chk-info">
                <span :class="['chk-title', { 'title-done': item.done }]">{{ item.title }}</span>
                <span class="chk-detail">{{ item.detail }}</span>
                <div class="chk-tags">
                  <span class="chk-tag font-mono">Owner: {{ item.owner }}</span>
                  <span class="chk-tag font-mono">{{ item.due }}</span>
                </div>
              </div>
            </div>
          </div>
        </PpCard>

        <!-- Card 2: Findings Summary -->
        <PpCard>
          <template #header>
            <div class="card-header-flex">
              <h4 class="pp-title-card">Findings</h4>
              <router-link to="/findings" class="open-all-link">
                Open all →
              </router-link>
            </div>
          </template>

          <div class="findings-summary-box">
            <!-- Severity Counts Bar -->
            <div class="sev-counts-bar font-mono">
              <span class="sc-item text-red font-bold">1 <span class="sc-lbl">Critical</span></span>
              <span class="sc-item text-orange font-bold">1 <span class="sc-lbl">High</span></span>
              <span class="sc-item text-amber font-bold">2 <span class="sc-lbl">Medium</span></span>
              <span class="sc-item text-green font-bold">6 <span class="sc-lbl">Fixed</span></span>
            </div>

            <!-- Mini List -->
            <div class="mini-findings-list">
              <div
                v-for="f in miniFindings"
                :key="f.id"
                class="mini-finding-row"
              >
                <div class="mf-left">
                  <span :class="['mf-tag', `tag-${f.sev.toLowerCase()}`]">
                    {{ f.sev.substring(0, 4) }}
                  </span>
                  <span class="mf-title">{{ f.title }}</span>
                </div>
                <span :class="['mf-status font-mono', `status-${f.status.toLowerCase()}`]">
                  {{ f.status }}
                </span>
              </div>
            </div>
          </div>
        </PpCard>

        <!-- Card 3: Test Conditions -->
        <PpCard title="Test conditions">
          <p class="test-conditions-text font-mono">
            Stage site · 8 gunicorn workers · MariaDB 10.11 · developer mode OFF · 30-min soak at 450 users · data volume 1.2 M GL entries
          </p>
        </PpCard>
      </div>
    </div>
  </div>
</template>

<style scoped>
.readiness-page {
  display: flex;
  flex-direction: column;
  gap: 18px;
  max-width: 1400px;
  margin: 0 auto;
}

/* Top Meta Chips Bar */
.report-top-chips-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2px;
}

.chips-left {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.report-chip {
  font-size: 12px;
  padding: 3px 9px;
  border-radius: var(--pp-radius-md, 8px);
  background: #FFFFFF;
  border: 1px solid #D0D5DD;
  color: var(--pp-ink-2, #344054);
}

.site-chip {
  background: #EFF8FF;
  border-color: #B2DDFF;
  color: #175CD3;
  font-weight: 600;
}

.actions-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.btn-rep-secondary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: #FFFFFF;
  border: 1px solid #D0D5DD;
  border-radius: var(--pp-radius-md, 8px);
  color: #344054;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-rep-secondary:hover {
  background: #F8FAFC;
}

.btn-rep-primary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 16px;
  background: var(--pp-brand, #4F46E5);
  border: 1px solid var(--pp-brand, #4F46E5);
  border-radius: var(--pp-radius-md, 8px);
  color: #FFFFFF;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-rep-primary:hover {
  background: var(--pp-brand-hover, #4338CA);
}

/* Main Grid: Left 1fr / Right 440px */
.report-main-grid {
  display: grid;
  grid-template-columns: 1fr 440px;
  gap: 18px;
  align-items: flex-start;
}

@media (max-width: 1200px) {
  .report-main-grid {
    grid-template-columns: 1fr;
  }
}

.report-left-stack {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.card-header-flex {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.ba-legend {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
}

.ba-leg-item {
  display: flex;
  align-items: center;
  gap: 5px;
}

.leg-box {
  width: 10px;
  height: 10px;
  border-radius: 2px;
}

.box-before { background: #F97066; }
.box-after { background: #12B76A; }

.ba-rows-list {
  display: flex;
  flex-direction: column;
}

/* 4 Summary KPI Grid */
.report-kpis-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
}

@media (max-width: 900px) {
  .report-kpis-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

/* Right Column Stack */
.report-right-stack {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.counter-pill {
  font-size: 11.5px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 9999px;
  background: #FFFAEB;
  color: #B54708;
  border: 1px solid #FEDF89;
}

/* Checklist */
.checklist-items-stack {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.checklist-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  cursor: pointer;
  padding: 4px 0;
}

.chk-input {
  margin-top: 3px;
  accent-color: var(--pp-brand, #4F46E5);
  width: 16px;
  height: 16px;
}

.chk-info {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.chk-title {
  font-size: 13px;
  font-weight: 650;
  color: var(--pp-ink, #0F172A);
}

.chk-title.title-done {
  text-decoration: line-through;
  color: var(--pp-muted, #667085);
}

.chk-detail {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
  line-height: 1.4;
}

.chk-tags {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 2px;
}

.chk-tag {
  font-size: 10.5px;
  padding: 1.5px 6px;
  background: #F2F4F7;
  color: #344054;
  border-radius: 4px;
}

/* Findings Card */
.open-all-link {
  font-size: 12px;
  font-weight: 600;
  color: var(--pp-brand, #4F46E5);
  text-decoration: none;
}

.open-all-link:hover {
  text-decoration: underline;
}

.findings-summary-box {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.sev-counts-bar {
  display: flex;
  justify-content: space-between;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--pp-divider, #EEF0F3);
}

.sc-item {
  font-size: 15px;
}

.sc-lbl {
  font-size: 11.5px;
  font-weight: 500;
  color: var(--pp-muted, #667085);
}

.text-red { color: #D92D20; }
.text-orange { color: #F79009; }
.text-amber { color: #B54708; }
.text-green { color: #027A48; }

.mini-findings-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.mini-finding-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
}

.mf-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.mf-tag {
  font-size: 9.5px;
  font-weight: 700;
  padding: 1px 5px;
  border-radius: 3px;
  text-transform: uppercase;
}

.tag-critical { background: #FEF3F2; color: #B42318; border: 1px solid #FECDCA; }
.tag-high { background: #FFFAEB; color: #B54708; border: 1px solid #FEDF89; }
.tag-medium { background: #EFF8FF; color: #175CD3; border: 1px solid #B2DDFF; }

.mf-title {
  font-size: 12px;
  color: var(--pp-ink-2, #344054);
}

.mf-status {
  font-size: 11px;
  color: var(--pp-muted, #667085);
}

.status-fixed {
  color: #027A48;
  font-weight: 600;
}

/* Test conditions */
.test-conditions-text {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
  line-height: 1.5;
  margin: 0;
}

/* Print Styles */
@media print {
  .actions-right,
  .app-sidebar,
  .top-navbar {
    display: none !important;
  }
  .layout-container,
  .main-wrapper {
    height: auto !important;
    overflow: visible !important;
    background: #FFFFFF !important;
  }
}
</style>
