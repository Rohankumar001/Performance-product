import { createRouter, createWebHistory } from 'vue-router'
import Overview from './pages/Overview.vue'
import Scanner from './pages/Scanner.vue'
import DeployTrace from './pages/DeployTrace.vue'
import Scenarios from './pages/Scenarios.vue'
import Runs from './pages/Runs.vue'
import RunLive from './pages/RunLive.vue'
import Findings from './pages/Findings.vue'
import FixLab from './pages/FixLab.vue'
import Capacity from './pages/Capacity.vue'
import Reports from './pages/Reports.vue'
import Settings from './pages/Settings.vue'
import PipelineRunner from './pages/PipelineRunner.vue'

const routes = [
  { path: '/', redirect: '/overview' },
  { path: '/pipeline', name: 'Pipeline', component: PipelineRunner },
  { path: '/overview', name: 'Overview', component: Overview },
  { path: '/scanner', name: 'Scanner', component: Scanner },
  { path: '/deploytrace', name: 'DeployTrace', component: DeployTrace },
  { path: '/scenarios', name: 'Scenarios', component: Scenarios },
  { path: '/runs', name: 'Runs', component: Runs },
  { path: '/runs/:name', name: 'RunLive', component: RunLive },
  { path: '/findings', name: 'Findings', component: Findings },
  { path: '/insights', redirect: '/findings' },
  { path: '/fixlab', name: 'FixLab', component: FixLab },
  { path: '/capacity', name: 'Capacity', component: Capacity },
  { path: '/reports', name: 'Reports', component: Reports },
  { path: '/settings', name: 'Settings', component: Settings },
]

export const router = createRouter({
  history: createWebHistory('/perfproof'),
  routes,
})
