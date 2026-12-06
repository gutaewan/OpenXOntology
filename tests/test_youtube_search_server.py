import errno
import json
import unittest
from datetime import datetime, timezone

from tools.youtube_search_server import (
    DISCOVERY_POLICY_VERSION,
    VideoJobManager,
    bind_loopback_server,
    discover_youtube_videos,
    is_driving_metadata,
)


class YoutubeSearchServerTests(unittest.TestCase):
    def test_video_job_manager_reports_unknown_job(self):
        manager = VideoJobManager()
        self.assertIsNone(manager.get("missing"))
        self.assertIsNone(manager.stop("missing"))

    def test_default_bind_skips_an_occupied_port(self):
        attempts = []
        sentinel = object()

        def fake_server_factory(address, handler):
            attempts.append(address)
            if address[1] == 8765:
                raise OSError(errno.EADDRINUSE, "occupied")
            return sentinel

        server, selected, occupied = bind_loopback_server(
            8765,
            allow_fallback=True,
            server_factory=fake_server_factory,
        )
        self.assertIs(server, sentinel)
        self.assertEqual(selected, 8766)
        self.assertEqual(occupied, (8765,))
        self.assertEqual(attempts, [("127.0.0.1", 8765), ("127.0.0.1", 8766)])

    def test_explicit_occupied_port_does_not_silently_move(self):
        def fake_server_factory(address, handler):
            raise OSError(errno.EADDRINUSE, "occupied")

        with self.assertRaises(OSError) as context:
            bind_loopback_server(
                8765,
                allow_fallback=False,
                server_factory=fake_server_factory,
            )
        self.assertEqual(context.exception.errno, errno.EADDRINUSE)

    def test_metadata_classifier_rejects_simulated_driving(self):
        self.assertTrue(is_driving_metadata("Night highway driving POV", "dashcam road trip"))
        self.assertTrue(is_driving_metadata("야간 차량 주행", "고속도로 블랙박스"))
        self.assertFalse(is_driving_metadata("BeamNG driving gameplay", "car simulator"))
        self.assertFalse(is_driving_metadata("Cooking tutorial", "kitchen"))

    def test_direct_search_deduplicates_enriches_and_marks_similar_titles(self):
        calls = []
        detail_records = {
            "DRIVE000001": self._detail("DRIVE000001", "Morning highway driving", "dashcam road"),
            "GAMEPLAY001": self._detail("GAMEPLAY001", "BeamNG driving gameplay", "car simulator"),
            "DUPTITLE001": self._detail("DUPTITLE001", "Night road driving", "dashcam traffic"),
            "DUPTITLE002": self._detail("DUPTITLE002", "Night road driving", "dashcam traffic"),
        }

        def fake_get(resource, params, api_key):
            self.assertEqual(api_key, "secret-not-returned")
            calls.append((resource, dict(params)))
            if resource == "search":
                return {
                    "items": [
                        {"id": {"videoId": video_id}, "snippet": {}}
                        for video_id in detail_records
                    ]
                }
            requested = params["id"].split(",")
            return {"items": [detail_records[video_id] for video_id in requested]}

        batch = discover_youtube_videos(
            "secret-not-returned",
            known_video_ids=[],
            last_retrieved_at="2026-12-06T12:00:00Z",
            now=datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc),
            api_get=fake_get,
        )

        self.assertEqual(batch["kind"], "youtube-video-discovery-batch")
        self.assertNotIn("secret-not-returned", json.dumps(batch))
        self.assertEqual(batch["run"]["policyVersion"], DISCOVERY_POLICY_VERSION)
        self.assertEqual(batch["run"]["watermark"], "2026-12-05T12:00:00Z")
        self.assertEqual([call[0] for call in calls], ["search", "search", "videos"])
        for _, params in calls[:2]:
            self.assertEqual(params["type"], "video")
            self.assertEqual(params["order"], "date")
            self.assertEqual(params["videoEmbeddable"], "true")
            self.assertEqual(params["eventType"], "none")

        videos = {video["videoId"]: video for video in batch["videos"]}
        self.assertNotIn("GAMEPLAY001", videos)
        self.assertEqual(set(videos), {"DRIVE000001", "DUPTITLE001", "DUPTITLE002"})
        self.assertTrue(all(video["rightsStatus"] == "MetadataOnly" for video in videos.values()))
        self.assertTrue(all(video["mediaStatus"] == "Missing" for video in videos.values()))
        duplicate_states = {videos["DUPTITLE001"]["duplicateStatus"], videos["DUPTITLE002"]["duplicateStatus"]}
        self.assertEqual(duplicate_states, {"Unique", "NearDuplicate"})
        similar = next(video for video in videos.values() if video["duplicateStatus"] == "NearDuplicate")
        self.assertIn(similar["duplicateOf"], {"DUPTITLE001", "DUPTITLE002"})

    def test_known_video_ids_are_not_returned_or_enriched(self):
        requested_ids = []

        def fake_get(resource, params, api_key):
            if resource == "search":
                return {"items": [{"id": {"videoId": "DRIVE000001"}, "snippet": {}}]}
            requested_ids.extend(params["id"].split(","))
            return {"items": []}

        batch = discover_youtube_videos(
            "secret",
            known_video_ids=["DRIVE000001"],
            now=datetime(2026, 12, 7, tzinfo=timezone.utc),
            api_get=fake_get,
        )
        self.assertEqual(batch["videos"], [])
        self.assertEqual(requested_ids, [])

    @staticmethod
    def _detail(video_id, title, description):
        return {
            "id": video_id,
            "snippet": {
                "title": title,
                "description": description,
                "channelId": "channel-1",
                "channelTitle": "Road Channel",
                "publishedAt": "2026-12-06T22:00:00Z",
            },
            "contentDetails": {"duration": "PT2M10S"},
            "status": {
                "privacyStatus": "public",
                "uploadStatus": "processed",
                "license": "youtube",
                "embeddable": True,
            },
        }


if __name__ == "__main__":
    unittest.main()
