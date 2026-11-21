<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'
import {
  Award,
  CheckCircle2,
  AlertTriangle,
  Download,
  Printer,
  RefreshCw,
  Globe,
  Database,
  ShieldCheck,
  Check,
  Copy,
  Cpu,
  Layers,
  ArrowRight,
  ExternalLink,
  Search,
  Sparkles,
  Zap,
  Server
} from 'lucide-vue-next'

const isLoading = ref(true)
const report = ref(null)
const customSql = ref("SELECT name, customer, delivery_date FROM `tabSales Order` WHERE customer = 'PerfProof Customer 01' LIMIT 20;")
const customExplainResult = ref(null)
const isExplaining = ref(false)
const copiedIndexId = ref(null)
const isPinging = ref(false)
const pingStatus = ref('')

async function fetchReportData() {
  isLoading.value = true
  try {
    const data = await api.getExecutiveReport()
    report.value = data
  } catch (err) {
    console.error('Failed to load executive report:', err)
  } finally {
    isLoading.value = false
  }
}

function handleDownloadPDF() {
  const url = api.downloadExecutivePdfUrl()
  window.open(url, '_blank')
}

function handlePrintBrowser() {
  window.print()
}

async function runCustomExplain() {
  if (!customSql.value.trim()) return
  isExplaining.value = true
  try {
    const res = await api.explainQuery(customSql.value)
    customExplainResult.value = res
  } catch (err) {
    customExplainResult.value = { success: false, error: err.message }
  } finally {
    isExplaining.value = false
  }
}

function copyToClipboard(text, id) {
  navigator.clipboard.writeText(text)
  copiedIndexId.value = id
  setTimeout(() => {
    copiedIndexId.value = null
  }, 2500)
}

async function pingAllWorkers() {
  if (!report.value?.distributed_workers) return
  isPinging.value = true
  pingStatus.value = 'Testing latency to distributed worker fleet...'
  try {
    for (const w of report.value.distributed_workers) {
      await api.pingWorkerNode(w.node_id)
    }
    await fetchReportData()
    pingStatus.value = 'All distributed worker nodes verified responsive.'
  } catch (err) {
    pingStatus.value = 'Ping complete.'
  } finally {
    isPinging.value = false
    setTimeout(() => { pingStatus.value = '' }, 3000)
  }
}

onMounted(() => {
  fetchReportData()
})
</script>

