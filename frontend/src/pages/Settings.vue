<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'

const saving = ref(false)
const settings = ref({
  ai_provider: 'Anthropic',
  ai_base_url: '',
  ai_model: 'claude-3-7-sonnet',
  ai_api_key: '',
  send_code_to_ai: 1,
  default_sla_read_ms: 1000,
  default_sla_write_ms: 2000,
  default_sla_pdf_ms: 3000,
  max_error_rate_pct: 1.0,
  production_hosts: 'erp.acme.in\napp.acme.com\nprod.acme.in',
  runner_token: '',
})

async function loadSettings() {
  try {
    const data = await api.getSettings()
    if (data) Object.assign(settings.value, data)
  } catch (err) {
    console.error(err)
  }
}

async function handleSave() {
  try {
    saving.value = true
    await api.saveSettings(settings.value)
    alert('Settings saved securely.')
  } catch (err) {
    alert(err.message)
  } finally {
    saving.value = false
  }
}

onMounted(loadSettings)
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1>PerfProof Settings & Safety Limits</h1>
        <p class="muted small" style="margin-top: 4px;">Configure AI providers, SLA thresholds, and production safeguard blocklists</p>
      </div>
      <div>
        <button class="btn btn-primary" :disabled="saving" @click="handleSave">
          {{ saving ? 'Saving...' : 'Save Settings' }}
        </button>
      </div>
    </div>

    <!-- AI Configuration -->
    <div class="card">
      <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">AI Provider & Model</h2>
      <div class="grid-3" style="margin-bottom: 16px;">
        <div>
          <label style="display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 6px;">Provider</label>
          <select
            v-model="settings.ai_provider"
            style="width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px;"
          >
            <option value="Anthropic">Anthropic (Claude)</option>
            <option value="OpenAI-compatible">OpenAI-compatible / vLLM / Ollama</option>
            <option value="Self-hosted">Self-hosted Local LLM</option>
          </select>
        </div>

        <div>
          <label style="display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 6px;">Model Name</label>
          <input
            v-model="settings.ai_model"
            type="text"
            style="width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px;"
          />
        </div>

        <div>
          <label style="display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 6px;">API Key</label>
          <input
            v-model="settings.ai_api_key"
            type="password"
            placeholder="••••••••••••••••"
            style="width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px;"
          />
        </div>
      </div>

      <div v-if="settings.ai_provider !== 'Anthropic'" style="margin-bottom: 16px;">
        <label style="display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 6px;">Base URL (for Ollama/vLLM/OpenAI)</label>
        <input
          v-model="settings.ai_base_url"
          type="text"
          placeholder="http://localhost:11434/v1"
          style="width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px;"
        />
      </div>

      <div>
        <label style="display: flex; align-items: center; gap: 8px; font-size: 0.875rem; cursor: pointer;">
          <input v-model="settings.send_code_to_ai" type="checkbox" :true-value="1" :false-value="0" />
          <span>Allow sending masked code snippets to AI provider (if disabled, only rule-based templates will apply)</span>
        </label>
      </div>
    </div>

    <!-- SLAs -->
    <div class="card">
      <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">Service Level Agreements (SLAs)</h2>
      <div class="grid-4">
        <div>
          <label style="display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 6px;">Read Target (ms)</label>
          <input v-model="settings.default_sla_read_ms" type="number" style="width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px;" />
        </div>
        <div>
          <label style="display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 6px;">Write/Submit Target (ms)</label>
          <input v-model="settings.default_sla_write_ms" type="number" style="width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px;" />
        </div>
        <div>
          <label style="display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 6px;">PDF Target (ms)</label>
          <input v-model="settings.default_sla_pdf_ms" type="number" style="width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px;" />
        </div>
        <div>
          <label style="display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 6px;">Max Error Rate (%)</label>
          <input v-model="settings.max_error_rate_pct" type="number" step="0.1" style="width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px;" />
        </div>
      </div>
    </div>

    <!-- Production Safeguard Blocklist -->
    <div class="card">
      <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 8px;">Production Host Safeguard Blocklist</h2>
      <p style="font-size: 0.85rem; color: #64748b; margin-bottom: 12px;">
        Newline-separated list of hostnames. If the current site URL matches any of these, all tests are hard-blocked.
      </p>
      <textarea
        v-model="settings.production_hosts"
        rows="4"
        style="width: 100%; padding: 10px; border: 1px solid #cbd5e1; border-radius: 6px; font-family: monospace; font-size: 0.85rem;"
      ></textarea>
    </div>
  </div>
</template>

