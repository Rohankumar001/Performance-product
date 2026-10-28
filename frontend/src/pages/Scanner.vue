<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'
import SeverityTag from '@/components/SeverityTag.vue'

const scanning = ref(false)
const scanItems = ref([])
const riskMap = ref([])

async function loadScanData() {
  try {
    const res = await api.getScan()
    if (res && res.items) {
      scanItems.value = res.items
    }
    const rm = await api.getRiskMap()
    if (rm) {
      riskMap.value = rm
    }
  } catch (err) {
    console.error(err)
  }
}

async function triggerScan() {
  try {
    scanning.value = true
    const res = await api.runScan()
    if (res && res.items) {
      scanItems.value = res.items
    }
    const rm = await api.getRiskMap()
    if (rm) {
      riskMap.value = rm
    }
  } catch (err) {
    alert(err.message)
  } finally {
    scanning.value = false
  }
}

onMounted(loadScanData)
</script>

<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">Customization Scanner & Module Risk Map</h1>
        <p class="page-desc">Pre-test static analysis of Server/Client scripts, custom fields, reports, and hooks</p>
      </div>
      <div>
        <button class="btn btn-primary" :disabled="scanning" @click="triggerScan">
          {{ scanning ? 'Scanning System...' : 'Run Full Scan' }}
        </button>
      </div>
    </div>

    <!-- Module Risk Map Table -->
    <div class="card">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
        <div>
          <h2 style="font-size: 1.1rem; font-weight: 600;">Module Risk Heatmap</h2>
          <p style="font-size: 0.8rem; color: #64748b;">
            Risk score = 30% customization + 25% tx volume + 15% child rows + 15% hooks + 15% finding weight
          </p>
        </div>
        <RouterLink to="/scenarios" class="btn btn-secondary">
          Build Scenario from Top Risks
        </RouterLink>
      </div>

      <div class="table-container">
        <table>
          <thead>
            <tr>
              <th>DocType</th>
              <th>Module</th>
              <th>Custom Depth</th>
              <th>Tx Volume</th>
              <th>Child Rows</th>
              <th>Hooks</th>
              <th>Risk Score</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in riskMap" :key="r.ref_doctype">
              <td><strong>{{ r.ref_doctype }}</strong></td>
              <td>{{ r.module }}</td>
              <td>{{ r.customization_depth }}</td>
              <td>{{ r.transaction_volume }}</td>
              <td>{{ r.avg_child_rows }}</td>
              <td>{{ r.hook_count }}</td>
              <td>
                <span
                  class="badge"
                  :class="{
                    'badge-red': r.risk_score >= 70,
                    'badge-amber': r.risk_score >= 40 && r.risk_score < 70,
                    'badge-gray': r.risk_score < 40,
                  }"
                >
                  {{ r.risk_score }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Detected Scan Items -->
    <div class="card">
      <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">
        Detected Anti-Patterns ({{ scanItems.length }})
      </h2>
      <div v-if="scanItems.length" class="table-container">
        <table>
          <thead>
            <tr>
              <th>Rule ID</th>
              <th>Severity</th>
              <th>Source Component</th>
              <th>Location</th>
              <th>Issue Description</th>
              <th>Remediation Advice</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(item, idx) in scanItems" :key="idx">
              <td><code>{{ item.rule_id }}</code></td>
              <td><SeverityTag :severity="item.severity" /></td>
              <td><strong>{{ item.source_type }}</strong>: {{ item.source_name || item.app }}</td>
              <td><code>{{ item.file_path }}:{{ item.line_no }}</code></td>
              <td>{{ item.message }}</td>
              <td style="color: #475569;">{{ item.suggested_test_action }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else style="padding: 24px; text-align: center; color: #64748b;">
        No issues detected yet. Click "Run Full Scan" to inspect installed apps and database customizations.
      </div>
    </div>
  </div>
</template>
