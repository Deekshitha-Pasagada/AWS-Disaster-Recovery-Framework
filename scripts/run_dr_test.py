import yaml
import json
import logging
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from recovery import DisasterRecoveryOrchestrator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("dr-test")


def main():
    config_path = os.path.join(
        os.path.dirname(__file__), '..', 'config', 'dr_config.yaml')
    with open(config_path) as f:
        config = yaml.safe_load(f)

    logger.info(f"Loaded DR config: {config['name']}")
    orchestrator = DisasterRecoveryOrchestrator(config)
    report = orchestrator.run_dr_test()

    print("\n" + "="*60)
    print("DISASTER RECOVERY TEST REPORT")
    print("="*60)
    print(json.dumps(report, indent=2, default=str))
    print("="*60)

    if report["overall_success"]:
        print(
            f"✓ DR Test PASSED — "
            f"RTO: {report['total_rto_seconds']}s")
    else:
        print(
            f"✗ DR Test FAILED — "
            f"RTO: {report['total_rto_seconds']}s")
        sys.exit(1)


if __name__ == "__main__":
    main()