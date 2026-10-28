<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'
import VerdictBadge from '@/components/VerdictBadge.vue'
import EvidenceLabel from '@/components/EvidenceLabel.vue'

const report = ref({
  verdict: 'Go with conditions',
  company: 'Acme Industries Pvt Ltd',
  target_users: 600,
  stage_safe_users: 240,
  conditions: [
    'Apply the production capacity plan (3 app servers + 1 DB server) and run verification before go-live.',
    'Close the High finding on Sales Invoice index (owner: Dev, due 26 Sep).',
  ],
  improvements: [
    { title: 'Sales Order save + submit', before: '1.40 s', after: '0.21 s', speedup: '6.7x faster' },
    { title: 'GST Tax Invoice PDF download', before: '3.60 s', after: '1.10 s', speedup: '3.3x faster' },
  ],
  open_risks: '0 Critical · 1 High · 4 Medium',
})

async function handleDownloadPDF() {
  window.print()
}
</script>

<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">Go-Live Readiness Report</h1>
        <p class="page-desc">Executive sign-off report for business stakeholders, Project Managers, and IT Directors</p>
      </div>
      <div>
        <button class="btn btn-primary" @click="handleDownloadPDF">Download Branded PDF</button>
      </div>
    </div>

    <!-- Executive Sign-off Banner -->
    <div class="card" style="border-top: 4px solid #f59e0b;">
      <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px;">
        <div>
          <div style="font-size: 0.85rem; color: #64748b; font-weight: 600; text-transform: uppercase;">Executive Verdict</div>
          <div style="font-size: 1.8rem; font-weight: 800; color: #b45309; margin-top: 4px;">
            {{ report.verdict.toUpperCase() }}
          </div>
          <p style="font-size: 0.9rem; color: #334155; margin-top: 6px;">
            Target: <strong>{{ report.target_users }} peak concurrent users</strong> · Stage verified safe: <strong>{{ report.stage_safe_users }} users</strong>
          </p>
        </div>
        <VerdictBadge :verdict="report.verdict" />
      </div>

      <!-- Conditions List -->
      <div style="background: #fefce8; border: 1px solid #fef08a; border-radius: 6px; padding: 16px; margin-bottom: 20px;">
        <h3 style="font-size: 0.95rem; font-weight: 700; color: #854d0e; margin-bottom: 8px;">Mandatory Pre-Go-Live Conditions</h3>
        <ol style="margin-left: 20px; font-size: 0.875rem; color: #713f12; line-height: 1.6;">
          <li v-for="(c, i) in report.conditions" :key="i">{{ c }}</li>
        </ol>
      </div>

      <!-- Proven Improvements Table -->
      <h3 style="font-size: 1rem; font-weight: 700; margin-bottom: 12px;">Performance Improvements Proven on Stage</h3>
      <div class="table-container" style="margin-bottom: 20px;">
        <table>
          <thead>
            <tr>
              <th>Business Flow</th>
              <th>Initial Measured Latency</th>
              <th>Post-Fix Measured Latency</th>
              <th>Proven Speedup</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(imp, i) in report.improvements" :key="i">
              <td><strong>{{ imp.title }}</strong></td>
              <td>{{ imp.before }}</td>
              <td><strong>{{ imp.after }}</strong></td>
              <td><span style="color: #16a34a; font-weight: 700;">✔ {{ imp.speedup }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Open Risks & Sign-off Block -->
      <div class="grid-3" style="grid-template-columns: 1fr 1fr; border-top: 1px solid #f1f5f9; padding-top: 20px;">
        <div>
          <div style="font-size: 0.8rem; font-weight: 600; color: #64748b; text-transform: uppercase;">Remaining Open Risks</div>
          <div style="font-size: 1rem; font-weight: 600; color: #0f172a; margin-top: 4px;">{{ report.open_risks }}</div>
        </div>
        <div style="text-align: right;">
          <div style="font-size: 0.8rem; font-weight: 600; color: #64748b; text-transform: uppercase;">Technical Sign-off</div>
          <div style="font-size: 0.9rem; font-weight: 600; color: #0f172a; margin-top: 4px;">Tridots Tech Performance QA Lead</div>
        </div>
      </div>
    </div>
  </div>
</template>
