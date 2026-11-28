"""Write or check the framework-independent version-1.0 contract artifacts."""

import argparse
import json
from pathlib import Path
from typing import get_args

from app.models.candidates import NormalizationResponse
from app.models.dataset import GuideDataset
from app.models.diagnostics import ErrorResponse
from app.models.guides import GenerateGuideRequest, GuideValidationResponse
from app.models.taxonomy import TYPES_BY_CATEGORY, District

ROOT = Path(__file__).resolve().parents[1]


def artifacts() -> dict[str, dict]:
    result = {}
    for name, model in (
        ("dataset", GuideDataset),
        ("generate-guide-request", GenerateGuideRequest),
        ("validate-guide-response", GuideValidationResponse),
        ("normalization-response", NormalizationResponse),
        ("error-response", ErrorResponse),
    ):
        result[f"{name}.schema.json"] = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": f"urn:arrels:schemas:1.0:{name}",
            **model.model_json_schema(by_alias=True),
        }
    result["taxonomy.json"] = {
        "schemaVersion": "1.0",
        "status": "provisional-demonstration-taxonomy",
        "typesByCategory": TYPES_BY_CATEGORY,
        "districts": get_args(District),
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if tracked artifacts differ.")
    args = parser.parse_args()
    destination = ROOT / "schemas" / "v1"
    for name, content in artifacts().items():
        text = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
        path = destination / name
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                raise SystemExit(f"Schema artifact is out of date: {path.relative_to(ROOT)}")
        else:
            destination.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    print("Schema artifacts match." if args.check else "Schema artifacts exported.")


if __name__ == "__main__":
    main()
