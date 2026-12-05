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
  <div class="page-shell">
    <div class="page">
      <div class="page-head">
        <div>
          <h1>Test runs</h1>
          <p>History of load tests and verification runs executed against your test sites.</p>
        </div>
        <div class="head-actions">
          <button type="button" class="btn btn-secondary" :disabled="loading" @click="loadRuns">
            {{ loading ? 'Refreshing...' : 'Refresh' }}
          </button>
          <RouterLink to="/load-test" class="btn btn-primary">New load test</RouterLink>
        </div>
      </div>

      <section class="card">
        <div class="card-head row">
          <div>
            <h2>Recorded runs</h2>
            <p>Click a run to inspect step metrics or open its go-live report.</p>
          </div>
          <span class="badge badge-gray">{{ runs.length }} total</span>
        </div>

        <div v-if="runs.length" style="overflow-x: auto;">
          <table class="table">
            <thead>
              <tr>
                <th>Run ID</th>
                <th>Scenario</th>
                <th>Status</th>
                <th class="r">Peak users</th>
                <th>Breaking point</th>
                <th>Started</th>
                <th class="r">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in runs" :key="r.name">
                <td class="mono" style="font-weight: 500;">{{ r.name }}</td>
                <td>{{ r.scenario || 'Load Test' }}</td>
                <td><VerdictBadge :verdict="r.status || 'Completed'" /></td>
                <td class="num r">{{ r.peak_users_reached || 0 }}</td>
                <td>
                  <span v-if="r.breaking_point_users" class="badge badge-red">
                    {{ r.breaking_point_users }} users
                  </span>
                  <span v-else class="small muted">None</span>
                </td>
                <td class="mono small muted">{{ r.started_on ? r.started_on.slice(0, 16) : '—' }}</td>
                <td class="r nowrap">
                  <RouterLink :to="`/runs/${r.name}`" class="btn btn-secondary btn-sm">
                    Details
                  </RouterLink>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-else class="card-body" style="text-align: center; padding: 48px 20px;">
          <p class="muted">{{ loading ? 'Loading test runs...' : 'No test runs recorded yet. Configure and start a load test to see history here.' }}</p>
        </div>
      </section>
    </div>
  </div>
</template>

