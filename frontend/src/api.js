export async function callApi(method, args = {}) {
  const url = `/api/method/perfproof.api.${method}`
  const csrfToken = window.csrf_token || (window.boot && window.boot.csrf_token) || ''

  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Frappe-CSRF-Token': csrfToken,
    },
    body: JSON.stringify(args),
  })

  if (!response.ok) {
    let errMessage = 'Request failed'
    try {
      const errData = await response.json()
      if (typeof errData.message === 'string') {
        errMessage = errData.message
      } else if (errData.message && typeof errData.message.message === 'string') {
        errMessage = errData.message.message
      } else if (errData._server_messages) {
        const msgs = typeof errData._server_messages === 'string' ? JSON.parse(errData._server_messages) : errData._server_messages
        if (Array.isArray(msgs) && msgs.length > 0) {
          const first = typeof msgs[0] === 'string' && msgs[0].startsWith('{') ? JSON.parse(msgs[0]) : msgs[0]
          errMessage = first.message || first
        }
      } else if (errData.exception) {
        errMessage = errData.exception.split('\n').pop() || errData.exception
      }
    } catch (e) {
      errMessage = response.statusText
    }
    throw new Error(errMessage)
  }

  const data = await response.json()
  return data.message
}

export const api = {
  // Connections & Source Setup Wizard
  listConnections: () => callApi('connections.list_connections'),
  getConnection: (name) => callApi('connections.get_connection', { name }),
  saveConnection: (data) => callApi('connections.save_connection', { data }),
  testConnectionLive: (data, name) => callApi('connections.test_connection_live', { data, name }),
  deleteConnection: (name) => callApi('connections.delete_connection', { name }),
  ensureLocalAdminKeys: () => callApi('connections.ensure_local_admin_keys'),

  // System Prerequisites & Test Data Provisioning
  checkPrerequisites: (scenario, target_users, connection_name, target_customers, target_items, require_address, require_phone, prompt) =>
    callApi('prerequisites.check_prerequisites', {
      scenario,
      target_users,
      connection_name,
      target_customers,
      target_items,
      require_address: require_address ? 1 : 0,
      require_phone: require_phone ? 1 : 0,
      prompt
    }),
  provisionPrerequisites: (scenario, target_users, connection_name, target_customers, target_items, create_address, create_phone, prompt, task_id) =>
    callApi('prerequisites.provision_prerequisites', {
      scenario,
      target_users,
      connection_name,
      target_customers,
      target_items,
      create_address: create_address ? 1 : 0,
      create_phone: create_phone ? 1 : 0,
      prompt,
      task_id
    }),
  validateAndProvision: (scenario, target_users, connection_name, target_customers, target_items, require_address, require_phone, prompt, task_id) =>
    callApi('prerequisites.validate_and_provision', {
      scenario,
      target_users,
      connection_name,
      target_customers,
      target_items,
      require_address: require_address ? 1 : 0,
      require_phone: require_phone ? 1 : 0,
      prompt,
      task_id
    }),
  getProvisionProgress: (task_id) =>
    callApi('prerequisites.get_provision_progress', { task_id }),
  parsePrerequisites: (prompt) =>
    callApi('prerequisites.parse_prerequisites', { prompt }),
  cleanupPrerequisites: (connection_name) =>
    callApi('prerequisites.cleanup_prerequisites', { connection_name }),

  // JMeter-Style Load Testing & Complete Suite
  getLoadTestTemplates: () => callApi('load_test.get_templates'),
  listLoadTestPlans: () => callApi('load_test.list_plans'),
  getLoadTestPlan: (name) => callApi('load_test.get_plan', { name }),
  saveLoadTestPlan: (plan_data) => callApi('load_test.save_plan', { plan_data }),
  startLoadTest: (plan_data) => callApi('load_test.start_load_test', { plan_data }),
  getLoadTestStatus: (run_id) => callApi('load_test.get_run_status', { run_id }),
  stopLoadTest: (run_id) => callApi('load_test.stop_load_test', { run_id }),
  runVABTSuite: (connection_name) => callApi('load_test.run_vabt_suite', { connection_name }),
  getAPICatalogue: (connection_name) => callApi('load_test.get_api_catalogue', { connection_name }),
  exportRunCSV: (run_id) => callApi('load_test.export_run_csv', { run_id }),
  exportRunJTL: (run_id) => callApi('load_test.export_run_jtl', { run_id }),
  exportRunHTML: (run_id) => callApi('load_test.export_run_html', { run_id }),
  generateAIPlan: (prompt) => callApi('load_test.generate_ai_plan', { prompt }),
  getAIDiagnostics: (run_id) => callApi('load_test.get_ai_diagnostics', { run_id }),

  // Distributed Worker Nodes Fleet
  getWorkerNodes: () => callApi('load_test.get_worker_nodes'),
  saveWorkerNodes: (nodes) => callApi('load_test.save_worker_nodes', { nodes }),
  pingWorkerNode: (node_id) => callApi('load_test.ping_worker_node', { node_id }),

  // MariaDB Slow Query Explainer & Index Recommendations
  getSlowQueries: (run_id) => callApi('load_test.get_slow_queries', { run_id }),
  explainQuery: (sql) => callApi('load_test.explain_query', { sql }),
  applyIndex: (data) => callApi('optimizer.apply_index', data),

  // Executive Sign-Off Report & Official PDF Certification
  getExecutiveReport: (run_id) => callApi('load_test.get_executive_report', { run_id }),
  downloadExecutivePdfUrl: (run_id) => `/api/method/perfproof.api.load_test.download_executive_pdf${run_id ? `?run_id=${encodeURIComponent(run_id)}` : ''}`,

  // Scenarios
  listScenarios: () => callApi('dashboard.list_scenarios'),
  saveScenario: (data) => callApi('dashboard.save_scenario', { data }),
  buildScenarioFromText: (text) => callApi('dashboard.build_scenario', { text }),

  // Runs
  listRuns: () => callApi('dashboard.list_runs'),
  getRun: (name) => callApi('dashboard.get_run', { name }),
  getLiveStats: (run) => callApi('dashboard.get_live_stats', { run }),
  startRun: (scenario) => callApi('dashboard.start_run', { scenario }),
  stopRun: (run) => callApi('dashboard.stop_run', { run }),

  // Findings & Insights
  getFindings: (run, filters) => callApi('dashboard.get_findings', { run, filters }),
  getHookCostMap: (run) => callApi('dashboard.get_hook_cost_map', { run }),
  getLockMap: (run) => callApi('dashboard.get_lock_map', { run }),
  getInsights: () => callApi('dashboard.get_insights'),

  // Reports
  saveWorkload: (run, workload) => callApi('dashboard.save_workload', { run, workload }),
  generateReport: (run) => callApi('dashboard.generate_report', { run }),

  // Settings
  getSettings: () => callApi('admin.get_settings'),
  saveSettings: (settings) => callApi('admin.save_settings', { settings }),

  // Target Config
  getTargetConfig: () => callApi('pipeline.get_target_config'),
}

