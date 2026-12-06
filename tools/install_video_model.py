#!/usr/bin/env python3
"""Install the pinned, approved DETR artifacts and verify every registry hash."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from huggingface_hub import snapshot_download


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "config" / "video-model-registry.json"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    model = next(item for item in registry["models"] if item["id"] == "facebook-detr-resnet-50")
    destination = ROOT / ".local" / "video-models" / model["id"]
    snapshot_download(
        repo_id=model["repositoryId"],
        revision=model["repositoryRevision"],
        local_dir=str(destination),
        allow_patterns=["config.json", "preprocessor_config.json", "model.safetensors", "README.md"],
    )
    artifacts = [{"artifactRef": model["artifactRef"], "sha256": model["sha256"]}, *model.get("companionArtifacts", [])]
    failures = []
    for artifact in artifacts:
        path = ROOT / artifact["artifactRef"]
        actual = sha256_file(path) if path.is_file() else "missing"
        if actual != artifact["sha256"]:
            failures.append(f"{artifact['artifactRef']}: expected {artifact['sha256']}, got {actual}")
    if failures:
        raise SystemExit("Model artifact verification failed:\n" + "\n".join(failures))
    print(f"Verified approved video model at {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