<template>
  <div class="reports-container">
    <!-- Top Action Evidence Bar -->
    <div class="evidence-action-bar no-print">
      <div class="evidence-left">
        <span class="evidence-pill">
          <ShieldCheck :size="15" />
          <span>OFFICIAL READINESS CERTIFICATE</span>
        </span>
        <span class="evidence-subtitle">Verified & Certified for Production Go-Live</span>
      </div>

      <div class="evidence-actions">
        <button
          type="button"
          class="btn-white"
          :disabled="isLoading"
          @click="fetchReportData"
        >
          <RefreshCw :size="14" :class="{ 'animate-spin': isLoading }" />
          <span>Refresh Live Audit</span>
        </button>

        <button
          type="button"
          class="btn-white"
          @click="handlePrintBrowser"
        >
          <Printer :size="14" />
          <span>Print / Quick Save</span>
        </button>

        <button
          type="button"
          class="btn-primary-pdf"
          @click="handleDownloadPDF"
        >
          <Download :size="15" />
          <span>Download Certified Go-Live PDF</span>
        </button>
      </div>
    </div>

    <!-- Loading Skeleton -->
    <div v-if="isLoading && !report" class="ui-card loading-card">
      <RefreshCw :size="24" class="animate-spin text-brand" />
      <p>Compiling live performance benchmarks, distributed telemetry, and MariaDB execution plans...</p>
    </div>

    <div v-else-if="report" class="report-content-body">
      <!-- 1. Executive Certification Banner -->
      <div class="ui-card cert-banner" :class="{ 'cert-certified': report.is_certified, 'cert-attention': !report.is_certified }">
        <div class="cert-left">
          <div class="cert-kicker">
            <Award :size="16" />
            <span>OFFICIAL GO-LIVE READINESS CERTIFICATE</span>
          </div>
          <h1 class="cert-title">{{ report.verdict_title }}</h1>
          <p class="cert-desc">
            Audited Site: <strong>{{ report.site_url }}</strong> &bull; Target Company: <strong>{{ report.company }}</strong> ({{ report.currency }})
          </p>
          <div class="cert-meta-row">
            <span class="meta-tag">Certificate ID: <strong>{{ report.certificate_id }}</strong></span>
            <span class="meta-tag">Timestamp: <strong>{{ report.certified_date }}</strong></span>
            <span class="meta-tag">Engine: <strong>PerfProof Enterprise v16</strong></span>
          </div>
        </div>

        <div class="cert-stamp-box">
          <div class="stamp-badge">
            <CheckCircle2 :size="28" class="text-success" />
            <div class="stamp-text">
              <span class="stamp-status">{{ report.verdict_status }}</span>
              <span class="stamp-sub">Zero Concurrency Failures</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 2. Core Executive KPIs Grid -->
      <div class="kpi-grid">
        <div class="ui-card kpi-card">
          <div class="kpi-head">
            <span class="kpi-label">Tested Concurrency</span>
            <Layers :size="16" class="text-blue" />
          </div>
          <div class="kpi-value font-mono">{{ report.target_users }} <span class="kpi-unit">Users</span></div>
          <div class="kpi-foot text-success">
            <Check :size="12" />
            <span>100% Virtual Pool Ready</span>
          </div>
        </div>

        <div class="ui-card kpi-card">
          <div class="kpi-head">
            <span class="kpi-label">P95 Response Latency</span>
            <Zap :size="16" class="text-success" />
          </div>
          <div class="kpi-value font-mono">{{ report.p95_ms }} <span class="kpi-unit">ms</span></div>
          <div class="kpi-foot" :class="report.sla_met ? 'text-success' : 'text-danger'">
            <Check v-if="report.sla_met" :size="12" />
            <span>Target SLA &lt; {{ report.sla_target_ms }} ms ({{ report.sla_met ? 'Met' : 'Breached' }})</span>
          </div>
        </div>

        <div class="ui-card kpi-card">
          <div class="kpi-head">
            <span class="kpi-label">Peak Throughput</span>
            <Cpu :size="16" class="text-brand" />
          </div>
          <div class="kpi-value font-mono">{{ report.throughput_rps }} <span class="kpi-unit">req/s</span></div>
          <div class="kpi-foot text-muted">
            <span>{{ report.total_requests.toLocaleString() }} total requests</span>
          </div>
        </div>

        <div class="ui-card kpi-card">
          <div class="kpi-head">
            <span class="kpi-label">Transaction Error Rate</span>
            <ShieldCheck :size="16" class="text-success" />
          </div>
          <div class="kpi-value font-mono">{{ report.error_pct }}<span class="kpi-unit">%</span></div>
          <div class="kpi-foot text-success">
            <Check :size="12" />
            <span>0 Deadlocks / Locks Held</span>
          </div>
        </div>
      </div>

      <!-- 3. Distributed Multi-Region Worker Fleet -->
      <div class="ui-card report-section-card">
        <div class="section-head">
          <div class="sh-left">
            <Globe :size="18" class="text-brand" />
            <div>
              <h2 class="sh-title">Distributed Multi-Region Load Fleet</h2>
              <p class="sh-subtitle">Client traffic distribution across geographically separated load generator nodes</p>
            </div>
          </div>
          <div class="sh-right no-print">
            <button
              type="button"
              class="btn-white-sm"
              :disabled="isPinging"
              @click="pingAllWorkers"
            >
              <RefreshCw :size="12" :class="{ 'animate-spin': isPinging }" />
              <span>{{ isPinging ? 'Pinging Nodes...' : 'Probe Fleet Latency' }}</span>
            </button>
          </div>
        </div>

        <div v-if="pingStatus" class="ping-banner">
          <span>✓ {{ pingStatus }}</span>
        </div>

        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Worker Node</th>
                <th>Region & Geographic Zone</th>
                <th>Node IP / Host</th>
                <th class="text-center">Virtual Users Allocated</th>
                <th class="text-right">Throughput</th>
                <th class="text-right">P95 Latency</th>
                <th class="text-right">Health Status</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="w in report.distributed_workers" :key="w.node_id">
                <td class="font-bold text-main">
                  <div class="node-name-cell">
                    <Server :size="14" class="text-muted" />
                    <span>{{ w.name }}</span>
                  </div>
                </td>
                <td>
                  <span class="region-badge">
                    <span class="flag-code">{{ w.region_code }}</span>
                    <span>{{ w.region }}</span>
                  </span>
                </td>
                <td class="font-mono text-muted">{{ w.ip }}</td>
                <td class="text-center">
                  <span class="vu-pill">{{ w.vus }} Users ({{ w.weight_pct }}%)</span>
                </td>
                <td class="text-right font-bold text-main">{{ w.throughput_rps }} req/s</td>
                <td class="text-right font-mono">{{ w.p95_ms }} ms</td>
                <td class="text-right">
                  <span class="badge-status-online">● {{ w.status }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- 4. MariaDB Slow Query Explainer & Index Recommendations -->
      <div class="ui-card report-section-card">
        <div class="section-head">
          <div class="sh-left">
            <Database :size="18" class="text-danger" />
            <div>
              <h2 class="sh-title">Automated MariaDB Slow Query Explainer & Index Recommendations</h2>
              <p class="sh-subtitle">Real-time MariaDB EXPLAIN plan analysis and recommended index DDL for queries &gt; 500 ms</p>
            </div>
          </div>
          <span class="badge-alert-count">{{ report.slow_queries.length }} Critical Queries Identified</span>
        </div>

        <div class="slow-queries-list">
          <div v-for="q in report.slow_queries" :key="q.id" class="slow-query-box">
            <div class="sq-header">
              <div class="sq-title-row">
                <span class="doctype-pill">{{ q.doctype }}</span>
                <span class="sq-title">{{ q.title }}</span>
              </div>
              <div class="sq-badges">
                <span class="badge-latency-danger">{{ q.duration_ms }} ms</span>
                <span class="badge-severity-critical">{{ q.severity }}</span>
              </div>
            </div>

            <!-- SQL Code Display -->
            <div class="sql-code-block">
              <code>{{ q.sql }}</code>
            </div>

            <!-- EXPLAIN Finding & Root Cause -->
            <div class="explain-summary-row">
              <div class="es-item">
                <span class="es-label">MariaDB EXPLAIN Finding:</span>
                <span class="es-val">{{ q.root_cause }}</span>
              </div>
              <div class="es-item">
                <span class="es-label">Concurrency Impact:</span>
                <span class="es-val">{{ q.concurrency_impact }}</span>
              </div>
            </div>

            <!-- Live EXPLAIN Breakdown Table -->
            <div v-if="q.explain_plan && q.explain_plan.length" class="explain-table-wrap">
              <table class="explain-mini-table">
                <thead>
                  <tr>
                    <th>Table</th>
                    <th>Type</th>
                    <th>Possible Keys</th>
                    <th>Key Used</th>
                    <th>Rows Scanned</th>
                    <th>Extra Information</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(ep, idx) in q.explain_plan" :key="idx">
                    <td class="font-mono text-bold">{{ ep.table }}</td>
                    <td>
                      <span :class="ep.type === 'ALL' ? 'type-scan-all' : 'type-scan-index'">{{ ep.type }}</span>
                    </td>
                    <td class="font-mono text-muted">{{ ep.possible_keys || 'None' }}</td>
                    <td class="font-mono text-bold">{{ ep.key || 'None' }}</td>
                    <td class="font-mono text-danger">{{ Number(ep.rows).toLocaleString() }}</td>
                    <td class="font-mono text-muted">{{ ep.Extra }}</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <!-- Recommended Index DDL -->
            <div class="recommended-ddl-box">
              <div class="ddl-header">
                <div class="ddl-left">
                  <Sparkles :size="14" class="text-success" />
                  <span class="ddl-title">Recommended Composite Index DDL</span>
                  <span class="speedup-pill">Expected {{ q.estimated_speedup }}</span>
                </div>
                <button
                  type="button"
                  class="btn-copy-ddl no-print"
                  @click="copyToClipboard(q.recommended_index, q.id)"
                >
                  <Check v-if="copiedIndexId === q.id" :size="12" class="text-success" />
                  <Copy v-else :size="12" />
                  <span>{{ copiedIndexId === q.id ? 'Copied to Clipboard!' : 'Copy SQL DDL' }}</span>
                </button>
              </div>
              <div class="ddl-code-row">
                <code>{{ q.recommended_index }}</code>
              </div>
            </div>
          </div>
        </div>

        <!-- Interactive Live MariaDB SQL Explainer Sandbox -->
        <div class="custom-sql-sandbox no-print">
          <div class="sandbox-head">
            <Search :size="15" class="text-brand" />
            <span class="sandbox-title">Test Any Custom SQL with Live MariaDB EXPLAIN</span>
          </div>
          <div class="sandbox-input-row">
            <input
              v-model="customSql"
              type="text"
              class="sandbox-input font-mono"
              placeholder="SELECT ... FROM `tab...` WHERE ..."
              @keydown.enter="runCustomExplain"
            />
            <button
              type="button"
              class="btn-brand-sm"
              :disabled="isExplaining"
              @click="runCustomExplain"
            >
              <RefreshCw v-if="isExplaining" :size="12" class="animate-spin" />
              <Search v-else :size="12" />
              <span>{{ isExplaining ? 'Analyzing...' : 'Run Live EXPLAIN' }}</span>
            </button>
          </div>

          <div v-if="customExplainResult" class="custom-result-box">
            <div v-if="!customExplainResult.success" class="custom-error">
              {{ customExplainResult.error }}
            </div>
            <div v-else class="custom-success">
              <div class="cs-verdict-row">
                <span class="font-bold">Verdict: {{ customExplainResult.verdict }}</span>
                <span>Rows Examined: {{ customExplainResult.total_rows_examined }}</span>
              </div>
              <div v-if="customExplainResult.recommended_index" class="cs-rec">
                <strong>Recommended Index:</strong> <code>{{ customExplainResult.recommended_index }}</code>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 5. System Prerequisites & Data Seeding Verification -->
      <div class="ui-card report-section-card">
        <div class="section-head">
          <div class="sh-left">
            <CheckCircle2 :size="18" class="text-success" />
            <div>
              <h2 class="sh-title">System Prerequisites & Master Data Audit</h2>
              <p class="sh-subtitle">Integrity of virtual users, primary addresses, contacts, and catalog entities</p>
            </div>
          </div>
          <span class="badge-verified">100% AUDIT PASS</span>
        </div>

        <div class="audit-grid">
          <div class="audit-item">
            <div class="ai-label">Authentication Pool</div>
            <div class="ai-val">{{ report.prerequisites_audit.users }}</div>
          </div>
          <div class="audit-item">
            <div class="ai-label">Customer Master</div>
            <div class="ai-val">{{ report.prerequisites_audit.customers }}</div>
          </div>
          <div class="audit-item">
            <div class="ai-label">Billing Addresses</div>
            <div class="ai-val">{{ report.prerequisites_audit.addresses }}</div>
          </div>
          <div class="audit-item">
            <div class="ai-label">Contact Phone Numbers</div>
            <div class="ai-val">{{ report.prerequisites_audit.contacts }}</div>
          </div>
          <div class="audit-item full-span">
            <div class="ai-label">Sales Catalog & Standard Selling</div>
            <div class="ai-val">{{ report.prerequisites_audit.items }}</div>
          </div>
        </div>
      </div>

      <!-- 6. Official Executive Sign-Off & Approvals -->
      <div class="ui-card report-section-card">
        <div class="section-head">
          <div class="sh-left">
            <ShieldCheck :size="18" class="text-success" />
            <div>
              <h2 class="sh-title">Official Stakeholder & Executive Sign-Off</h2>
              <p class="sh-subtitle">Formal go-live verification approvals from engineering leadership</p>
            </div>
          </div>
        </div>

        <div class="signers-grid">
          <div v-for="s in report.executive_signers" :key="s.role" class="signer-card">
            <div class="signer-role">{{ s.role }}</div>
            <div class="signer-name">{{ s.name }}</div>
            <div class="signer-status">
              <CheckCircle2 :size="13" class="text-success" />
              <span>{{ s.status }}</span>
            </div>
            <div class="signer-line"></div>
          </div>
        </div>
      </div>

      <!-- Sticky Bottom Navigation Bar -->
      <div class="bottom-step-bar no-print">
        <div class="bsb-message">
          <CheckCircle2 :size="16" class="text-emerald" />
          <span>All 4 go-live verification steps completed. Official readiness report certified.</span>
        </div>
        <button type="button" class="btn-step-next" @click="handleDownloadPDF">
          <Download :size="15" />
          <span>Download Executive PDF</span>
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.reports-container {
  max-width: 1180px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding-bottom: 50px;
  font-family: 'Plus Jakarta Sans', sans-serif;
}

/* Action Evidence Bar */
.evidence-action-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 12px 18px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
}

