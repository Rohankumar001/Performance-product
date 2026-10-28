<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'

const scenarios = ref([])
const descriptionText = ref('')
const generating = ref(false)
const activeScenario = ref(null)

async function loadScenarios() {
  try {
    const list = await api.listScenarios()
    if (list) scenarios.value = list
  } catch (err) {
    console.error(err)
  }
}

async function handleGenerate() {
  if (!descriptionText.value.trim()) {
    alert('Please enter a plain-language description of your peak business period.')
    return
  }
  try {
    generating.value = true
    const draft = await api.buildScenarioFromText(descriptionText.value)
    if (draft) {
      activeScenario.value = draft
      await loadScenarios()
    }
  } catch (err) {
    alert(err.message)
  } finally {
    generating.value = false
  }
}

onMounted(loadScenarios)
</script>

<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">Load Test Scenarios & AI Builder</h1>
        <p class="page-desc">Convert plain-language business descriptions into realistic, role-based load tests</p>
      </div>
    </div>

    <!-- AI Scenario Builder Box -->
    <div class="card">
      <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 8px;">AI Scenario Builder</h2>
      <p style="font-size: 0.85rem; color: #64748b; margin-bottom: 12px;">
        Type the business period in plain English (e.g. "Month-end peak: 100 sales users submitting orders of 10 rows, 200 accounts downloading GST tax invoices, 20 storekeepers material transfers").
      </p>

      <textarea
        v-model="descriptionText"
        rows="3"
        class="form-control"
        style="width: 100%; padding: 10px; border: 1px solid #cbd5e1; border-radius: 6px; font-family: inherit; font-size: 0.875rem;"
        placeholder="Describe the busy period..."
      ></textarea>

      <div style="margin-top: 12px; display: flex; justify-content: flex-end;">
        <button class="btn btn-primary" :disabled="generating" @click="handleGenerate">
          {{ generating ? 'Generating Validated Scenario...' : 'Generate Scenario with AI' }}
        </button>
      </div>
    </div>

    <!-- Scenarios List -->
    <div class="card">
      <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">Configured Scenarios</h2>
      <div v-if="scenarios.length" class="table-container">
        <table>
          <thead>
            <tr>
              <th>Title</th>
              <th>Profile</th>
              <th>Stages Progression</th>
              <th>Data Spread</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in scenarios" :key="s.name">
              <td><strong>{{ s.title }}</strong></td>
              <td>{{ s.load_profile }}</td>
              <td><code>{{ s.steps_users }}</code></td>
              <td>{{ s.data_spread }}</td>
              <td>
                <button class="btn btn-primary" style="padding: 4px 10px; font-size: 0.75rem;" @click="api.startRun(s.name)">
                  Start Run
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else style="padding: 24px; text-align: center; color: #64748b;">
        No scenarios configured yet. Type a description above or select a flow template to get started.
      </div>
    </div>
  </div>
</template>
