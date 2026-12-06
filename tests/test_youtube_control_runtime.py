import json
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "tools" / "templates" / "openxontology_workbench.html"


def section(source: str, start: str, end: str) -> str:
    start_index = source.index(start)
    end_index = source.index(end, start_index)
    return source[start_index:end_index]


def run_javascript(source: str) -> dict:
    executable = shutil.which("osascript")
    if not executable:
        raise unittest.SkipTest("osascript JavaScriptCore is not available")
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
        script.write(source)
        script.flush()
        completed = subprocess.run(
            [executable, "-l", "JavaScript", script.name],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    if completed.returncode:
        raise AssertionError(
            "JavaScriptCore YouTube control contract probe failed:\n{}\n{}".format(
                completed.stdout, completed.stderr
            )
        )
    return json.loads(completed.stdout)


class YoutubeControlRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = TEMPLATE.read_text(encoding="utf-8")

    def test_batch_validation_and_rights_media_gate_execute(self):
        functions = section(
            self.source,
            "    function blankYoutubeWorkspace()",
            "    function normalizeYoutubeWorkspace(value)",
        )
        ready_function = section(
            self.source,
            "    function youtubeVideoReady(video)",
            "    let operationalWorkspace",
        )
        script = textwrap.dedent(
            f"""
            const YOUTUBE_DISCOVERY_BATCH_SCHEMA_VERSION = "1.0.0";
            const YOUTUBE_EXECUTION_MODE = "DirectSearchControlPlane";
            function textValue(value) {{ return typeof value === "string" ? value : ""; }}
            {functions}
            {ready_function}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const ready = normalizeYoutubeVideo({{
              videoId: "abcdefghijk",
              title: "Authorized driving source",
              channelId: "channel-1",
              channelTitle: "Channel",
              publishedAt: "2026-12-07T00:00:00Z",
              watchUrl: "https://www.youtube.com/watch?v=abcdefghijk",
              drivingStatus: "Eligible",
              duplicateStatus: "Unique",
              rightsStatus: "AuthorizedForAnalysis",
              mediaStatus: "Available",
              mediaSha256: "a".repeat(64),
              mediaLocator: "s3://authorized/video.mp4"
            }});
            const metadataOnly = normalizeYoutubeVideo({{
              ...ready,
              videoId: "lmnopqrstuv",
              watchUrl: "https://www.youtube.com/watch?v=lmnopqrstuv",
              rightsStatus: "MetadataOnly",
              mediaStatus: "Missing",
              mediaSha256: "",
              mediaLocator: ""
            }});
            assert(youtubeVideoReady(ready), "authorized unique driving media is ready");
            assert(!youtubeVideoReady(metadataOnly), "metadata-only video is never ready");
            assert(!youtubeVideoReady({{...ready, duplicateStatus: "NearDuplicate"}}), "near duplicate is not automatically queued");
            assert(youtubeVideoDisplayState(ready) === "AutoAnalysisEligible", "ready media uses an explicit automatic-analysis state");
            assert(youtubeVideoDisplayState(metadataOnly) === "MetadataOnly", "metadata discovery is not shown as a generic block");
            assert(youtubeVideoDisplayState({{...ready, mediaStatus: "Missing", mediaSha256: "", mediaLocator: ""}}) === "AwaitingAuthorizedMedia", "missing authorized media has an actionable state");

            const validBatch = {{
              kind: "youtube-video-discovery-batch",
              schemaVersion: "1.0.0",
              run: {{id: "YT-RUN-1", source: "YouTubeDataAPIv3", retrievedAt: "2026-12-07T00:00:00Z", watermark: "2026-12-06T00:00:00Z", policyVersion: "YouTubeMetadataDiscovery-v1"}},
              videos: [ready, metadataOnly]
            }};
            assert(youtubeDiscoveryBatchErrors(validBatch).length === 0, "valid batch passes");
            const duplicateBatch = {{...validBatch, videos: [ready, {{...ready}}]}};
            assert(youtubeDiscoveryBatchErrors(duplicateBatch).some(error => error.indexOf("중복") >= 0), "duplicate video ID is rejected");
            const missingMediaProof = {{...validBatch, videos: [{{...ready, mediaSha256: ""}}]}};
            assert(youtubeDiscoveryBatchErrors(missingMediaProof).some(error => error.indexOf("SHA-256") >= 0), "available media needs proof and locator");
            JSON.stringify({{
              validErrors: youtubeDiscoveryBatchErrors(validBatch).length,
              ready: youtubeVideoReady(ready),
              metadataOnlyReady: youtubeVideoReady(metadataOnly),
              metadataState: youtubeVideoDisplayState(metadataOnly)
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["validErrors"], 0)
        self.assertTrue(result["ready"])
        self.assertFalse(result["metadataOnlyReady"])
        self.assertEqual(result["metadataState"], "MetadataOnly")


if __name__ == "__main__":
    unittest.main()
