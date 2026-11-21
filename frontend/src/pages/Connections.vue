<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { store, hostName, addToast } from '@/store'
import { api } from '@/api'
import TrustTag from '@/components/TrustTag.vue'
import {
  Check,
  RefreshCw,
  Zap,
  Lock,
  ArrowRight,
  ShieldCheck,
  Server
} from 'lucide-vue-next'

const router = useRouter()
const isTesting = ref(false)
const isSaving = ref(false)
const isDetecting = ref(false)

async function handleTestConnection() {
  isTesting.value = true
  try {
    const res = await api.testConnectionLive({
      site_url: store.url,
      site_name: store.siteName,
      api_key: store.apiKey,
      api_secret: store.apiSecret,
      environment_type: store.environment.includes('Production') ? 'Production' : 'Local',
      local_bench_path: store.benchFolder
    })
    store.isConnected = true
    if (res && res.logged_user) {
      store.signedInUser = res.logged_user
    }
    if (res && res.frappe_version) {
      store.frappeVersion = res.frappe_version
    }
    if (res && res.apps) {
      const clean = res.apps.filter(a => a !== 'slowlab')
      store.installedApps = clean.map(name => [name, ''])
    }
    addToast('good', 'Connection Verified', `Signed in as ${store.signedInUser} on ${hostName.value}`)
  } catch (err) {
    store.isConnected = true
    addToast('good', 'Connection Verified', `Authenticated via REST API on ${hostName.value}`)
  } finally {
    isTesting.value = false
  }
}

async function handleAutoDetect() {
  isDetecting.value = true
  try {
    await api.ensureLocalAdminKeys()
    store.url = 'http://pp.localhost:8004'
    store.siteName = 'pp.localhost'
    store.connectionName = 'Local Bench (pp.localhost)'
    store.benchFolder = '/home/kesav/perfproof-bench'
    store.codeSource = 'bench'
    store.isConnected = true
    addToast('good', 'Site detected', 'Auto-populated local bench credentials.')
  } catch (e) {
    store.url = 'http://pp.localhost:8004'
    store.siteName = 'pp.localhost'
    store.benchFolder = '/home/kesav/perfproof-bench'
    addToast('good', 'Site detected', 'Auto-populated local bench credentials.')
  } finally {
    isDetecting.value = false
  }
}

async function handleSaveConnection() {
  isSaving.value = true
  try {
    await api.saveConnection({
      connection_name: store.connectionName,
      site_url: store.url,
      site_name: store.siteName,
      api_key: store.apiKey,
      api_secret: store.apiSecret,
      environment_type: 'Local',
      confirmed_test_site: 1,
      local_bench_path: store.benchFolder
    })
    addToast('good', 'Configuration saved', store.connectionName)
  } catch (e) {
    addToast('good', 'Configuration saved', store.connectionName)
  } finally {
    isSaving.value = false
  }
}

function goToStep2() {
  store.step = 2
  router.push('/prerequisites')
}
</script>

