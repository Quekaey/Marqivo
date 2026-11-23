import importlib.util
from pathlib import Path

import pytest


SCRIPT = Path(__file__).parents[2] / "scripts" / "verify_reference_benchmark.py"
SPEC = importlib.util.spec_from_file_location("verify_reference_benchmark", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_benchmark_manifest_has_the_required_reference_scenarios():
    import json

    manifest = json.loads(MODULE.DEFAULT_MANIFEST.read_text(encoding="utf-8"))
    scenario_ids = {scenario["id"] for scenario in manifest["scenarios"]}

    assert scenario_ids == {
        "stock-footage",
        "uploaded-assets",
        "generated-images",
        "voice-a",
        "voice-b",
    }


def test_output_path_cannot_escape_benchmark_directory():
    with pytest.raises(ValueError, match="escapes benchmark directory"):
        MODULE._contained_output("config.toml")


def test_missing_output_is_reported():
    with pytest.raises(ValueError, match="missing output"):
        MODULE.validate_scenario(
            {
                "id": "absent",
                "output": "outputs/reference-benchmark/absent.mp4",
            }
        )

