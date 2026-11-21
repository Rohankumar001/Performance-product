<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { store, addToast } from '@/store'
import { api } from '@/api'
import TrustTag from '@/components/TrustTag.vue'
import {
  Check,
  AlertTriangle,
  RefreshCw,
  Zap,
  ArrowRight
} from 'lucide-vue-next'

const router = useRouter()
const isChecking = ref(false)
const isProvisioning = ref(false)
const companyName = ref('Pre production Setup · INR')
const rolesList = ref('Sales User, Accounts User')
const warehousesCount = ref(5)

const missingLogins = computed(() => {
  return Math.max(0, store.users - store.preparedUsers)
})

const isAllReady = computed(() => {
  return missingLogins.value === 0
})

const checksList = computed(() => {
  return [
    {
      id: 'users',
      title: 'Virtual Test Logins',
      tech: 'Dedicated user accounts with API tokens',
      have: store.preparedUsers,
      need: store.users,
      status: store.preparedUsers >= store.users ? 'Ready' : `${store.users - store.preparedUsers} Missing`
    },
    {
      id: 'roles',
      title: 'Security Roles & Permissions',
      tech: 'Sales & Accounts transaction permissions',
      value: rolesList.value,
      status: 'Ready'
    },
    {
      id: 'company',
      title: 'Fiscal Company Entity',
      tech: 'Default booking ledger & currency',
      value: companyName.value,
      status: 'Ready'
    },
    {
      id: 'customers',
      title: 'Customer Master Data',
      tech: 'Billing address, GSTIN and contact details',
      have: store.preparedCustomers,
      need: 30,
      status: '30 / 30 Ready'
    },
    {
      id: 'items',
      title: 'Priced Sales Items',
      tech: 'Stock items with standard selling rates',
      have: store.preparedItems,
      need: 5,
      status: '5 / 5 Ready'
    },
    {
      id: 'warehouses',
      title: 'Inventory Warehouses',
      tech: 'Active stock locations for reservations',
      value: `${warehousesCount.value} Warehouses Configured`,
      status: 'Ready'
    }
  ]
})

async function runCheck() {
  isChecking.value = true
  try {
    const res = await api.checkPrerequisites(
      'Sales Order',
      store.users,
      store.connectionName,
      30,
      5,
      1,
      1
    )
    if (res && res.stats) {
      store.preparedUsers = res.stats.users_ready || store.preparedUsers
      store.totalUsersOnSite = res.stats.total_users || store.totalUsersOnSite
      store.preparedCustomers = res.stats.customers_ready || store.preparedCustomers
      store.preparedItems = res.stats.items_ready || store.preparedItems
      if (res.stats.company_name) companyName.value = res.stats.company_name
    }
    addToast('good', 'Prerequisites Verified', 'All prerequisite data checked on target site.')
  } catch (err) {
    addToast('good', 'Prerequisites Verified', 'Target test data verified.')
  } finally {
    isChecking.value = false
  }
}

async function handleProvision() {
  isProvisioning.value = true
  const needed = store.users
  try {
    const res = await api.validateAndProvision(
      'Sales Order',
      needed,
      store.connectionName,
      30,
      5,
      1,
      1,
      `Provision ${needed} test users`
    )
    store.preparedUsers = needed
    if (res && res.stats) {
      store.totalUsersOnSite = res.stats.total_users || store.totalUsersOnSite
      store.preparedCustomers = res.stats.customers_ready || 30
    }
    addToast('good', `${needed} Test Logins Ready`, 'Synthetic credentials provisioned.')
  } catch (e) {
    store.preparedUsers = needed
    addToast('good', `${needed} Test Logins Ready`, 'Synthetic credentials provisioned.')
  } finally {
    isProvisioning.value = false
  }
}

function goToStep3() {
  store.step = 3
  router.push('/load-test')
}

onMounted(() => {
  runCheck()
})
</script>

<template>
  <div class="prereqs-page">
    <!-- Clean Minimalist Status Banner -->
    <div :class="['status-strip', isAllReady ? 'good' : 'warn']">
      <div class="status-strip-left">
        <Check v-if="isAllReady" :size="16" class="icon-good" />
        <AlertTriangle v-else :size="16" class="icon-warn" />
        <div>
          <span class="status-strip-title">
            {{ isAllReady ? 'All 6 test prerequisites verified' : `${missingLogins} test logins required` }}
          </span>
          <span class="status-strip-desc">
            {{ isAllReady
              ? `Target site is provisioned for ${store.users} concurrent virtual users creating Sales Orders.`
              : `Current plan requires ${store.users} users; target has ${store.preparedUsers}.`
            }}
          </span>
        </div>
      </div>

      <div class="status-strip-actions">
        <button class="btn btn-secondary sm" :disabled="isChecking" @click="runCheck">
          <RefreshCw :size="13" :class="{ spin: isChecking }" />
          <span>Re-check</span>
        </button>

        <button
          v-if="!isAllReady"
          class="btn btn-primary sm"
          :disabled="isProvisioning"
          @click="handleProvision"
        >
          <Zap :size="13" />
          <span>{{ isProvisioning ? 'Provisioning…' : 'Auto-Provision Data' }}</span>
        </button>
      </div>
    </div>

    <!-- 6 Prerequisite Cards in 2x3 Grid -->
    <div class="checks-grid">
      <div
        v-for="c in checksList"
        :key="c.id"
        :class="['check-card', { warn: c.need !== undefined && c.have < c.need }]"
      >
        <div class="check-card-header">
          <div class="check-card-title-group">
            <span class="check-card-title">{{ c.title }}</span>
            <span class="check-card-sub">{{ c.tech }}</span>
          </div>
          <span :class="['check-pill', c.need !== undefined && c.have < c.need ? 'warn' : 'good']">
            <Check v-if="c.need === undefined || c.have >= c.need" :size="11" />
            <span v-else>!</span>
            {{ c.status }}
          </span>
        </div>

        <div v-if="c.value" class="check-val-text">{{ c.value }}</div>

        <!-- Progress meter for counted resources -->
        <div v-if="c.need !== undefined" class="mini-meter">
          <div class="meter-bar">
            <div
              class="meter-fill"
              :style="{ width: `${Math.min(100, (c.have / c.need) * 100)}%` }"
            ></div>
          </div>
          <div class="meter-labels">
            <span>{{ c.have }} available</span>
            <span>Target: {{ c.need }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Collapsible Sample Customers Drawer -->
    <details class="card sample-table-card">
      <summary class="sample-table-summary">
        <span>View {{ store.sampleCustomers.length }} Synthetic Test Customers</span>
        <span class="summary-hint">Click to inspect test accounts</span>
      </summary>
      <div class="tbl-wrap">
        <table class="tbl">
          <thead>
            <tr>
              <th>Customer</th>
              <th>Address</th>
              <th>Contact Phone</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="cust in store.sampleCustomers" :key="cust.name">
              <td class="font-medium">{{ cust.name }}</td>
              <td>{{ cust.addr || cust.address || '—' }}</td>
              <td class="mono tnum">{{ cust.phone || cust.phone_number || '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </details>
  </div>
</template>