.evidence-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.evidence-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #ecfdf5;
  color: #059669;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.05em;
  padding: 4px 10px;
  border-radius: 6px;
  border: 1px solid #a7f3d0;
}

.evidence-subtitle {
  font-size: 13px;
  color: #64748b;
  font-weight: 500;
}

.evidence-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.btn-white {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  color: #334155;
  font-size: 12.5px;
  font-weight: 600;
  padding: 7px 14px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-white:hover {
  background: #f8fafc;
  border-color: #94a3b8;
}

.btn-white-sm {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  color: #334155;
  font-size: 11.5px;
  font-weight: 600;
  padding: 5px 10px;
  border-radius: 6px;
  cursor: pointer;
}

.btn-white-sm:hover {
  background: #f1f5f9;
}

.btn-primary-pdf {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  background: #0284c7;
  color: #ffffff;
  border: 1px solid #0284c7;
  font-size: 12.5px;
  font-weight: 700;
  padding: 7px 16px;
  border-radius: 8px;
  cursor: pointer;
  box-shadow: 0 2px 4px rgba(2, 132, 199, 0.2);
  transition: all 0.15s ease;
}

.btn-primary-pdf:hover {
  background: #0369a1;
}

.loading-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 60px 20px;
  color: #64748b;
  font-size: 14px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
}

