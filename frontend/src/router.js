import { createRouter, createWebHistory } from 'vue-router'
import Connections from './pages/Connections.vue'
import Prerequisites from './pages/Prerequisites.vue'
import LoadTest from './pages/LoadTest.vue'
import Runs from './pages/Runs.vue'
import RunLive from './pages/RunLive.vue'
import Reports from './pages/Reports.vue'
import Findings from './pages/Findings.vue'
import Settings from './pages/Settings.vue'

const routes = [
  { path: '/', redirect: '/connections' },
  { path: '/connections', name: 'Connections', component: Connections },
  { path: '/prerequisites', name: 'Prerequisites', component: Prerequisites },
  { path: '/load-test', name: 'LoadTest', component: LoadTest },
  { path: '/runs', name: 'Runs', component: Runs },
  { path: '/runs/:name', name: 'RunLive', component: RunLive },
  { path: '/findings', name: 'Findings', component: Findings },
  { path: '/reports', name: 'Reports', component: Reports },
  { path: '/settings', name: 'Settings', component: Settings },
  // Backward compatibility redirects
  { path: '/pipeline', redirect: '/load-test' },
  { path: '/overview', redirect: '/load-test' },
  { path: '/scanner', redirect: '/load-test' },
]

export const router = createRouter({
  history: createWebHistory('/perfproof'),
  routes,
})
