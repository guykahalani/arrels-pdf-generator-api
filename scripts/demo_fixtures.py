"""Inspect/materialize fictional requests; check schemas, not future domain behavior."""

import argparse
import json
from pathlib import Path

from app.domain.validation import InvalidGuideRequest, validate_generation_request

FIXTURE_DIR = Path(__file__).resolve().parents[1] / "examples" / "fixtures" / "demo-v1"


def load_catalog() -> dict:
    return json.loads((FIXTURE_DIR / "scenarios.json").read_text(encoding="utf-8"))


def load_request(scenario_id: str) -> dict:
    """Assemble wire input from a checked-in dataset and explicit request options."""
    scenario = next(
        (item for item in load_catalog()["scenarios"] if item["id"] == scenario_id), None
    )
    if scenario is None:
        raise ValueError(f"Unknown fictional scenario: {scenario_id}")
    dataset = json.loads((FIXTURE_DIR / scenario["datasetFile"]).read_text(encoding="utf-8"))
    return {"dataset": dataset, **scenario["request"]}


def check_schema_cases() -> int:
    """Verify expected structural outcomes without implementing eligibility or selection."""
    scenarios = load_catalog()["scenarios"]
    for scenario in scenarios:
        expected = scenario["expected"]
        try:
            validate_generation_request(load_request(scenario["id"]))
        except InvalidGuideRequest as error:
            if expected["schemaValid"]:
                raise ValueError(f"Unexpected schema failure: {scenario['id']}") from error
            actual = error.response.error
            assert actual.code == expected["errorCode"], scenario["id"]
            issues = {(issue.field, issue.code) for issue in actual.issues}
            assert issues == {(issue["field"], issue["code"]) for issue in expected["issues"]}, (
                scenario["id"]
            )
        else:
            assert expected["schemaValid"], f"Expected schema failure: {scenario['id']}"
    return len(scenarios)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", help="Scenario ID to output as request JSON.")
    parser.add_argument("--output", type=Path, help="Write request JSON here instead of stdout.")
    parser.add_argument("--list", action="store_true", help="List scenarios and expected outcomes.")
    parser.add_argument("--check", action="store_true", help="Check structural outcomes only.")
    args = parser.parse_args()
    if args.scenario:
        if args.list or args.check:
            parser.error("Choose a scenario or --list/--check, not both.")
        try:
            payload = load_request(args.scenario)
        except ValueError as error:
            parser.error(str(error))
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(text, encoding="utf-8")
            print(f"Wrote fictional request to {args.output}")
        else:
            print(text, end="")
    elif args.output:
        parser.error("--output requires a scenario ID.")
    elif args.check:
        print(
            f"Checked {check_schema_cases()} fictional schema outcomes; domain rules are not run."
        )
    elif args.list:
        for scenario in load_catalog()["scenarios"]:
            print(f"{scenario['id']}: {scenario['expected']['outcome']}")
    else:
        parser.error("Choose a scenario, --list, or --check.")


if __name__ == "__main__":
    main()
