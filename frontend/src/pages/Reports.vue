<script setup>
import { ref } from 'vue'

const report = ref({
  verdict: 'GO UP TO 450 CONCURRENT USERS',
  company: 'Acme Industries Pvt Ltd',
  target_users: 2000,
  stage_safe_users: 450,
  conditions: [
    'Apply the production capacity plan (3 app servers + 1 DB server + 1 report replica) and run verification before go-live.',
    'Close the Review finding on Naming series lock held across commit in Sales Invoice.',
  ],
  improvements: [
    { title: 'Sales Order save + submit', before: '1.90 s', after: '0.64 s', speedup: '2.9x faster', label: 'VERIFIED' },
    { title: 'GST Tax Invoice PDF download', before: '3.60 s', after: '1.10 s', speedup: '3.3x faster', label: 'VERIFIED' },
    { title: 'Stock Ledger full-table scan', before: '4.80 s', after: '0.18 s', speedup: '26x faster', label: 'VERIFIED' },
  ],
  open_risks: '0 Critical · 1 Review · 3 Low',
})

function handleDownloadPDF() {
  window.print()
}
</script>

<template>
  <div class="reports-page">
    <div class="evidence-bar" style="justify-content: space-between;">
      <div style="display: flex; gap: 16px;">
        <div class="evidence-tag">
          <span class="tag-verified">VERIFIED</span>
          <span class="tag-subtext">production readiness certificate</span>
        </div>
      </div>
      <button class="btn-blue" @click="handleDownloadPDF">Download Branded PDF</button>
    </div>

    <!-- Executive Sign-off Banner -->
    <div class="ui-card verdict-banner">
      <div class="card-title-row">
        <div>
          <div class="tag-verified" style="display: inline-block; margin-bottom: 6px;">OFFICIAL READINESS CERTIFICATE</div>
          <div style="font-size: 26px; font-weight: 800; color: #15803d; line-height: 1.2;">
            {{ report.verdict }}
          </div>
          <p style="font-size: 12px; color: #334155; margin-top: 6px;">
            Audited Stage Site: <strong>erp-stage.acme.local</strong> · Run #14 (Month-end close)
          </p>
        </div>
        <span class="badge-verified" style="font-size: 12px; padding: 4px 10px;">STAGE SAFE</span>
      </div>

      <!-- Pre-conditions -->
      <div class="conditions-box">
        <div style="font-weight: 700; font-size: 12px; color: #92400e; margin-bottom: 6px;">
          Mandatory Pre-Go-Live Conditions
        </div>
        <ol style="margin-left: 18px; font-size: 11px; color: #78350f; line-height: 1.5;">
          <li v-for="(c, i) in report.conditions" :key="i">{{ c }}</li>
        </ol>
      </div>

      <!-- Improvements -->
      <div style="margin-top: 14px;">
        <div class="card-title" style="margin-bottom: 8px;">Measured Performance Improvements</div>
        <table class="report-table">
          <thead>
            <tr>
              <th>CRITICAL WORKFLOW</th>
              <th>BEFORE FIXES</th>
              <th>AFTER FIXES</th>
              <th>MEASURED SPEEDUP</th>
              <th style="text-align: right;">STATUS</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="imp in report.improvements" :key="imp.title">
              <td style="font-weight: 600; color: #1e293b;">{{ imp.title }}</td>
              <td style="color: #dc2626;">{{ imp.before }}</td>
              <td style="color: #16a34a; font-weight: 600;">{{ imp.after }}</td>
              <td style="font-weight: 600; color: #2563eb;">{{ imp.speedup }}</td>
              <td style="text-align: right;"><span class="badge-verified">{{ imp.label }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<style scoped>
.reports-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
  max-width: 1100px;
  margin: 0 auto;
}

.verdict-banner {
  border-left: 4px solid #16a34a;
  background: #ffffff;
  padding: 24px;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.conditions-box {
  background-color: #fefce8;
  border: 1px solid #fef08a;
  border-radius: 8px;
  padding: 14px 18px;
  margin: 18px 0;
}

.report-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.report-table th {
  padding: 10px 12px;
  font-weight: 700;
  font-size: 11.5px;
  color: #64748b;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
  letter-spacing: 0.04em;
}

.report-table td {
  padding: 11px 12px;
  border-bottom: 1px solid #f1f5f9;
}
</style>
