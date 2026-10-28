<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const navItems = [
  { name: 'Overview', path: '/overview', icon: '📊' },
  { name: 'Scanner', path: '/scanner', icon: '🔍' },
  { name: 'DeployTrace', path: '/deploytrace', icon: '🚀' },
  { name: 'Scenarios', path: '/scenarios', icon: '📋' },
  { name: 'Runs', path: '/runs', icon: '⚡' },
  { name: 'Findings', path: '/findings', icon: '🔎' },
  { name: 'AI Fix Lab', path: '/fixlab', icon: '🛠️' },
  { name: 'Capacity', path: '/capacity', icon: '📈' },
  { name: 'Reports', path: '/reports', icon: '📄' },
  { name: 'Settings', path: '/settings', icon: '⚙️' },
]

const siteName = window.boot?.site_name || 'pp.localhost'
const currentUser = window.boot?.user || 'Administrator'
</script>

<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="sidebar-header">
        <div class="sidebar-title">PerfProof AI</div>
        <div class="sidebar-subtitle">Performance Intelligence</div>
      </div>

      <ul class="nav-links">
        <li v-for="item in navItems" :key="item.path" class="nav-item">
          <RouterLink
            :to="item.path"
            class="nav-link"
            :class="{ active: route.path === item.path || (item.path !== '/overview' && route.path.startsWith(item.path)) }"
          >
            <span style="margin-right: 8px;">{{ item.icon }}</span>
            <span>{{ item.name }}</span>
          </RouterLink>
        </li>
      </ul>

      <div style="padding: 16px; border-top: 1px solid #f1f5f9; font-size: 0.75rem;">
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
          <span class="badge badge-green" style="font-size: 0.7rem; padding: 2px 6px;">STAGE SAFE</span>
          <span style="color: #64748b; font-family: monospace;">{{ siteName }}</span>
        </div>
        <div style="color: #475569; display: flex; justify-content: space-between; align-items: center;">
          <span style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 130px;">{{ currentUser }}</span>
          <a href="/app" style="color: #2563eb; text-decoration: none; font-weight: 500;">Desk &rarr;</a>
        </div>
      </div>
    </aside>

    <main class="main-content">
      <RouterView />
    </main>
  </div>
</template>