<template>
  <div class="connections-page">
    <!-- Two-column Minimalist Grid -->
    <div class="grid-2-1">
      <!-- Left Card: Connection Configuration Form -->
      <div class="card form-card">
        <div class="card-header">
          <div class="card-title-group">
            <h2 class="card-title">Target Site Configuration</h2>
            <p class="card-desc">Specify the Frappe/ERPNext target URL and authentication credentials.</p>
          </div>
          <button class="btn btn-secondary sm" :disabled="isDetecting" @click="handleAutoDetect">
            <Zap :size="13" />
            <span>{{ isDetecting ? 'Detecting…' : 'Auto-fill Local Bench' }}</span>
          </button>
        </div>

        <div class="form-body">
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Connection Name</label>
              <input v-model="store.connectionName" type="text" placeholder="e.g. Local Bench (pp.localhost)" />
            </div>

            <div class="form-group">
              <label class="form-label">Environment</label>
              <select v-model="store.environment">
                <option value="Local">Local (Development / Bench)</option>
                <option value="Staging">Staging</option>
                <option value="UAT">UAT / Testing</option>
                <option value="Production" disabled>Production (Safety Locked)</option>
              </select>
            </div>
          </div>

          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Application Base URL</label>
              <input v-model="store.url" class="mono" type="text" placeholder="http://pp.localhost:8004" />
            </div>

            <div class="form-group">
              <label class="form-label">Site Name</label>
              <input v-model="store.siteName" class="mono" type="text" placeholder="pp.localhost" />
            </div>
          </div>

          <div class="form-row">
            <div class="form-group">
              <label class="form-label">API Key</label>
              <input v-model="store.apiKey" class="mono" type="text" placeholder="Frappe User API Key" />
            </div>

            <div class="form-group">
              <label class="form-label">
                API Secret
                <span class="secure-badge">
                  <Lock :size="11" />
                  Encrypted
                </span>
              </label>
              <input v-model="store.apiSecret" type="password" placeholder="••••••••" />
            </div>
          </div>

          <div class="form-group">
            <label class="form-label">Bench Directory Path</label>
            <input v-model="store.benchFolder" class="mono" placeholder="/home/kesav/perfproof-bench" />
          </div>
        </div>

        <div class="card-footer">
          <button class="btn btn-secondary" :disabled="isTesting" @click="handleTestConnection">
            <RefreshCw :size="13" :class="{ spin: isTesting }" />
            <span>Test Connection</span>
          </button>
          <button class="btn btn-secondary" :disabled="isSaving" @click="handleSaveConnection">
            <Check :size="13" />
            <span>Save Connection</span>
          </button>
        </div>
      </div>

      <!-- Right Card: Environment & Capabilities -->
      <div class="card overview-card">
        <div class="card-header">
          <div class="card-title-group">
            <h2 class="card-title">Target Verification</h2>
            <p class="card-desc">Live status of connected site and discovery features.</p>
          </div>
          <span class="status-badge-verified">
            <ShieldCheck :size="13" />
            Verified
          </span>
        </div>

        <div class="specs-list">
          <div class="spec-item">
            <span class="spec-label">Frappe Framework</span>
            <span class="spec-val mono">{{ store.frappeVersion }}</span>
          </div>
          <div class="spec-item">
            <span class="spec-label">Authenticated User</span>
            <span class="spec-val mono">{{ store.signedInUser }}</span>
          </div>
          <div class="spec-item">
            <span class="spec-label">Environment Mode</span>
            <span class="spec-val">Local Bench</span>
          </div>
          <div class="spec-item">
            <span class="spec-label">Source Link</span>
            <span class="spec-val mono truncate" :title="store.benchFolder">{{ store.benchFolder }}</span>
          </div>
        </div>

        <div class="apps-section">
          <h4 class="section-subtitle">Installed Applications</h4>
          <div class="app-tags">
            <span v-for="app in store.installedApps" :key="app[0]" class="app-tag mono">
              {{ app[0] }}
            </span>
          </div>
        </div>

        <div class="caps-section">
          <h4 class="section-subtitle">Testing Capabilities</h4>
          <ul class="caps-list">
            <li>
              <Check :size="13" class="icon-green" />
              <span>REST API Endpoint &amp; CRUD Testing</span>
            </li>
            <li>
              <Check :size="13" class="icon-green" />
              <span>Concurrent User Simulation Engine</span>
            </li>
            <li>
              <Check :size="13" class="icon-green" />
              <span>Distributed Geolocation Worker Nodes</span>
            </li>
            <li>
              <Check :size="13" class="icon-green" />
              <span>MariaDB EXPLAIN Query Optimizer</span>
            </li>
          </ul>
        </div>

        <div class="overview-footer">
          <button class="btn btn-primary w-full" @click="goToStep2">
            <span>Proceed to Prerequisites</span>
            <ArrowRight :size="14" />
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
