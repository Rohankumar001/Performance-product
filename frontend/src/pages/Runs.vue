<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'
import VerdictBadge from '@/components/VerdictBadge.vue'

const runs = ref([])
const loading = ref(true)

async function loadRuns() {
  try {
    loading.value = true
    const list = await api.listRuns()
    if (list) runs.value = list
  } catch (err) {
    console.error(err)
  } finally {
    loading.value = false
  }
}

onMounted(loadRuns)
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1>Performance Runs & Concurrency Tests</h1>
        <p class="muted small" style="margin-top: 4px;">History of all stepped load tests and micro-verification runs</p>
      </div>
      <div>
        <RouterLink to="/load-test" class="btn btn-primary">Start New Run</RouterLink>
      </div>
    </div>

    <div class="card">
      <div v-if="runs.length" class="table-container">
        <table>
          <thead>
            <tr>
              <th>Run ID</th>
              <th>Scenario</th>
              <th>Status</th>
              <th>Peak Users</th>
              <th>Breaking Point</th>
              <th>First Failing Resource</th>
              <th>Started On</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in runs" :key="r.name">
              <td><strong>{{ r.name }}</strong></td>
              <td>{{ r.scenario }}</td>
              <td><VerdictBadge :verdict="r.status" /></td>
              <td>{{ r.peak_users_reached || 0 }} users</td>
              <td>
                <span v-if="r.breaking_point_users" style="color: #ef4444; font-weight: 600;">
                  {{ r.breaking_point_users }} users
                </span>
                <span v-else style="color: #10b981;">None (Safe)</span>
              </td>
              <td>{{ r.first_failing_resource || 'None' }}</td>
              <td>{{ r.started_on ? r.started_on.slice(0, 16) : '—' }}</td>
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
        No test runs recorded. Click "Start New Run" to run a stepped load test.
      </div>
    </div>
  </div>
</template>

