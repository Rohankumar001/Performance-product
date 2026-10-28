import argparse
import os
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description="PerfProof AI Load Runner")
    parser.add_argument("--controller", required=True, help="Controller stage URL, e.g. http://pp.localhost:8004")
    parser.add_argument("--runner-id", default="runner-01", help="Unique identifier for this runner")
    parser.add_argument("--token", default="test-token", help="Run signature HMAC token")
    parser.add_argument("--scenario", help="Path to scenario JSON file")
    parser.add_argument("--run-id", default="RUN-LOCAL", help="Run identifier")
    args = parser.parse_args()

    print(f"PerfProof Runner [{args.runner_id}] connected to controller {args.controller}")

    env = os.environ.copy()
    env["PP_CONTROLLER"] = args.controller
    env["PP_RUNNER_ID"] = args.runner_id
    env["PP_TOKEN"] = args.token
    env["PP_RUN"] = args.run_id
    if args.scenario:
        env["PP_SCENARIO"] = args.scenario

    locustfile_path = os.path.join(os.path.dirname(__file__), "locustfile.py")
    cmd = [
        sys.executable,
        "-m",
        "locust",
        "-f",
        locustfile_path,
        "--host",
        args.controller,
        "--headless",
        "--run-time",
        "60s",
    ]

    try:
        subprocess.run(cmd, env=env)
    except KeyboardInterrupt:
        print("\nRunner terminated.")


if __name__ == "__main__":
    main()

