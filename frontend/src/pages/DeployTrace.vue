<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'
import VerdictBadge from '@/components/VerdictBadge.vue'

const refreshing = ref(false)
const report = ref({
  overall: 'Green',
  apps: [],
})

async function loadDeployTrace() {
  try {
    const res = await api.getDeployTrace()
    if (res) report.value = res
  } catch (err) {
    console.error(err)
  }
}

async function triggerRefresh() {
  try {
    refreshing.value = true
    const res = await api.refreshDeployTrace()
    if (res) report.value = res
  } catch (err) {
    alert(err.message)
  } finally {
    refreshing.value = false
  }
}

onMounted(loadDeployTrace)
</script>

<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">DeployTrace — Is the Code Actually Live?</h1>
        <p class="page-desc">Verifies whether git commits, database migrations, worker reloads, and asset builds are truly running on stage</p>
      </div>
      <div>
        <button class="btn btn-primary" :disabled="refreshing" @click="triggerRefresh">
          {{ refreshing ? 'Checking Environment...' : 'Refresh Status' }}
        </button>
      </div>
    </div>

    <!-- Status banner -->
    <div
      class="card"
      :style="{
        borderColor: report.overall === 'Green' ? '#86efac' : report.overall === 'Amber' ? '#fde047' : '#fca5a5',
        backgroundColor: report.overall === 'Green' ? '#f0fdf4' : report.overall === 'Amber' ? '#fefce8' : '#fef2f2'
      }"
    >
      <div style="display: flex; justify-content: space-between; align-items: center;">
        <div>
          <span style="font-size: 1.1rem; font-weight: 700;">Overall Status: </span>
          <VerdictBadge :verdict="report.overall" />
          <p style="font-size: 0.85rem; color: #475569; margin-top: 4px;">
            <span v-if="report.overall === 'Green'">All bench applications are live and fully synchronized. Load tests are permitted.</span>
            <span v-else>One or more apps have pending restarts or migrations. Load tests are blocked until all apps are green.</span>
          </p>
        </div>
      </div>
    </div>

    <!-- App Status Grid -->
    <div class="card">
      <div class="table-container">
        <table>
          <thead>
            <tr>
              <th>App</th>
              <th>Commit</th>
              <th>Pulled</th>
              <th>Web Reloaded</th>
              <th>Workers Reloaded</th>
              <th>Migrated</th>
              <th>Assets Built</th>
              <th>Remediation Fix</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="app in report.apps" :key="app.app">
              <td><strong>{{ app.app }}</strong></td>
              <td><code>{{ (app.head_commit || '').slice(0, 8) }}</code></td>
              <td><span :style="{ color: app.code_pulled ? '#16a34a' : '#dc2626' }">{{ app.code_pulled ? '✔' : '✖' }}</span></td>
              <td><span :style="{ color: app.code_loaded_web ? '#16a34a' : '#dc2626' }">{{ app.code_loaded_web ? '✔' : '✖' }}</span></td>
              <td><span :style="{ color: app.code_loaded_workers ? '#16a34a' : '#dc2626' }">{{ app.code_loaded_workers ? '✔' : '✖' }}</span></td>
              <td><span :style="{ color: app.migrated ? '#16a34a' : '#dc2626' }">{{ app.migrated ? '✔' : '✖' }}</span></td>
              <td><span :style="{ color: app.assets_built ? '#16a34a' : '#dc2626' }">{{ app.assets_built ? '✔' : '✖' }}</span></td>
              <td>
                <code v-if="app.fix_command" style="background: #fee2e2; color: #991b1b; padding: 2px 6px; border-radius: 4px;">
                  {{ app.fix_command }}
                </code>
                <span v-else style="color: #16a34a; font-weight: 500;">In Sync</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
