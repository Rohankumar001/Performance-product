import { createRouter, createWebHistory } from 'vue-router'
import Connections from './pages/Connections.vue'
import LoadTest from './pages/LoadTest.vue'
import PipelineRunner from './pages/PipelineRunner.vue'
import Runs from './pages/Runs.vue'
import RunLive from './pages/RunLive.vue'
import Reports from './pages/Reports.vue'
import Settings from './pages/Settings.vue'

const routes = [
  { path: '/', redirect: '/connections' },
  { path: '/connections', name: 'Connections', component: Connections },
  { path: '/load-test', name: 'LoadTest', component: LoadTest },
  { path: '/pipeline', name: 'Pipeline', component: PipelineRunner },
  { path: '/runs', name: 'Runs', component: Runs },
  { path: '/runs/:name', name: 'RunLive', component: RunLive },
  { path: '/reports', name: 'Reports', component: Reports },
  { path: '/settings', name: 'Settings', component: Settings },
  // Backward compatibility redirects
  { path: '/overview', redirect: '/load-test' },
  { path: '/scanner', redirect: '/load-test' },
]

export const router = createRouter({
  history: createWebHistory('/perfproof'),
  routes,
})
