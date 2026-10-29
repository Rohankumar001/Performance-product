import frappe
from perfproof.pipeline.orchestrator import PerformancePipeline


@frappe.whitelist()
def run_full_pipeline(
    target_url: str = "http://pp.localhost:8004",
    username: str = "Administrator",
    password: str = "admin",
    scenario: str = "Simulate 100 concurrent users creating Sales Orders",
    concurrency: int = 100,
    duration: int = 5,
):
    """Execute the 4-stage autonomous performance engineering pipeline via API."""
    pipeline = PerformancePipeline(target_url=target_url)
    results = pipeline.run_all(
        username=username,
        password=password,
        scenario_description=scenario,
        concurrency=int(concurrency),
        duration_sec=int(duration),
    )
    return results


@frappe.whitelist()
def stage_1_inspect(target_url: str = "http://pp.localhost:8004", username: str = "Administrator", password: str = "admin"):
    pipeline = PerformancePipeline(target_url=target_url)
    return pipeline.stage_1_setup(username=username, password=password)


@frappe.whitelist()
def stage_2_run_load(scenario: str, concurrency: int = 100, duration: int = 5):
    pipeline = PerformancePipeline()
    pipeline.stage_1_setup()
    return pipeline.stage_2_load_generation(scenario_description=scenario, concurrency=int(concurrency), duration_sec=int(duration))


@frappe.whitelist()
def stage_3_get_baseline():
    pipeline = PerformancePipeline()
    pipeline.stage_1_setup()
    pipeline.stage_2_load_generation()
    return pipeline.stage_3_profiling()


@frappe.whitelist()
def stage_4_optimize(finding_index: int = 0):
    pipeline = PerformancePipeline()
    pipeline.stage_1_setup()
    pipeline.stage_3_profiling()
    return pipeline.stage_4_optimize_and_compare(finding_index=int(finding_index))

