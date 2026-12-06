import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from tools.video_analysis_worker import CORE, DOMAIN, analyze_authorized_video


FAKE_MODEL = {
    "id": "test-detector",
    "version": "1",
    "reviewStatus": "Approved",
    "licensePolicyStatus": "Allowed",
    "commercialUseAllowed": True,
}


class FakeDetector:
    def detect(self, _frame):
        return [{"label": "car", "confidence": 0.91, "bbox": [40, 60, 140, 130]}]


class VideoAnalysisWorkerTests(unittest.TestCase):
    def make_video(self, directory: Path) -> Path:
        path = directory / "moving.mp4"
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (320, 180))
        self.assertTrue(writer.isOpened())
        for index in range(50):
            frame = np.zeros((180, 320, 3), dtype=np.uint8)
            cv2.rectangle(frame, (20 + index * 3, 60), (100 + index * 3, 130), (255, 255, 255), -1)
            writer.write(frame)
        writer.release()
        return path

    @patch("tools.video_analysis_worker.load_approved_model", return_value=FAKE_MODEL)
    def test_real_decode_creates_openx_instances_relation_and_candidate(self, _model):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            video = self.make_video(root)
            result = analyze_authorized_video(
                video,
                rights_basis="Owned",
                rights_proof_ref="proof-1",
                output_dir=root / "output",
                detector=FakeDetector(),
            )
            self.assertEqual(result["analysis"]["state"], "Completed")
            self.assertGreater(result["summary"]["decodedFrames"], 0)
            self.assertEqual(len(result["situationCandidates"]), 1)
            candidate = result["situationCandidates"][0]
            self.assertEqual(candidate["reviewStatus"], "Candidate")
            class_iris = {item["classIri"] for item in candidate["instances"]}
            self.assertIn(DOMAIN + "Start", class_iris)
            self.assertIn(DOMAIN + "Car", class_iris)
            self.assertEqual(candidate["relations"][0]["predicateIri"], CORE + "hasParticipant")
            self.assertTrue((root / "output" / f"{result['analysis']['id']}.result.json").is_file())

    @patch("tools.video_analysis_worker.load_approved_model", return_value=FAKE_MODEL)
    def test_exact_media_duplicate_is_suppressed_before_decode(self, _model):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            video = self.make_video(root)
            first = analyze_authorized_video(video, rights_basis="Owned", rights_proof_ref="proof", output_dir=root / "output", detector=FakeDetector())
            second = analyze_authorized_video(video, rights_basis="Owned", rights_proof_ref="proof", output_dir=root / "output", detector=FakeDetector())
            self.assertEqual(first["analysis"]["state"], "Completed")
            self.assertEqual(second["analysis"]["state"], "DuplicateSuppressed")
            self.assertEqual(second["summary"]["decodedFrames"], 0)
            self.assertEqual(second["deduplication"][0]["existingRef"], first["analysis"]["id"])

    @patch("tools.video_analysis_worker.load_approved_model", return_value=FAKE_MODEL)
    def test_cooperative_stop_emits_no_incomplete_candidate(self, _model):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            stop = threading.Event()
            stop.set()
            result = analyze_authorized_video(
                self.make_video(root), rights_basis="Owned", rights_proof_ref="proof",
                output_dir=root / "output", detector=FakeDetector(), stop_event=stop,
            )
            self.assertEqual(result["analysis"]["state"], "Stopped")
            self.assertEqual(result["situationCandidates"], [])

    def test_registry_records_pinned_approved_non_ultralytics_model(self):
        registry = json.loads((Path(__file__).parents[1] / "config" / "video-model-registry.json").read_text(encoding="utf-8"))
        model = registry["models"][0]
        self.assertEqual(model["runtime"], "PyTorch")
        self.assertEqual(model["reviewStatus"], "Approved")
        self.assertTrue(model["commercialUseAllowed"])
        self.assertNotIn("ultralytics", json.dumps(model).lower())


if __name__ == "__main__":
    unittest.main()
