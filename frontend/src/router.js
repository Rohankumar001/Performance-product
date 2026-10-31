import { createRouter, createWebHistory } from 'vue-router'
import Overview from './pages/Overview.vue'
import Connections from './pages/Connections.vue'
import Scanner from './pages/Scanner.vue'
import Runs from './pages/Runs.vue'
import RunLive from './pages/RunLive.vue'
import Reports from './pages/Reports.vue'
import Settings from './pages/Settings.vue'
import PipelineRunner from './pages/PipelineRunner.vue'

const routes = [
  { path: '/', redirect: '/overview' },
  { path: '/connections', name: 'Connections', component: Connections },
  { path: '/overview', name: 'Overview', component: Overview },
  { path: '/pipeline', name: 'Pipeline', component: PipelineRunner },
  { path: '/scanner', name: 'Scanner', component: Scanner },
  { path: '/runs', name: 'Runs', component: Runs },
  { path: '/runs/:name', name: 'RunLive', component: RunLive },
  { path: '/reports', name: 'Reports', component: Reports },
  { path: '/settings', name: 'Settings', component: Settings },
]

export const router = createRouter({
  history: createWebHistory('/perfproof'),
  routes,
})
