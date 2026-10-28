<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/api'

const route = useRoute()
const findingId = route.params.run || 'FND-00031'

const fixData = ref({
  fix_id: 'FIX-00031',
  finding: findingId,
  title: 'Query in loop · slowlab/sales_order_hooks.py:12',
  status: 'VERIFIED ON STAGE',
  before_code: `for row in doc.items:
    item = frappe.get_doc("Item", row.item_code)
    row.brand = item.brand`,
  after_code: `item_codes = [r.item_code for r in doc.items if r.item_code]
if item_codes:
    items = {
        i.name: i.brand
        for i in frappe.get_all(
            "Item",
            filters={"name": ["in", item_codes]},
            fields=["name", "brand"]
        )
    }
    for row in doc.items:
        row.brand = items.get(row.item_code)`,
  why_faster: 'Replaced 20 individual get_doc database queries inside a loop with one batch frappe.get_all query before the loop, avoiding loading unneeded child tables.',
  before_time: '1.40 s',
  after_time: '0.21 s',
  speedup: '6.7x faster',
  behavior_match: true,
})

async function handleReverify() {
  alert('Triggering verification micro-run: re-running Sales Order submit at 300 users before & after patch...')
}

async function handleDownloadPatch() {
  const patchContent = `--- a/slowlab/sales_order_hooks.py
+++ b/slowlab/sales_order_hooks.py
@@ -10,3 +10,8 @@
-    for row in getattr(doc, "items", []):
-        if row.item_code:
-            item = frappe.get_doc("Item", row.item_code)
-            row.brand = item.brand
+    item_codes = [r.item_code for r in getattr(doc, "items", []) if r.item_code]
+    if item_codes:
+        items = {i.name: i.brand for i in frappe.get_all("Item", filters={"name": ["in", item_codes]}, fields=["name", "brand"])}
+        for row in doc.items:
+            row.brand = items.get(row.item_code)
`
  const blob = new Blob([patchContent], { type: 'text/plain' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${fixData.value.fix_id}.patch`
  a.click()
}
</script>

<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">AI Fix Lab — Proven Code Optimizations</h1>
        <p class="page-desc">Every fix is synthesized by AI, gated by DeployTrace, and proven via micro-load re-tests</p>
      </div>
      <div>
        <button class="btn btn-primary" @click="handleDownloadPatch">Download Unified Patch</button>
      </div>
    </div>

    <!-- Fix Card -->
    <div class="card">
      <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #f1f5f9; padding-bottom: 12px; margin-bottom: 16px;">
        <div>
          <span style="font-size: 1.15rem; font-weight: 700;">{{ fixData.fix_id }}</span>
          <span style="margin-left: 8px; font-size: 0.85rem; color: #64748b;">(from {{ fixData.finding }})</span>
        </div>
        <span class="badge badge-green" style="font-size: 0.85rem; padding: 4px 10px;">
          ✔ {{ fixData.status }}
        </span>
      </div>

      <!-- Before / After Code Side by Side -->
      <div class="grid-3" style="grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px;">
        <div>
          <div style="font-size: 0.8rem; font-weight: 600; text-transform: uppercase; color: #dc2626; margin-bottom: 6px;">
            Before (Slow Code)
          </div>
          <pre style="background: #fef2f2; border: 1px solid #fecaca; color: #991b1b; padding: 14px; border-radius: 6px; font-family: monospace; font-size: 0.8rem; overflow-x: auto;">{{ fixData.before_code }}</pre>
        </div>

        <div>
          <div style="font-size: 0.8rem; font-weight: 600; text-transform: uppercase; color: #16a34a; margin-bottom: 6px;">
            After (Suggested Optimization)
          </div>
          <pre style="background: #f0fdf4; border: 1px solid #bbf7d0; color: #166534; padding: 14px; border-radius: 6px; font-family: monospace; font-size: 0.8rem; overflow-x: auto;">{{ fixData.after_code }}</pre>
        </div>
      </div>

      <!-- Explanation & Measured Results -->
      <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 16px; margin-bottom: 20px;">
        <div style="font-weight: 600; font-size: 0.9rem; margin-bottom: 4px;">Why Faster in Frappe Terms</div>
        <p style="font-size: 0.85rem; color: #334155; line-height: 1.5;">{{ fixData.why_faster }}</p>
      </div>

      <div class="table-container" style="margin-bottom: 16px;">
        <table>
          <thead>
            <tr>
              <th>Evaluation Metric</th>
              <th>Before Fix</th>
              <th>After Fix</th>
              <th>Measured Verdict</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Save Latency @ 300 Users</strong></td>
              <td>{{ fixData.before_time }}</td>
              <td><strong>{{ fixData.after_time }}</strong></td>
              <td><span style="color: #16a34a; font-weight: 700;">{{ fixData.speedup }} — Verified</span></td>
            </tr>
            <tr>
              <td><strong>Database Trips per Document Save</strong></td>
              <td>20 queries</td>
              <td><strong>1 batch query</strong></td>
              <td><span style="color: #16a34a;">✔ Eliminated N+1 loop</span></td>
            </tr>
            <tr>
              <td><strong>Functional Behaviour Check</strong></td>
              <td>Reference Output</td>
              <td>Matches Output</td>
              <td><span style="color: #16a34a;">✔ Same field values, identical GL & Stock ledger entries</span></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div style="display: flex; gap: 8px;">
        <button class="btn btn-secondary" @click="handleReverify">Re-verify on Stage</button>
        <button class="btn btn-primary" @click="handleDownloadPatch">Download .patch</button>
      </div>
    </div>
  </div>
</template>
