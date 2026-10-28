<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'
import KpiTile from '@/components/KpiTile.vue'
import VerdictBadge from '@/components/VerdictBadge.vue'

const loading = ref(true)
const overview = ref({
  total_runs: 0,
  last_verdict: 'Go with conditions',
  deploytrace_status: 'Green',
  open_critical_findings: 0,
  recent_runs: [],
  environments: [],
})

async function loadData() {
  try {
    loading.value = true
    const data = await api.getOverview()
    if (data) overview.value = data
  } catch (err) {
    console.error(err)
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">Performance Intelligence Overview</h1>
        <p class="page-desc">Pre-go-live readiness, concurrency verification, and server sizing</p>
      </div>
      <div>
        <RouterLink to="/runs" class="btn btn-primary">Start New Run</RouterLink>
      </div>
    </div>

    <!-- Top KPI Grid -->
    <div class="grid-4" style="margin-bottom: 24px;">
      <KpiTile
        title="Last Go-Live Verdict"
        :value="overview.last_verdict"
        subtitle="Based on latest validated run"
      />
      <KpiTile
        title="DeployTrace Status"
        :value="overview.deploytrace_status"
        :subtitle="overview.deploytrace_status === 'Green' ? 'All bench apps synced' : 'Action required'"
        :status="overview.deploytrace_status === 'Green' ? 'normal' : 'danger'"
      />
      <KpiTile
        title="Open Critical Risks"
        :value="overview.open_critical_findings"
        subtitle="Must resolve before production"
        :status="overview.open_critical_findings > 0 ? 'danger' : 'normal'"
      />
      <KpiTile
        title="Total Load Runs"
        :value="overview.total_runs"
        subtitle="Across all stage environments"
      />
    </div>

    <!-- Active Environments & Recent Runs -->
    <div class="grid-3" style="grid-template-columns: 2fr 1fr;">
      <div class="card">
        <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">Recent Performance Runs</h2>
        <div v-if="overview.recent_runs && overview.recent_runs.length" class="table-container">
          <table>
            <thead>
              <tr>
                <th>Run ID</th>
                <th>Scenario</th>
                <th>Peak Users</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in overview.recent_runs" :key="r.name">
                <td><strong>{{ r.name }}</strong></td>
                <td>{{ r.scenario }}</td>
                <td>{{ r.peak_users_reached || 0 }} users</td>
                <td><VerdictBadge :verdict="r.status" /></td>
                <td>
                  <RouterLink :to="`/runs/${r.name}`" class="btn btn-secondary" style="padding: 4px 8px; font-size: 0.75rem;">
                    View Live
                  </RouterLink>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-else style="padding: 24px; text-align: center; color: #64748b;">
          No load test runs recorded yet. Start by creating a Scenario.
        </div>
      </div>

      <div class="card">
        <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">Stage Environments</h2>
        <div v-if="overview.environments && overview.environments.length">
          <div
            v-for="env in overview.environments"
            :key="env.name"
            style="padding: 12px 0; border-bottom: 1px solid #f1f5f9;"
          >
            <div style="font-weight: 600; font-size: 0.9rem;">{{ env.site_url }}</div>
            <div style="font-size: 0.75rem; color: #64748b; margin-top: 4px;">
              {{ env.environment_type }} · {{ env.frappe_version || 'Frappe v16' }}
            </div>
            <div style="margin-top: 6px;">
              <VerdictBadge :verdict="env.preflight_status || 'Passed'" />
            </div>
          </div>
        </div>
        <div v-else style="color: #64748b; font-size: 0.875rem;">
          Current Stage Site: <strong>pp.localhost</strong>
        </div>
      </div>
    </div>
  </div>
</template>
