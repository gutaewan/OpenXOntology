#!/usr/bin/env python3
"""Analyze an authorized local video into review-only ontology candidates.

The worker deliberately separates low-cost motion/scene discovery from the
approved object detector. It never edits either ontology and never promotes a
candidate without human review.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import threading
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "config" / "video-model-registry.json"
DEFAULT_OUTPUT = ROOT / ".local" / "video-analysis-output"
BASE_ONTOLOGY = ROOT / "ontology" / "OpenXOntology.ttl"
APPLICATION_ONTOLOGY = ROOT / "ontology" / "OpenXApplicationOntology.ttl"
DOMAIN = "http://ontology.asam.net/ontologies/Domain#"
CORE = "http://ontology.asam.net/ontologies/Core#"
PIPELINE_VERSION = "AuthorizedLocalVideoAdaptive-v1"
RULE_VERSION = "VideoOntologyMapping-v1"

COCO_CLASS_MAP = {
    "person": (DOMAIN + "Pedestrian", "보행자"),
    "bicycle": (DOMAIN + "Bicycle", "자전거"),
    "car": (DOMAIN + "Car", "승용차"),
    "motorcycle": (DOMAIN + "Motorcycle", "오토바이"),
    "bus": (DOMAIN + "Bus", "버스"),
    "truck": (DOMAIN + "Truck", "트럭"),
}

Progress = Callable[[float, str], None]


def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_hash(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def frame_dhash(gray: np.ndarray) -> str:
    reduced = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    bits = reduced[:, 1:] > reduced[:, :-1]
    number = 0
    for bit in bits.flatten():
        number = (number << 1) | int(bit)
    return f"{number:016x}"


def load_approved_model(registry_path: Path = DEFAULT_REGISTRY) -> Dict[str, Any]:
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    approved = [
        model for model in registry.get("models", [])
        if model.get("role") == "Detection"
        and model.get("reviewStatus") == "Approved"
        and model.get("licensePolicyStatus") == "Allowed"
        and model.get("commercialUseAllowed") is True
        and model.get("reviewDecisionRef")
    ]
    if not approved:
        raise RuntimeError("승인·라이선스 검토가 완료된 Detection model이 없습니다.")
    model = approved[0]
    artifacts = [{"artifactRef": model["artifactRef"], "sha256": model["sha256"]}, *model.get("companionArtifacts", [])]
    for artifact in artifacts:
        path = ROOT / artifact["artifactRef"]
        if not path.is_file():
            raise RuntimeError(f"모델 파일이 없습니다: {artifact['artifactRef']} (make video-model-setup 실행)")
        actual = sha256_file(path)
        if actual != artifact["sha256"]:
            raise RuntimeError(f"모델 파일 해시가 registry와 다릅니다: {artifact['artifactRef']}")
    return model


class DetrDetector:
    """Pinned local-only DETR adapter; it performs no runtime download."""

    def __init__(self, model: Mapping[str, Any], threshold: float = 0.72, device: str = "auto") -> None:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        import torch
        from PIL import Image
        from transformers import AutoImageProcessor, AutoModelForObjectDetection

        self.torch = torch
        self.Image = Image
        self.threshold = threshold
        model_path = (ROOT / model["artifactRef"]).parent
        if device == "auto":
            # CPU is the portable default. Some macOS/Python combinations report
            # MPS availability but fail during the first tensor transfer.
            device = os.environ.get("VIDEO_ANALYSIS_DEVICE", "cpu").strip() or "cpu"
        self.device = torch.device(device)
        self.processor = AutoImageProcessor.from_pretrained(str(model_path), local_files_only=True, use_fast=False)
        self.model = AutoModelForObjectDetection.from_pretrained(
            str(model_path), local_files_only=True, use_safetensors=True, use_pretrained_backbone=False
        ).to(self.device)
        self.model.eval()

    def detect(self, bgr: np.ndarray) -> List[Dict[str, Any]]:
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        image = self.Image.fromarray(rgb)
        inputs = {key: value.to(self.device) for key, value in self.processor(images=image, return_tensors="pt").items()}
        with self.torch.inference_mode():
            outputs = self.model(**inputs)
        height, width = bgr.shape[:2]
        result = self.processor.post_process_object_detection(
            outputs, target_sizes=self.torch.tensor([[height, width]], device=self.device), threshold=self.threshold
        )[0]
        detections = []
        for score, label_id, box in zip(result["scores"], result["labels"], result["boxes"]):
            label = self.model.config.id2label[int(label_id)].lower()
            if label not in COCO_CLASS_MAP:
                continue
            detections.append({
                "label": label,
                "confidence": round(float(score), 5),
                "bbox": [round(float(value), 2) for value in box.tolist()],
            })
        return detections


def box_iou(left: Sequence[float], right: Sequence[float]) -> float:
    x1, y1 = max(left[0], right[0]), max(left[1], right[1])
    x2, y2 = min(left[2], right[2]), min(left[3], right[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    left_area = max(0.0, left[2] - left[0]) * max(0.0, left[3] - left[1])
    right_area = max(0.0, right[2] - right[0]) * max(0.0, right[3] - right[1])
    union = left_area + right_area - intersection
    return intersection / union if union else 0.0


def assign_tracks(frames: Sequence[Tuple[float, List[Dict[str, Any]]]]) -> List[Dict[str, Any]]:
    tracks: List[Dict[str, Any]] = []
    next_id = 1
    for timestamp, detections in frames:
        used = set()
        for detection in detections:
            best = None
            best_iou = 0.0
            for track in tracks:
                if track["id"] in used or track["label"] != detection["label"] or timestamp - track["lastAt"] > 2.5:
                    continue
                score = box_iou(track["bbox"], detection["bbox"])
                if score > best_iou:
                    best, best_iou = track, score
            if best is None or best_iou < 0.25:
                best = {"id": f"track-{next_id:04d}", "label": detection["label"], "bbox": detection["bbox"], "firstAt": timestamp, "lastAt": timestamp, "scores": []}
                tracks.append(best)
                next_id += 1
            best["bbox"] = detection["bbox"]
            best["lastAt"] = timestamp
            best["scores"].append(detection["confidence"])
            used.add(best["id"])
    return tracks


def existing_indexes(output_dir: Path) -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]:
    media: Dict[str, str] = {}
    segments: Dict[str, str] = {}
    situations: Dict[str, str] = {}
    for path in output_dir.glob("*.result.json") if output_dir.exists() else []:
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        ref = result.get("analysis", {}).get("id", path.name)
        if result.get("mediaSha256"):
            media[result["mediaSha256"]] = ref
        for segment in result.get("segments", []):
            segments[segment.get("segmentFingerprint", "")] = ref
        for candidate in result.get("situationCandidates", []):
            situations[candidate.get("situationFingerprint", "")] = candidate.get("id", ref)
    return media, segments, situations


def _event_kind(motion: float, previous: Optional[float], scene: float) -> str:
    moving = motion >= 0.05
    was_moving = previous is not None and previous >= 0.05
    if scene >= 0.28:
        return "SceneChange"
    if previous is not None and moving and not was_moving:
        return "StartTransition"
    if previous is not None and not moving and was_moving:
        return "StopTransition"
    return "Moving" if moving else "Stationary"


def discover_segments(video_path: Path, stop_event: threading.Event, progress: Progress) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError("OpenCV가 영상 파일을 열 수 없습니다.")
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
    if not math.isfinite(fps) or fps <= 0:
        fps = 25.0
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration = total_frames / fps if total_frames else 0.0
    stride = max(1, int(round(fps / 5.0)))
    samples: List[Dict[str, Any]] = []
    previous_gray = None
    previous_motion = None
    decoded = 0
    frame_index = -1
    while True:
        if stop_event.is_set():
            break
        ok, frame = capture.read()
        if not ok:
            break
        frame_index += 1
        decoded += 1
        if frame_index % stride:
            continue
        small = cv2.resize(frame, (320, 180), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        motion = 0.0
        scene = 0.0
        if previous_gray is not None:
            flow = cv2.calcOpticalFlowFarneback(previous_gray, gray, None, 0.5, 3, 15, 3, 5, 1.1, 0)
            # The 90th percentile preserves a localized moving road user while
            # still remaining cheap enough for the discovery pass.
            scene = float(np.mean(cv2.absdiff(previous_gray, gray)) / 255.0)
            motion = max(float(np.percentile(np.linalg.norm(flow, axis=2), 90)), scene * 10.0)
        event_kind = _event_kind(motion, previous_motion, scene)
        samples.append({"frame": frame_index, "time": frame_index / fps, "hash": frame_dhash(gray), "motion": motion, "scene": scene, "event": event_kind})
        previous_gray, previous_motion = gray, motion
        if total_frames and len(samples) % 10 == 0:
            progress(min(0.42, 0.42 * frame_index / total_frames), "저비용 motion·scene 탐색 중")
    capture.release()

    segments = []
    current: List[Dict[str, Any]] = []
    for sample in samples:
        boundary = current and (sample["time"] - current[0]["time"] >= 8.0 or sample["event"] == "SceneChange")
        if boundary:
            segments.append(current)
            current = []
        current.append(sample)
    if current:
        segments.append(current)

    records = []
    for index, group in enumerate(segments, 1):
        motions = [sample["motion"] for sample in group]
        events = [sample["event"] for sample in group]
        dominant = "Moving" if sum(value >= 0.05 for value in motions) >= max(1, len(motions) // 2) else "Stationary"
        for transition in ("StartTransition", "StopTransition", "SceneChange"):
            if transition in events:
                dominant = transition
                break
        semantic_sequence = [{"hash": sample["hash"], "motionBucket": min(9, int(sample["motion"] * 2)), "event": sample["event"]} for sample in group]
        records.append({
            "id": f"segment-{index:04d}",
            "startSeconds": round(group[0]["time"], 3),
            "endSeconds": round(max(group[-1]["time"], group[0]["time"] + 1.0 / fps), 3),
            "segmentFingerprint": canonical_hash(semantic_sequence),
            "observationRefs": [f"frame-{sample['frame']}" for sample in group],
            "averageMotion": round(float(np.mean(motions)) if motions else 0.0, 5),
            "eventKind": dominant,
            "_sampleFrames": [sample["frame"] for sample in group],
            "_fps": fps,
        })
    return records, {"fps": fps, "duration": duration, "decoded": decoded, "stopped": stop_event.is_set()}


def analyze_authorized_video(
    video_path: Path,
    *,
    rights_basis: str,
    rights_proof_ref: str,
    discovery_ref: str = "",
    output_dir: Path = DEFAULT_OUTPUT,
    registry_path: Path = DEFAULT_REGISTRY,
    detector: Optional[Any] = None,
    stop_event: Optional[threading.Event] = None,
    progress: Optional[Progress] = None,
) -> Dict[str, Any]:
    if rights_basis not in {"Owned", "CreatorProvided", "ContractLicensed", "WrittenPermission"}:
        raise ValueError("허용된 권리 근거가 필요합니다.")
    if not rights_proof_ref.strip():
        raise ValueError("권리 증빙 참조가 필요합니다.")
    if not video_path.is_file():
        raise FileNotFoundError(video_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    stop = stop_event or threading.Event()
    report = progress or (lambda _value, _message: None)
    started = utc_iso()
    analysis_id = f"VID-AN-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    media_hash = sha256_file(video_path)
    media_index, segment_index, situation_index = existing_indexes(output_dir)
    source_id = f"VIDEO-SOURCE-{media_hash[:16]}"
    if media_hash in media_index:
        completed = utc_iso()
        result = {
            "kind": "video-analysis-result", "schemaVersion": "1.0.0",
            "analysis": {"id": analysis_id, "startedAt": started, "completedAt": completed, "state": "DuplicateSuppressed"},
            "sourceRef": source_id, "mediaSha256": media_hash,
            "pipelineSnapshot": {"version": PIPELINE_VERSION, "modelRefs": [], "ruleVersion": RULE_VERSION},
            "ontologySnapshot": {"baseVersion": "1.0.0", "baseSha256": sha256_file(BASE_ONTOLOGY), "applicationVersion": "0.3.0", "applicationSha256": sha256_file(APPLICATION_ONTOLOGY)},
            "summary": {"durationSeconds": 0, "decodedFrames": 0, "analyzedFrames": 0, "novelSegments": 0, "candidateCount": 0, "diagnostics": ["동일 SHA-256 미디어가 이미 분석되어 decode 전에 억제했습니다."]},
            "segments": [], "situationCandidates": [],
            "deduplication": [{"scope": "Media", "fingerprint": media_hash, "disposition": "DuplicateSuppressed", "existingRef": media_index[media_hash]}],
        }
        (output_dir / f"{analysis_id}.result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return result

    model = load_approved_model(registry_path)
    report(0.02, "미디어 SHA-256과 모델 실행 gate 확인 완료")
    segments, discovery = discover_segments(video_path, stop, report)
    public_segments = [{key: value for key, value in segment.items() if not key.startswith("_")} for segment in segments]
    deduplication = [{"scope": "Media", "fingerprint": media_hash, "disposition": "Novel", "existingRef": ""}]
    novel_segments = []
    for segment in segments:
        existing = segment_index.get(segment["segmentFingerprint"], "")
        disposition = "DuplicateSuppressed" if existing else "Novel"
        deduplication.append({"scope": "Segment", "fingerprint": segment["segmentFingerprint"], "disposition": disposition, "existingRef": existing})
        if not existing:
            novel_segments.append(segment)

    if detector is None and novel_segments and not stop.is_set():
        report(0.45, "승인된 DETR 모델을 로컬 artifact에서 적재 중")
        detector = DetrDetector(model)

    capture = cv2.VideoCapture(str(video_path))
    candidates = []
    analyzed_frames = 0
    for segment_index_number, segment in enumerate(novel_segments, 1):
        if stop.is_set():
            break
        fps = segment["_fps"]
        sample_step = max(1, int(round(fps)))
        selected = segment["_sampleFrames"][::max(1, sample_step // max(1, int(round(fps / 5.0))))]
        if segment["_sampleFrames"] and segment["_sampleFrames"][-1] not in selected:
            selected.append(segment["_sampleFrames"][-1])
        detection_frames = []
        for frame_number in selected:
            if stop.is_set():
                break
            capture.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
            ok, frame = capture.read()
            if not ok:
                continue
            detections = detector.detect(frame) if detector else []
            detection_frames.append((frame_number / fps, detections))
            analyzed_frames += 1
        tracks = assign_tracks(detection_frames)
        evidence_ref = segment["id"]
        event_kind = segment["eventKind"]
        activity_iri = {
            "StartTransition": DOMAIN + "Start",
            "StopTransition": DOMAIN + "Stop",
            "Moving": DOMAIN + "DrivingActivity",
            "SceneChange": DOMAIN + "DrivingActivity",
        }.get(event_kind)
        instances = []
        relations = []
        if activity_iri:
            instances.append({
                "localId": f"{segment['id']}-activity", "classIri": activity_iri,
                "classSource": "OpenXOntology", "mappingStatus": "Mapped", "evidenceRefs": [evidence_ref],
                "label": {"StartTransition": "출발 전이", "StopTransition": "정지 전이"}.get(event_kind, "주행 활동"),
                "confidence": 0.62, "mappingBasis": "연속 프레임 optical-flow 변화 규칙",
                "limitations": ["단안 영상의 optical flow는 ego motion과 객체 motion을 분리하지 못하므로 사람 검토가 필요합니다."],
            })
        label_counts = Counter()
        for track in tracks:
            class_iri, korean_label = COCO_CLASS_MAP[track["label"]]
            label_counts[class_iri] += 1
            local_id = f"{segment['id']}-{track['id']}"
            instances.append({
                "localId": local_id, "classIri": class_iri, "classSource": "OpenXOntology",
                "mappingStatus": "Mapped", "evidenceRefs": [evidence_ref], "label": korean_label,
                "confidence": round(float(np.mean(track["scores"])), 5),
                "mappingBasis": f"DETR COCO label '{track['label']}'의 직접 OpenXOntology class 매핑",
                "limitations": ["객체 검출 결과이며 실제 개체 동일성과 세부 형상은 사람 검토가 필요합니다."], "trackRef": track["id"],
            })
            if activity_iri:
                relations.append({"subject": f"{segment['id']}-activity", "predicateIri": CORE + "hasParticipant", "object": local_id, "evidenceRefs": [evidence_ref], "confidence": min(0.62, round(float(np.mean(track["scores"])), 5))})
        if not instances:
            continue
        semantic = {
            "activity": activity_iri or "",
            "participants": sorted(label_counts.items()),
            "relations": sorted((relation["predicateIri"], next((item["classIri"] for item in instances if item["localId"] == relation["object"]), "")) for relation in relations),
            "motion": "moving" if segment["averageMotion"] >= 0.05 else "stationary",
        }
        situation_hash = canonical_hash(semantic)
        existing = situation_index.get(situation_hash, "")
        if existing:
            deduplication.append({"scope": "Situation", "fingerprint": situation_hash, "disposition": "DuplicateSuppressed", "existingRef": existing})
            continue
        candidate_id = f"{analysis_id}-S{segment_index_number:03d}"
        situation_index[situation_hash] = candidate_id
        deduplication.append({"scope": "Situation", "fingerprint": situation_hash, "disposition": "Novel", "existingRef": ""})
        participant_text = ", ".join(f"{next((label for iri, label in COCO_CLASS_MAP.values() if iri == class_iri), class_iri)} {count}대/명" for class_iri, count in sorted(label_counts.items()))
        action_text = {"StartTransition": "출발하는", "StopTransition": "정지하는", "Moving": "주행하는", "SceneChange": "장면 전환이 포함된 주행"}.get(event_kind, "정지 상태의")
        summary = f"{segment['startSeconds']:.1f}~{segment['endSeconds']:.1f}초 구간에서 {action_text} 상황"
        if participant_text:
            summary += f"과 참여 개체({participant_text})가 관찰되었습니다."
        else:
            summary += "이 관찰되었습니다."
        candidates.append({
            "id": candidate_id, "segmentRefs": [segment["id"]], "instances": instances, "relations": relations,
            "situationFingerprint": situation_hash, "reviewStatus": "Candidate", "naturalLanguageSummary": summary,
        })
        report(0.5 + 0.48 * segment_index_number / max(1, len(novel_segments)), f"신규 구간 {segment_index_number}/{len(novel_segments)} 객체·관계 분석")
    capture.release()

    completed = utc_iso()
    state = "Stopped" if stop.is_set() else "Completed"
    diagnostics = [
        "결과는 자동 승인되지 않는 Candidate입니다.",
        "정확 중복만 자동 억제합니다. near/partial duplicate embedding 판정은 후속 범위입니다.",
    ]
    if stop.is_set():
        diagnostics.append("협력적 정지 요청을 확인하여 이후 구간 분석을 중단했습니다.")
    result = {
        "kind": "video-analysis-result", "schemaVersion": "1.0.0",
        "analysis": {"id": analysis_id, "startedAt": started, "completedAt": completed, "state": state},
        "sourceRef": source_id, "mediaSha256": media_hash,
        "pipelineSnapshot": {"version": PIPELINE_VERSION, "modelRefs": [f"{model['id']}@{model['version']}"], "ruleVersion": RULE_VERSION},
        "ontologySnapshot": {"baseVersion": "1.0.0", "baseSha256": sha256_file(BASE_ONTOLOGY), "applicationVersion": "0.3.0", "applicationSha256": sha256_file(APPLICATION_ONTOLOGY)},
        "summary": {"durationSeconds": round(discovery["duration"], 3), "decodedFrames": discovery["decoded"], "analyzedFrames": analyzed_frames, "novelSegments": len(novel_segments), "candidateCount": len(candidates), "diagnostics": diagnostics},
        "segments": public_segments, "situationCandidates": candidates, "deduplication": deduplication,
    }
    source = {
        "kind": "authorized-video-source", "schemaVersion": "1.0.0",
        "source": {"id": source_id, "registeredAt": started, "discoveryRef": discovery_ref},
        "rights": {"status": "AuthorizedForAnalysis", "basis": rights_basis, "proofRef": rights_proof_ref, "reviewedAt": started},
        "media": {"inputKind": "LocalFile", "locatorRef": f"local-upload:{video_path.name}", "sha256": media_hash},
    }
    (output_dir / f"{source_id}.source.json").write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding="utf-8")
    (output_dir / f"{analysis_id}.result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    report(1.0, "분석 결과와 후보 graph 저장 완료")
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze an authorized local driving video")
    parser.add_argument("video", type=Path)
    parser.add_argument("--rights-basis", required=True, choices=["Owned", "CreatorProvided", "ContractLicensed", "WrittenPermission"])
    parser.add_argument("--rights-proof", required=True)
    parser.add_argument("--discovery-ref", default="")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    result = analyze_authorized_video(
        args.video, rights_basis=args.rights_basis, rights_proof_ref=args.rights_proof,
        discovery_ref=args.discovery_ref, output_dir=args.output_dir,
        progress=lambda value, message: print(f"{value * 100:5.1f}% {message}", flush=True),
    )
    print(json.dumps({"analysis": result["analysis"], "summary": result["summary"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
