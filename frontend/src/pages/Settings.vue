<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'

const saving = ref(false)
const saveMessage = ref('')
const errorMessage = ref('')
const environment = ref({ site: 'pp.localhost', mode: 'stage', frappe_version: '', python_version: '' })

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
  errorMessage.value = ''
  try {
    const data = await api.getSettings()
    if (data && data.settings) {
      Object.assign(settings.value, data.settings)
      if (data.environment) environment.value = data.environment
    } else if (data) {
      Object.assign(settings.value, data)
    }
  } catch (err) {
    errorMessage.value = err.message || 'Unable to load settings.'
  }
}

async function handleSave() {
  saveMessage.value = ''
  errorMessage.value = ''
  try {
    saving.value = true
    await api.saveSettings(settings.value)
    saveMessage.value = 'Settings saved.'
  } catch (err) {
    errorMessage.value = err.message || 'Failed to save settings.'
  } finally {
    saving.value = false
  }
}

onMounted(loadSettings)
</script>

<template>
  <div class="page-shell">
    <div class="page">
      <div class="page-head">
        <div>
          <h1>Settings</h1>
          <p>Configure AI test plan providers, SLA thresholds, and production safety blocklists.</p>
        </div>
        <div class="head-actions">
          <span v-if="environment.site" class="badge badge-gray">
            <span class="bdot"></span>
            <span class="mono">{{ environment.site }}</span>
          </span>
        </div>
      </div>

      <!-- AI Configuration -->
      <section class="card">
        <div class="card-head">
          <h2>AI provider &amp; model</h2>
          <p>Optional external LLM configuration for natural-language scenario synthesis.</p>
        </div>
        <div class="card-body">
          <div class="form-grid" style="grid-template-columns: repeat(3, minmax(0, 1fr));">
            <div class="field">
              <label>Provider</label>
              <div class="input select">
                <select v-model="settings.ai_provider">
                  <option value="Anthropic">Anthropic (Claude)</option>
                  <option value="OpenAI-compatible">OpenAI-compatible / vLLM / Ollama</option>
                  <option value="Self-hosted">Self-hosted Local LLM</option>
                </select>
                <svg class="ic muted" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                  <path d="m6 9 6 6 6-6"/>
                </svg>
              </div>
            </div>

            <div class="field">
              <label>Model name</label>
              <div class="input mono">
                <input v-model="settings.ai_model" type="text" />
              </div>
            </div>

            <div class="field">
              <label>API key</label>
              <div class="input mono">
                <input v-model="settings.ai_api_key" type="password" placeholder="••••••••••••••••" />
              </div>
            </div>
          </div>

          <div v-if="settings.ai_provider !== 'Anthropic'" class="field" style="margin-top: 16px;">
            <label>Base URL (Ollama / vLLM / OpenAI)</label>
            <div class="input mono">
              <input v-model="settings.ai_base_url" type="text" placeholder="http://localhost:11434/v1" />
            </div>
          </div>

          <div class="divider"></div>

          <label class="chk" @click.prevent="settings.send_code_to_ai = settings.send_code_to_ai ? 0 : 1">
            <span class="checkbox" :class="{ on: Boolean(settings.send_code_to_ai) }">
              <svg v-if="settings.send_code_to_ai" class="ic" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <path d="M20 6 9 17l-5-5"/>
              </svg>
            </span>
            <span>Allow sending masked code snippets to AI provider (otherwise built-in schema introspection is used)</span>
          </label>
        </div>
      </section>

      <!-- SLAs -->
      <section class="card">
        <div class="card-head">
          <h2>Service level agreements (SLAs)</h2>
          <p>Default latency and error-rate thresholds used when evaluating pass criteria.</p>
        </div>
        <div class="card-body">
          <div class="form-grid four">
            <div class="field">
              <label>Read target</label>
              <div class="input has-suffix">
                <input v-model.number="settings.default_sla_read_ms" type="number" />
                <span class="suffix">ms</span>
              </div>
            </div>
            <div class="field">
              <label>Write / submit target</label>
              <div class="input has-suffix">
                <input v-model.number="settings.default_sla_write_ms" type="number" />
                <span class="suffix">ms</span>
              </div>
            </div>
            <div class="field">
              <label>PDF target</label>
              <div class="input has-suffix">
                <input v-model.number="settings.default_sla_pdf_ms" type="number" />
                <span class="suffix">ms</span>
              </div>
            </div>
            <div class="field">
              <label>Max error rate</label>
              <div class="input has-suffix">
                <input v-model.number="settings.max_error_rate_pct" type="number" step="0.1" />
                <span class="suffix">%</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Production Safeguard Blocklist -->
      <section class="card">
        <div class="card-head">
          <h2>Production host safeguard blocklist</h2>
          <p>Newline-separated hostnames. Any matching target host is hard-blocked from load testing.</p>
        </div>
        <div class="card-body">
          <textarea
            v-model="settings.production_hosts"
            rows="4"
            class="modal-textarea mono"
          ></textarea>
        </div>
      </section>
    </div>

    <footer class="footbar">
      <div class="footbar-inner">
        <div class="foot-left">
          <span v-if="saveMessage" class="small" style="color: var(--green);">{{ saveMessage }}</span>
          <span v-else-if="errorMessage" class="foot-warn">{{ errorMessage }}</span>
          <span v-else class="muted">PerfProof configuration</span>
        </div>
        <div class="foot-right">
          <button type="button" class="btn btn-primary" :disabled="saving" @click="handleSave">
            {{ saving ? 'Saving...' : 'Save settings' }}
          </button>
        </div>
      </div>
    </footer>
  </div>
</template>

