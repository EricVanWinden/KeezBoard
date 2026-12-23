from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_benchmark_report(output_dir: Path, report: dict[str, Any]) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "benchmark-report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report_path
