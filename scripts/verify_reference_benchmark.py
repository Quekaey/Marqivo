"""Validate MARQIVO FND-005 reference outputs and their evidence records."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "docs" / "reference-benchmark" / "manifest.json"
OUTPUT_ROOT = (ROOT / "outputs" / "reference-benchmark").resolve()
REQUIRED_EVIDENCE = {
    "started_at",
    "completed_at",
    "engine_commit",
    "job_config_sha256",
    "provider",
    "estimated_cost",
    "actual_cost",
    "currency",
    "provider_usage_id",
    "source_rights_record_ids",
    "scores",
}
REQUIRED_SCORES = {
    "brand_fit",
    "visual_relevance",
    "narration",
    "subtitle_readability",
    "pacing",
    "overall_usefulness",
}


def _contained_output(relative_path: str) -> Path:
    candidate = (ROOT / relative_path).resolve()
    if candidate != OUTPUT_ROOT and OUTPUT_ROOT not in candidate.parents:
        raise ValueError(f"output escapes benchmark directory: {relative_path}")
    return candidate


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _probe(path: Path) -> dict[str, Any]:
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_streams",
        "-show_format",
        "-of",
        "json",
        str(path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=True)
    payload = json.loads(completed.stdout)
    video_streams = [s for s in payload.get("streams", []) if s.get("codec_type") == "video"]
    audio_streams = [s for s in payload.get("streams", []) if s.get("codec_type") == "audio"]
    if len(video_streams) != 1 or len(audio_streams) != 1:
        raise ValueError("expected exactly one video and one audio stream")
    video = video_streams[0]
    duration = float(payload.get("format", {}).get("duration", 0))
    if duration <= 0 or int(video.get("width", 0)) <= 0 or int(video.get("height", 0)) <= 0:
        raise ValueError("invalid duration or dimensions")
    return {
        "duration_seconds": duration,
        "width": int(video["width"]),
        "height": int(video["height"]),
        "video_codec": str(video.get("codec_name", "")),
        "audio_codec": str(audio_streams[0].get("codec_name", "")),
    }


def validate_scenario(scenario: dict[str, Any]) -> dict[str, Any]:
    output = _contained_output(str(scenario["output"]))
    if not output.is_file():
        raise ValueError(f"missing output: {output.relative_to(ROOT)}")
    evidence_path = output.with_suffix(".json")
    if not evidence_path.is_file():
        raise ValueError(f"missing evidence: {evidence_path.relative_to(ROOT)}")
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    missing = sorted(REQUIRED_EVIDENCE - evidence.keys())
    if missing:
        raise ValueError(f"evidence missing fields: {', '.join(missing)}")
    scores = evidence.get("scores", {})
    missing_scores = sorted(REQUIRED_SCORES - scores.keys())
    if missing_scores:
        raise ValueError(f"scores missing fields: {', '.join(missing_scores)}")
    if any(not isinstance(scores[name], int) or not 1 <= scores[name] <= 5 for name in REQUIRED_SCORES):
        raise ValueError("every quality score must be an integer from 1 to 5")
    return {
        "id": scenario["id"],
        "sha256": _sha256(output),
        "bytes": output.stat().st_size,
        **_probe(output),
    }


def main() -> int:
    if not shutil.which("ffprobe"):
        print("ERROR: ffprobe is not available", file=sys.stderr)
        return 2
    manifest = json.loads(DEFAULT_MANIFEST.read_text(encoding="utf-8"))
    failures: list[str] = []
    results: list[dict[str, Any]] = []
    for scenario in manifest.get("scenarios", []):
        try:
            results.append(validate_scenario(scenario))
        except (KeyError, OSError, ValueError, json.JSONDecodeError, subprocess.SubprocessError) as exc:
            failures.append(f"{scenario.get('id', '<unknown>')}: {exc}")
    print(json.dumps({"results": results, "failures": failures}, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

