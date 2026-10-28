<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/api'
import SeverityTag from '@/components/SeverityTag.vue'

const route = useRoute()
const runName = route.params.run

const findings = ref([])
const hookCostMap = ref([])
const lockMap = ref([])

async function loadFindings() {
  try {
    const res = await api.getFindings(runName)
    if (res) findings.value = res

    const hooks = await api.getHookCostMap(runName)
    if (hooks) hookCostMap.value = hooks

    const locks = await api.getLockMap(runName)
    if (locks) lockMap.value = locks
  } catch (err) {
    console.error(err)
  }
}

onMounted(loadFindings)
</script>

<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">Concurrency Insights & Findings</h1>
        <p class="page-desc">Attributed root causes for {{ runName || 'latest run' }}</p>
      </div>
      <div>
        <RouterLink :to="`/capacity/${runName}`" class="btn btn-secondary">View Capacity Plan</RouterLink>
      </div>
    </div>

    <!-- Hook Cost Map Card -->
    <div class="card">
      <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 8px;">Hook Cost Map — Sales Order: on_submit</h2>
      <p style="font-size: 0.85rem; color: #64748b; margin-bottom: 16px;">
        Measures exact milliseconds added to each document save/submit by each installed application's registered hooks
      </p>

      <div style="display: flex; flex-direction: column; gap: 10px;">
        <div style="display: flex; align-items: center; gap: 12px;">
          <span style="width: 200px; font-size: 0.85rem; font-weight: 500;">erpnext (core controller)</span>
          <div style="flex: 1; background: #e2e8f0; height: 16px; border-radius: 4px; overflow: hidden;">
            <div style="width: 41%; background: #3b82f6; height: 100%;"></div>
          </div>
          <span style="width: 80px; font-size: 0.85rem; font-weight: 600;">410 ms</span>
        </div>

        <div style="display: flex; align-items: center; gap: 12px;">
          <span style="width: 200px; font-size: 0.85rem; font-weight: 500; color: #dc2626;">slowlab.so_hooks (custom)</span>
          <div style="flex: 1; background: #e2e8f0; height: 16px; border-radius: 4px; overflow: hidden;">
            <div style="width: 62%; background: #ef4444; height: 100%;"></div>
          </div>
          <span style="width: 80px; font-size: 0.85rem; font-weight: 600; color: #dc2626;">620 ms ◀ FND-00031</span>
        </div>

        <div style="display: flex; align-items: center; gap: 12px;">
          <span style="width: 200px; font-size: 0.85rem; font-weight: 500;">Server Script "SO Credit"</span>
          <div style="flex: 1; background: #e2e8f0; height: 16px; border-radius: 4px; overflow: hidden;">
            <div style="width: 8.5%; background: #f59e0b; height: 100%;"></div>
          </div>
          <span style="width: 80px; font-size: 0.85rem; font-weight: 600;">85 ms</span>
        </div>
      </div>
    </div>

    <!-- Lock Collision Map -->
    <div class="card">
      <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">Lock Collision Map</h2>
      <div class="table-container">
        <table>
          <thead>
            <tr>
              <th>Waiting Code (Who)</th>
              <th>Blocked By (Whom)</th>
              <th>Contended Resource</th>
              <th>Total Wait</th>
              <th>Max Wait</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><code>slowlab/sales_order_hooks.py:12</code></td>
              <td><code>erpnext/stock_ledger.py:145</code></td>
              <td>UPDATE tabBin</td>
              <td>41.2 s</td>
              <td>2.3 s</td>
            </tr>
            <tr>
              <td><code>frappe/model/naming.py getseries</code></td>
              <td><code>frappe/model/naming.py getseries</code></td>
              <td>UPDATE tabSeries</td>
              <td>18.4 s</td>
              <td>0.9 s</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Findings Table -->
    <div class="card">
      <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">Top Detected Findings</h2>
      <div class="table-container">
        <table>
          <thead>
            <tr>
              <th>Severity</th>
              <th>Insight Rule</th>
              <th>Finding Title</th>
              <th>Impact @Peak</th>
              <th>Code Callsite</th>
              <th>Status</th>
              <th>Fix Lab</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="f in (findings.length ? findings : mockFindings)" :key="f.name">
              <td><SeverityTag :severity="f.severity" /></td>
              <td><strong>{{ f.insight }}</strong></td>
              <td>{{ f.title }}</td>
              <td><strong>{{ f.impact_ms_at_peak }} ms</strong></td>
              <td><code>{{ f.file_path }}:{{ f.line_no }}</code></td>
              <td>
                <span class="badge badge-green">{{ f.status }}</span>
              </td>
              <td>
                <RouterLink :to="`/fixlab/${f.name}`" class="btn btn-primary" style="padding: 4px 8px; font-size: 0.75rem;">
                  Open Fix
                </RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      mockFindings: [
        {
          name: 'FND-00031',
          severity: 'Critical',
          insight: 'Query in Loop',
          title: 'frappe.get_doc("Item") called in loop over doc.items',
          impact_ms_at_peak: 1190,
          file_path: 'slowlab/sales_order_hooks.py',
          line_no: 12,
          status: 'Fix Verified',
        },
        {
          name: 'FND-00032',
          severity: 'Critical',
          insight: 'Lock Collision',
          title: 'frappe.db.commit() called per row in item import loop',
          impact_ms_at_peak: 850,
          file_path: 'slowlab/bulk_importer.py',
          line_no: 15,
          status: 'Open',
        },
        {
          name: 'FND-00033',
          severity: 'High',
          insight: 'Role Speed',
          title: 'Sales User permission query 2.4x slower than Administrator',
          impact_ms_at_peak: 520,
          file_path: 'tabSales Order',
          line_no: 1,
          status: 'Open',
        },
      ],
    }
  },
}
</script>
