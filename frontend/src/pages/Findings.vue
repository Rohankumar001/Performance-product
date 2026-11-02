<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'
import PpCard from '@/components/pp/PpCard.vue'
import PpFindingCard from '@/components/pp/PpFindingCard.vue'
import PpSeverityTag from '@/components/pp/PpSeverityTag.vue'

const findings = ref([
  {
    id: 'F-01',
    severity: 'CRITICAL',
    timestamp: '02:12',
    title: 'Lock-wait timeouts on Sales Order submit',
    whatItMeans: 'Users wait for each other to get the next document number, so submits queue up and fail.',
    where: 'slowlab/hooks.py → on_submit holds tabSeries lock',
    status: 'Open'
  },
  {
    id: 'F-02',
    severity: 'HIGH',
    timestamp: '01:48',
    title: 'Throughput stopped growing at 110 users',
    whatItMeans: 'More users are not producing more work — all 8 gunicorn workers are busy. Requests are queuing.',
    where: 'nginx / gunicorn worker saturation (100% util)',
    status: 'Plan'
  },
  {
    id: 'F-03',
    severity: 'INFO',
    timestamp: '00:40',
    title: 'Developer mode is ON',
    whatItMeans: 'Timings are inflated; compare only with runs that also had it on.',
    where: 'site_config.json → developer_mode: 1',
    status: 'Info'
  },
  {
    id: 'F-04',
    severity: 'MEDIUM',
    timestamp: '03:15',
    title: 'N+1 query in GST invoice print format',
    whatItMeans: 'Fetches company address in a loop per invoice item line row.',
    where: 'erpnext/controllers/taxes_and_totals.py:142',
    status: 'Fixed'
  },
  {
    id: 'F-05',
    severity: 'MEDIUM',
    timestamp: '04:02',
    title: 'Missing index on Stock Ledger posting_date',
    whatItMeans: 'Ledger valuation scans 1.2M rows instead of using index seek.',
    where: 'tabStock Ledger Entry → key posting_datetime',
    status: 'Fixed'
  }
])

function handleSeeEvidence(f) {
  alert(`Evidence for ${f.id}:\n${f.title}\nLocation: ${f.where}\nObserved 186 lock contention events during peak load.`)
}

function handleSuggestedFix(f) {
  alert(`Suggested Fix for ${f.id}:\nUse autoname hash or defer naming series increment until after database transaction commit to avoid holding MariaDB row locks.`)
}
</script>

<template>
  <div class="findings-page">
    <!-- Top Summary Row -->
    <div class="findings-summary-row">
      <div class="findings-kpi-card">
        <span class="kpi-num text-red">1</span>
        <span class="kpi-lbl">Critical Open</span>
      </div>
      <div class="findings-kpi-card">
        <span class="kpi-num text-orange">1</span>
        <span class="kpi-lbl">High Priority</span>
      </div>
      <div class="findings-kpi-card">
        <span class="kpi-num text-blue">2</span>
        <span class="kpi-lbl">Medium Review</span>
      </div>
      <div class="findings-kpi-card">
        <span class="kpi-num text-green">6</span>
        <span class="kpi-lbl">Verified Fixed</span>
      </div>
    </div>

    <!-- Findings List -->
    <PpCard title="Active Performance & Lock Findings" subtitle="Real-time findings captured from load tests and runtime hooks">
      <div class="findings-list">
        <PpFindingCard
          v-for="f in findings"
          :key="f.id"
          :severity="f.severity"
          :finding-id="f.id"
          :timestamp="f.timestamp"
          :title="f.title"
          :what-it-means="f.whatItMeans"
          :where="f.where"
          @see-evidence="handleSeeEvidence(f)"
          @suggested-fix="handleSuggestedFix(f)"
        />
      </div>
    </PpCard>
  </div>
</template>

<style scoped>
.findings-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.findings-summary-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.findings-kpi-card {
  background: var(--pp-surface, #FFFFFF);
  border: 1px solid var(--pp-border, #E4E7EC);
  border-radius: var(--pp-radius-lg, 12px);
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
}

.kpi-num {
  font-size: 26px;
  font-weight: 800;
  line-height: 1.1;
  font-family: var(--pp-font-mono);
}

.kpi-lbl {
  font-size: 12px;
  color: var(--pp-muted, #667085);
  font-weight: 500;
  margin-top: 4px;
}

.text-red { color: #D92D20; }
.text-orange { color: #F79009; }
.text-blue { color: #2E90FA; }
.text-green { color: #12B76A; }

.findings-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
</style>