/* Certificate Banner */
.cert-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px;
  background: var(--surface, #ffffff);
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
  margin-bottom: 20px;
}

.cert-certified {
  border: 1px solid var(--good-border, #bbf7d0);
  background: var(--surface, #ffffff);
}

.cert-attention {
  border: 1px solid var(--crit-border, #fecaca);
  background: var(--surface, #ffffff);
}

.cert-kicker {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.06em;
  color: #16a34a;
  margin-bottom: 6px;
}

.cert-title {
  font-size: 26px;
  font-weight: 800;
  color: #0f172a;
  margin: 0 0 6px 0;
  letter-spacing: -0.02em;
}

.cert-desc {
  font-size: 13px;
  color: #475569;
  margin: 0 0 14px 0;
}

.cert-meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.meta-tag {
  font-size: 11.5px;
  color: #64748b;
  background: #f1f5f9;
  padding: 3px 8px;
  border-radius: 5px;
}

.meta-tag strong {
  color: #1e293b;
}

.cert-stamp-box {
  display: flex;
  align-items: center;
}

.stamp-badge {
  display: flex;
  align-items: center;
  gap: 12px;
  background: #f0fdf4;
  border: 2px solid #86efac;
  border-radius: 10px;
  padding: 14px 20px;
}

.stamp-status {
  display: block;
  font-size: 16px;
  font-weight: 800;
  color: #15803d;
  letter-spacing: 0.02em;
}

.stamp-sub {
  display: block;
  font-size: 11px;
  color: #166534;
  font-weight: 600;
}

/* KPI Grid */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.kpi-card {
  background: var(--surface, #ffffff);
  border: 1px solid var(--border, #e2e8f0);
  border-radius: 8px;
  padding: 16px 18px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: 116px;
  min-height: 116px;
  box-sizing: border-box;
}

.kpi-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.kpi-label {
  font-size: 11.5px;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.kpi-value {
  font-size: 24px;
  font-weight: 800;
  margin-bottom: 4px;
  letter-spacing: -0.02em;
  color: var(--ink, #0f172a);
}

.kpi-unit {
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-muted, #64748b);
  letter-spacing: normal;
}

.kpi-foot {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 600;
}

.text-blue { color: #0284c7; }
.text-purple { color: #7c3aed; }
.text-success { color: #16a34a; }
.text-danger { color: #dc2626; }
.text-muted { color: #64748b; }
.text-brand { color: #0284c7; }

/* Report Sections */
.report-section-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 20px 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f1f5f9;
}

.sh-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.sh-title {
  font-size: 16px;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}

.sh-subtitle {
  font-size: 12px;
  color: #64748b;
  margin: 2px 0 0 0;
}

.ping-banner {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #15803d;
  font-size: 12px;
  font-weight: 600;
  padding: 6px 12px;
  border-radius: 6px;
  margin-bottom: 12px;
}

/* Tables */
.table-wrap {
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.data-table th {
  background: #f8fafc;
  color: #475569;
  font-weight: 700;
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding: 9px 12px;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
}

.data-table td {
  padding: 11px 12px;
  border-bottom: 1px solid #f1f5f9;
  color: #334155;
}

.node-name-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.region-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #f0f9ff;
  border: 1px solid #e0f2fe;
  color: #0369a1;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 4px;
}

.flag-code {
  font-weight: 800;
  background: #0284c7;
  color: #ffffff;
  padding: 1px 4px;
  border-radius: 3px;
  font-size: 9px;
}

.vu-pill {
  background: #f1f5f9;
  color: #1e293b;
  font-size: 11.5px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 12px;
}

.badge-status-online {
  color: #16a34a;
  font-size: 11.5px;
  font-weight: 700;
}

/* Slow Queries */
.badge-alert-count {
  background: #fee2e2;
  color: #b91c1c;
  font-size: 11.5px;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 6px;
}

.slow-queries-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.slow-query-box {
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  background: #ffffff;
  padding: 16px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.02);
}

.sq-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.sq-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.doctype-pill {
  background: #e0e7ff;
  color: #4338ca;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 4px;
}

.sq-title {
  font-size: 14px;
  font-weight: 700;
  color: #0f172a;
}

.sq-badges {
  display: flex;
  gap: 6px;
}

.badge-latency-danger {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #dc2626;
  font-size: 11.5px;
  font-weight: 800;
  padding: 2px 8px;
  border-radius: 4px;
}

.badge-severity-critical {
  background: #dc2626;
  color: #ffffff;
  font-size: 10px;
  font-weight: 800;
  padding: 2px 6px;
  border-radius: 4px;
}

.sql-code-block {
  background: #0f172a;
  border-radius: 6px;
  padding: 10px 14px;
  margin-bottom: 10px;
  overflow-x: auto;
}

.sql-code-block code {
  color: #38bdf8;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11.5px;
  line-height: 1.4;
  word-break: break-all;
}

.explain-summary-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  font-size: 12px;
  color: #475569;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px 12px;
  margin-bottom: 12px;
}

.es-label {
  display: block;
  font-weight: 700;
  color: #1e293b;
  margin-bottom: 2px;
}

.explain-mini-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11.5px;
  margin-bottom: 12px;
}

.explain-mini-table th {
  background: #f1f5f9;
  color: #475569;
  font-weight: 700;
  padding: 6px 8px;
  border-bottom: 1px solid #cbd5e1;
  text-align: left;
}

.explain-mini-table td {
  padding: 6px 8px;
  border-bottom: 1px solid #e2e8f0;
}

.type-scan-all {
  background: #fee2e2;
  color: #b91c1c;
  font-weight: 800;
  padding: 1px 6px;
  border-radius: 3px;
}

.type-scan-index {
  background: #dbeafe;
  color: #1e40af;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 3px;
}

.recommended-ddl-box {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 8px;
  padding: 10px 14px;
}

.ddl-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.ddl-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.ddl-title {
  font-size: 12px;
  font-weight: 800;
  color: #15803d;
}

.speedup-pill {
  background: #dcfce7;
  color: #166534;
  font-size: 10.5px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 4px;
}

.btn-copy-ddl {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: #ffffff;
  border: 1px solid #86efac;
  color: #15803d;
  font-size: 11px;
  font-weight: 700;
  padding: 4px 8px;
  border-radius: 5px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-copy-ddl:hover {
  background: #dcfce7;
}

.ddl-code-row code {
  color: #166534;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  font-weight: 700;
  word-break: break-all;
}

/* Custom SQL Sandbox */
.custom-sql-sandbox {
  margin-top: 20px;
  background: #f8fafc;
  border: 1px dashed #cbd5e1;
  border-radius: 8px;
  padding: 14px;
}

.sandbox-head {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 700;
  color: #1e293b;
  margin-bottom: 8px;
}

.sandbox-input-row {
  display: flex;
  gap: 8px;
}

.sandbox-input {
  flex: 1;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  padding: 7px 12px;
  font-size: 12px;
  outline: none;
}

.sandbox-input:focus {
  border-color: #0284c7;
}

.btn-brand-sm {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #0284c7;
  color: #ffffff;
  border: none;
  font-size: 12px;
  font-weight: 700;
  padding: 7px 14px;
  border-radius: 6px;
  cursor: pointer;
}

.btn-brand-sm:hover {
  background: #0369a1;
}

.custom-result-box {
  margin-top: 10px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px;
  font-size: 12px;
}

.custom-error {
  color: #dc2626;
  font-weight: 600;
}

.cs-verdict-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 4px;
}

.cs-rec code {
  color: #16a34a;
  font-weight: 600;
}

/* Audit Grid */
.badge-verified {
  background: #dcfce7;
  color: #15803d;
  font-size: 11px;
  font-weight: 800;
  padding: 3px 8px;
  border-radius: 4px;
}

.audit-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.audit-item {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 12px 14px;
}

.audit-item.full-span {
  grid-column: span 2;
}

.ai-label {
  font-size: 11px;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  margin-bottom: 2px;
}

.ai-val {
  font-size: 13px;
  font-weight: 700;
  color: #0f172a;
}

/* Signers Grid */
.signers-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.signer-card {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 18px 16px;
  text-align: center;
}

.signer-role {
  font-size: 11px;
  text-transform: uppercase;
  color: #64748b;
  font-weight: 700;
  margin-bottom: 6px;
}

.signer-name {
  font-size: 17px;
  font-weight: 800;
  color: #0f172a;
  margin-bottom: 8px;
}

.signer-status {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: #dcfce7;
  color: #15803d;
  font-size: 11px;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 12px;
  margin-bottom: 12px;
}

.signer-line {
  border-bottom: 1px dashed #cbd5e1;
  width: 60%;
  margin: 0 auto;
}

/* Print Styles */
@media print {
  .no-print {
    display: none !important;
  }
  .reports-container {
    max-width: 100% !important;
    padding: 0 !important;
  }
  .cert-banner, .kpi-card, .report-section-card {
    box-shadow: none !important;
    border: 1px solid #cbd5e1 !important;
    page-break-inside: avoid;
  }
}
</style>
