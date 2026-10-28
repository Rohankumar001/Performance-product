<script setup>
import { ref } from 'vue'

const fixData = ref({
  fix_id: 'FIX-00031',
  finding: 'FND-00031',
  title: 'frappe.get_doc inside a loop on Sales Order validate',
  location: 'acme_custom/sales_order.py:141 · 28 queries per save',
  status: 'VERIFIED',
  before_code: `# Before Fix: individual DB queries inside iteration
for row in doc.items:
    item = frappe.get_doc("Item", row.item_code)
    row.brand = item.brand`,
  after_code: `# After Fix: batched pre-fetch before loop
item_codes = [r.item_code for r in doc.items if r.item_code]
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
  why_faster: 'Replaced 28 individual get_doc database queries inside a loop with one batched frappe.get_all query before the loop, avoiding loading unneeded child tables and round-trip query overhead.',
  before_time: '1.40 s',
  after_time: '0.21 s',
  speedup: '6.7x faster',
  behavior_match: true,
})

function handleDownloadPatch() {
  const patchContent = `--- a/acme_custom/sales_order.py
+++ b/acme_custom/sales_order.py
@@ -141,3 +141,8 @@
-    for row in doc.items:
-        item = frappe.get_doc("Item", row.item_code)
-        row.brand = item.brand
+    item_codes = [r.item_code for r in doc.items if r.item_code]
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
  <div class="fixlab-page">
    <!-- Top Action Row -->
    <div class="evidence-bar" style="justify-content: space-between;">
      <div style="display: flex; gap: 16px;">
        <div class="evidence-tag">
          <span class="tag-verified">VERIFIED</span>
          <span class="tag-subtext">confirmed on a 320 user micro-run</span>
        </div>
      </div>
      <button class="btn-blue" @click="handleDownloadPatch">Download Unified Patch</button>
    </div>

    <!-- Main Card -->
    <div class="ui-card">
      <div class="card-title-row">
        <div>
          <div class="card-title">{{ fixData.fix_id }} — {{ fixData.title }}</div>
          <div class="card-subtitle">{{ fixData.location }}</div>
        </div>
        <span class="badge-verified">{{ fixData.status }}</span>
      </div>

      <!-- Diff Comparison -->
      <div class="code-diff-grid">
        <div class="diff-block">
          <div class="diff-header diff-before-header">Before Fix</div>
          <pre class="code-box">{{ fixData.before_code }}</pre>
        </div>
        <div class="diff-block">
          <div class="diff-header diff-after-header">Synthesized Fix</div>
          <pre class="code-box">{{ fixData.after_code }}</pre>
        </div>
      </div>

      <!-- Why Faster -->
      <div class="why-faster-box">
        <strong>Why it's faster:</strong> {{ fixData.why_faster }}
      </div>

      <!-- Verification Metrics -->
      <div class="verification-stats">
        <div class="stat-col">
          <span class="stat-label">Before Fix (p95)</span>
          <span class="stat-val red-text">{{ fixData.before_time }}</span>
        </div>
        <div class="stat-col">
          <span class="stat-label">After Fix (p95)</span>
          <span class="stat-val green-text">{{ fixData.after_time }}</span>
        </div>
        <div class="stat-col">
          <span class="stat-label">Measured Speedup</span>
          <span class="stat-val blue-text">{{ fixData.speedup }}</span>
        </div>
        <div class="stat-col">
          <span class="stat-label">Semantics & Behavior</span>
          <span class="stat-val green-text">100% Match</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.fixlab-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.code-diff-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin: 14px 0;
}

.diff-block {
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  overflow: hidden;
}

.diff-header {
  padding: 6px 12px;
  font-size: 11px;
  font-weight: 700;
}

.diff-before-header {
  background-color: #fef2f2;
  color: #991b1b;
  border-bottom: 1px solid #fecaca;
}

.diff-after-header {
  background-color: #f0fdf4;
  color: #166534;
  border-bottom: 1px solid #bbf7d0;
}

.code-box {
  padding: 12px;
  font-family: ui-monospace, SFMono-Regular, monospace;
  font-size: 11px;
  line-height: 1.5;
  background-color: #fafbfc;
  color: #1e293b;
  white-space: pre-wrap;
  min-height: 140px;
}

.why-faster-box {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px 14px;
  font-size: 12px;
  color: #334155;
  margin-bottom: 14px;
}

.verification-stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  padding-top: 12px;
  border-top: 1px solid #f1f5f9;
}

.stat-col {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.stat-label {
  font-size: 10px;
  color: #64748b;
  font-weight: 500;
}

.stat-val {
  font-size: 16px;
  font-weight: 700;
}

.red-text { color: #dc2626; }
.green-text { color: #16a34a; }
.blue-text { color: #2563eb; }
</style>
