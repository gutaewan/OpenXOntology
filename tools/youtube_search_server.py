#!/usr/bin/env python3
"""Serve the workbench, YouTube metadata discovery, and local video analysis.

The API key is read from ``YOUTUBE_API_KEY`` and is never returned to the
browser. YouTube access retrieves metadata only; actual frames come exclusively
from a separately authorized local file uploaded by the user.
"""

from __future__ import annotations

import argparse
import errno
import html
import json
import os
import re
import socket
import threading
import unicodedata
import uuid
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Type

try:
    from tools.video_analysis_worker import analyze_authorized_video, load_approved_model
except ModuleNotFoundError:  # direct ``python tools/youtube_search_server.py`` execution
    from video_analysis_worker import analyze_authorized_video, load_approved_model


ROOT = Path(__file__).resolve().parents[1]
YOUTUBE_API_ORIGIN = "https://youtube.googleapis.com"
MAX_API_RESPONSE_BYTES = 2_000_000
MAX_REQUEST_BYTES = 64_000
DEFAULT_MAX_VIDEO_BYTES = 2_000_000_000
DISCOVERY_POLICY_VERSION = "YouTubeDirectMetadataSearch-v1"
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
DEFAULT_QUERIES = (
    "vehicle driving dashcam POV road",
    "차량 주행 블랙박스 도로",
)
POSITIVE_TERMS = (
    "driving", "drive", "dashcam", "road", "highway", "motorway", "traffic",
    "braking", "brake", "acceleration", "test drive", "pov",
    "주행", "운전", "블랙박스", "도로", "고속도로", "교통", "브레이크", "제동", "가속", "시승",
)
NEGATIVE_TERMS = (
    "gameplay", "video game", "simulator", "beamng", "forza", "gta ",
    "gran turismo", "assetto corsa", "sim racing", "rc car", "toy car", "animation",
    "게임", "시뮬레이터", "장난감 자동차", "애니메이션",
)


class YouTubeAPIError(RuntimeError):
    """A redacted YouTube API failure safe to show in the local UI."""


class VideoJobManager:
    """In-process cooperative job manager for authorized local video files."""

    def __init__(self) -> None:
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._stops: Dict[str, threading.Event] = {}
        self._lock = threading.Lock()

    def create(self, video_path: Path, *, rights_basis: str, rights_proof_ref: str, discovery_ref: str) -> Dict[str, Any]:
        job_id = f"VIDEO-JOB-{uuid.uuid4().hex[:12]}"
        job = {"id": job_id, "state": "Queued", "progress": 0.0, "message": "분석 대기 중", "createdAt": iso_z(utc_now()), "result": None, "error": ""}
        stop = threading.Event()
        with self._lock:
            self._jobs[job_id] = job
            self._stops[job_id] = stop
        thread = threading.Thread(
            target=self._run,
            args=(job_id, video_path, rights_basis, rights_proof_ref, discovery_ref),
            name=job_id,
            daemon=True,
        )
        thread.start()
        return self.get(job_id) or job

    def _run(self, job_id: str, video_path: Path, rights_basis: str, rights_proof_ref: str, discovery_ref: str) -> None:
        self._update(job_id, state="Running", message="실제 프레임 분석 시작")
        try:
            result = analyze_authorized_video(
                video_path,
                rights_basis=rights_basis,
                rights_proof_ref=rights_proof_ref,
                discovery_ref=discovery_ref,
                stop_event=self._stops[job_id],
                progress=lambda value, message: self._update(job_id, progress=round(value, 4), message=message),
            )
            self._update(job_id, state=result["analysis"]["state"], progress=1.0, message="분석 종료", result=result)
        except Exception as error:  # the UI receives a redacted local diagnostic, never a traceback
            self._update(job_id, state="Failed", message="분석 실패", error=compact_text(error, 1000))

    def _update(self, job_id: str, **changes: Any) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update(changes)

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            return json.loads(json.dumps(job, ensure_ascii=False)) if job else None

    def stop(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            stop = self._stops.get(job_id)
            if not job or not stop:
                return None
            if job["state"] in {"Queued", "Running"}:
                stop.set()
                job.update(state="StopRequested", message="구간 경계에서 협력적 정지 요청")
            return json.loads(json.dumps(job, ensure_ascii=False))


class AllowListedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request:
        parsed = urllib.parse.urlparse(newurl)
        if parsed.scheme != "https" or parsed.hostname != "youtube.googleapis.com":
            raise YouTubeAPIError("YouTube API가 허용되지 않은 주소로 이동하려 했습니다.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_z(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_timestamp(value: Any) -> Optional[datetime]:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def compact_text(value: Any, maximum: int) -> str:
    text = " ".join(html.unescape(str(value or "")).split())
    return text[:maximum]


def normalized_text(value: Any) -> str:
    return " ".join(unicodedata.normalize("NFKC", str(value or "")).casefold().split())


def is_driving_metadata(title: str, description: str) -> bool:
    searchable = normalized_text(f"{title} {description}")
    return any(term in searchable for term in POSITIVE_TERMS) and not any(
        term in searchable for term in NEGATIVE_TERMS
    )


def request_youtube_json(resource: str, params: Mapping[str, Any], api_key: str) -> Dict[str, Any]:
    if resource not in {"search", "videos"}:
        raise ValueError("Unsupported YouTube API resource")
    query = urllib.parse.urlencode({**params, "key": api_key})
    request = urllib.request.Request(
        f"{YOUTUBE_API_ORIGIN}/youtube/v3/{resource}?{query}",
        headers={"Accept": "application/json", "User-Agent": "OpenXOntologyYouTubeSearch/1.0"},
    )
    opener = urllib.request.build_opener(AllowListedRedirectHandler())
    try:
        with opener.open(request, timeout=20) as response:
            payload = response.read(MAX_API_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as error:
        message = ""
        try:
            body = error.read(64_000)
            parsed = json.loads(body.decode("utf-8"))
            message = compact_text(parsed.get("error", {}).get("message"), 300)
        except (ValueError, UnicodeDecodeError, AttributeError):
            message = ""
        suffix = f": {message}" if message else ""
        raise YouTubeAPIError(f"YouTube API 요청 실패 (HTTP {error.code}){suffix}") from None
    except (urllib.error.URLError, socket.timeout, TimeoutError):
        raise YouTubeAPIError("YouTube API에 연결하지 못했습니다.") from None
    if len(payload) > MAX_API_RESPONSE_BYTES:
        raise YouTubeAPIError("YouTube API 응답이 허용 크기를 초과했습니다.")
    try:
        result = json.loads(payload.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise YouTubeAPIError("YouTube API가 올바른 JSON을 반환하지 않았습니다.") from None
    if not isinstance(result, dict):
        raise YouTubeAPIError("YouTube API 응답 형식이 올바르지 않습니다.")
    return result


APIGet = Callable[[str, Mapping[str, Any], str], Dict[str, Any]]


def discover_youtube_videos(
    api_key: str,
    *,
    known_video_ids: Iterable[str] = (),
    last_retrieved_at: Optional[str] = None,
    now: Optional[datetime] = None,
    lookback_days: int = 7,
    max_results: int = 25,
    queries: Sequence[str] = DEFAULT_QUERIES,
    api_get: APIGet = request_youtube_json,
) -> Dict[str, Any]:
    current = (now or utc_now()).astimezone(timezone.utc)
    bounded_lookback = max(1, min(30, int(lookback_days)))
    bounded_max = max(1, min(50, int(max_results)))
    lower_bound = current - timedelta(days=bounded_lookback)
    prior = parse_timestamp(last_retrieved_at)
    if prior:
        lower_bound = max(lower_bound, prior - timedelta(hours=24))
    known = {value for value in known_video_ids if isinstance(value, str) and VIDEO_ID_RE.fullmatch(value)}

    search_items: Dict[str, Dict[str, Any]] = {}
    per_query = max(5, min(25, (bounded_max + max(1, len(queries)) - 1) // max(1, len(queries))))
    for query in [item.strip() for item in queries if item.strip()]:
        response = api_get(
            "search",
            {
                "part": "snippet",
                "type": "video",
                "q": query,
                "publishedAfter": iso_z(lower_bound),
                "order": "date",
                "maxResults": per_query,
                "safeSearch": "moderate",
                "videoEmbeddable": "true",
                "eventType": "none",
            },
            api_key,
        )
        for item in response.get("items", []):
            video_id = item.get("id", {}).get("videoId") if isinstance(item, dict) else None
            if isinstance(video_id, str) and VIDEO_ID_RE.fullmatch(video_id) and video_id not in known:
                search_items.setdefault(video_id, item)

    selected_ids = list(search_items)[:bounded_max]
    details_by_id: Dict[str, Dict[str, Any]] = {}
    if selected_ids:
        response = api_get(
            "videos",
            {"part": "snippet,contentDetails,status", "id": ",".join(selected_ids)},
            api_key,
        )
        details_by_id = {
            item.get("id"): item
            for item in response.get("items", [])
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        }

    videos: List[Dict[str, Any]] = []
    title_owner: Dict[str, str] = {}
    for video_id in selected_ids:
        detail = details_by_id.get(video_id)
        if not detail:
            continue
        snippet = detail.get("snippet", {})
        status = detail.get("status", {})
        title = compact_text(snippet.get("title"), 500)
        description = compact_text(snippet.get("description"), 4_000)
        channel_id = compact_text(snippet.get("channelId"), 128)
        channel_title = compact_text(snippet.get("channelTitle"), 500)
        published_at = compact_text(snippet.get("publishedAt"), 64)
        if not title or not channel_id or not channel_title or not parse_timestamp(published_at) or not is_driving_metadata(title, description):
            continue
        if status.get("privacyStatus") not in {None, "public"} or status.get("uploadStatus") not in {None, "processed"}:
            continue
        title_key = normalized_text(title)
        duplicate_of = title_owner.get(title_key, "")
        duplicate_status = "NearDuplicate" if duplicate_of else "Unique"
        title_owner.setdefault(title_key, video_id)
        videos.append(
            {
                "videoId": video_id,
                "title": title,
                "channelId": channel_id,
                "channelTitle": channel_title,
                "publishedAt": published_at,
                "watchUrl": f"https://www.youtube.com/watch?v={video_id}",
                "duration": compact_text(detail.get("contentDetails", {}).get("duration"), 64),
                "license": status.get("license") if status.get("license") in {"creativeCommon", "youtube"} else "unknown",
                "embeddable": status.get("embeddable") if isinstance(status.get("embeddable"), bool) else None,
                "drivingStatus": "NeedsReview",
                "duplicateStatus": duplicate_status,
                "duplicateOf": duplicate_of,
                "rightsStatus": "MetadataOnly",
                "mediaStatus": "Missing",
                "diagnostic": (
                    "제목이 같은 별도 video ID가 있어 유사 후보로 표시했습니다. "
                    if duplicate_of
                    else "시스템 검색어와 제목·설명 metadata가 일치한 차량 주행 후보입니다. "
                ) + "영상 내용과 분석 권리는 사람이 별도로 확인해야 합니다.",
            }
        )

    videos.sort(key=lambda item: (item["publishedAt"], item["videoId"]), reverse=True)
    retrieved_at = iso_z(current)
    return {
        "kind": "youtube-video-discovery-batch",
        "schemaVersion": "1.0.0",
        "run": {
            "id": f"YT-RUN-{current.strftime('%Y%m%dT%H%M%SZ')}",
            "retrievedAt": retrieved_at,
            "source": "YouTubeDataAPIv3",
            "watermark": iso_z(lower_bound),
            "policyVersion": DISCOVERY_POLICY_VERSION,
            "quotaPolicy": "search.list + videos.list; verify the current project quota in Google Cloud Console",
            "metadataRefreshBy": iso_z(current + timedelta(days=30)),
        },
        "videos": videos,
    }


class YouTubeWorkbenchHandler(SimpleHTTPRequestHandler):
    server_version = "OpenXOntologyYouTubeWorkbench/1.0"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def _send_json(self, status: int, payload: Mapping[str, Any]) -> None:
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(encoded)

    def do_POST(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        stop_match = re.fullmatch(r"/api/video/jobs/([A-Za-z0-9-]+)/stop", path)
        if path == "/api/video/analyze":
            self._handle_video_upload()
            return
        if stop_match:
            job = self.server.video_job_manager.stop(stop_match.group(1))  # type: ignore[attr-defined]
            self._send_json(200 if job else 404, {"job": job} if job else {"error": "작업을 찾을 수 없습니다."})
            return
        if path != "/api/youtube/search":
            self._send_json(404, {"error": "Not found"})
            return
        if not self.server.youtube_api_key:  # type: ignore[attr-defined]
            self._send_json(503, {"error": "YouTube 검색에는 YOUTUBE_API_KEY 환경변수가 필요합니다."})
            return
        if self.headers.get_content_type() != "application/json":
            self._send_json(415, {"error": "application/json 요청이 필요합니다."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if length < 0 or length > MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "요청 크기가 허용 범위를 초과했습니다."})
            return
        try:
            raw = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            self._send_json(400, {"error": "올바른 JSON 요청이 필요합니다."})
            return
        if not isinstance(raw, dict):
            self._send_json(400, {"error": "JSON object 요청이 필요합니다."})
            return
        known = raw.get("knownVideoIds", [])
        if not isinstance(known, list) or len(known) > 2_000:
            self._send_json(400, {"error": "knownVideoIds는 최대 2,000개의 배열이어야 합니다."})
            return
        try:
            payload = discover_youtube_videos(
                self.server.youtube_api_key,  # type: ignore[attr-defined]
                known_video_ids=known,
                last_retrieved_at=raw.get("lastRetrievedAt"),
                lookback_days=self.server.lookback_days,  # type: ignore[attr-defined]
                max_results=self.server.max_results,  # type: ignore[attr-defined]
                queries=self.server.queries,  # type: ignore[attr-defined]
            )
        except YouTubeAPIError as error:
            self._send_json(502, {"error": str(error)})
            return
        self._send_json(200, payload)

    def do_GET(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        match = re.fullmatch(r"/api/video/jobs/([A-Za-z0-9-]+)", path)
        if match:
            job = self.server.video_job_manager.get(match.group(1))  # type: ignore[attr-defined]
            self._send_json(200 if job else 404, {"job": job} if job else {"error": "작업을 찾을 수 없습니다."})
            return
        super().do_GET()

    def _handle_video_upload(self) -> None:
        rights_basis = compact_text(self.headers.get("X-Rights-Basis"), 64)
        rights_proof = compact_text(urllib.parse.unquote(self.headers.get("X-Rights-Proof", "")), 500)
        discovery_ref = compact_text(urllib.parse.unquote(self.headers.get("X-Discovery-Ref", "")), 500)
        if rights_basis not in {"Owned", "CreatorProvided", "ContractLicensed", "WrittenPermission"} or not rights_proof:
            self._send_json(400, {"error": "허용된 권리 근거와 권리 증빙 참조가 필요합니다."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        maximum = self.server.max_video_bytes  # type: ignore[attr-defined]
        if length <= 0 or length > maximum:
            self._send_json(413, {"error": f"영상 파일은 1~{maximum} byte 범위여야 합니다."})
            return
        try:
            load_approved_model()
        except (OSError, ValueError, RuntimeError) as error:
            self._send_json(503, {"error": str(error)})
            return
        original = urllib.parse.unquote(self.headers.get("X-Video-Filename", "video.bin"))
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(original).name)[:180] or "video.bin"
        upload_dir = ROOT / ".local" / "video-inputs"
        upload_dir.mkdir(parents=True, exist_ok=True)
        destination = upload_dir / f"{uuid.uuid4().hex}-{safe_name}"
        remaining = length
        try:
            with destination.open("xb") as stream:
                while remaining:
                    block = self.rfile.read(min(1024 * 1024, remaining))
                    if not block:
                        raise ValueError("영상 업로드가 Content-Length보다 먼저 종료되었습니다.")
                    stream.write(block)
                    remaining -= len(block)
        except (OSError, ValueError) as error:
            destination.unlink(missing_ok=True)
            self._send_json(400, {"error": compact_text(error, 500)})
            return
        job = self.server.video_job_manager.create(  # type: ignore[attr-defined]
            destination, rights_basis=rights_basis, rights_proof_ref=rights_proof, discovery_ref=discovery_ref
        )
        self._send_json(202, {"job": job})


def configured_queries() -> Sequence[str]:
    raw = os.environ.get("YOUTUBE_SEARCH_QUERIES", "")
    values = tuple(value.strip() for value in raw.split("||") if value.strip())
    return values or DEFAULT_QUERIES


def bounded_environment_integer(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.environ.get(name, str(default)))
    except ValueError:
        value = default
    return max(minimum, min(maximum, value))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Serve the workbench with direct YouTube metadata search")
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="loopback HTTP port; when omitted, start at 8765 and skip occupied ports",
    )
    return parser


ServerFactory = Callable[[Tuple[str, int], Type[SimpleHTTPRequestHandler]], ThreadingHTTPServer]


def bind_loopback_server(
    preferred_port: int,
    *,
    allow_fallback: bool,
    server_factory: ServerFactory = ThreadingHTTPServer,
) -> Tuple[ThreadingHTTPServer, int, Sequence[int]]:
    if preferred_port < 1 or preferred_port > 65535:
        raise ValueError("port must be between 1 and 65535")
    attempts = range(preferred_port, min(65535, preferred_port + (20 if allow_fallback else 0)) + 1)
    occupied: List[int] = []
    for port in attempts:
        try:
            return server_factory(("127.0.0.1", port), YouTubeWorkbenchHandler), port, tuple(occupied)
        except OSError as error:
            if error.errno != errno.EADDRINUSE:
                raise
            occupied.append(port)
    tried = f"{preferred_port}~{attempts.stop - 1}" if allow_fallback else str(preferred_port)
    raise OSError(errno.EADDRINUSE, f"loopback port {tried} is already in use")


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    environment_port = os.environ.get("YOUTUBE_PORT", "").strip()
    try:
        preferred_port = args.port if args.port is not None else int(environment_port or "8765")
    except ValueError:
        raise SystemExit("YOUTUBE_PORT는 1~65535 범위의 정수여야 합니다.") from None
    explicit_port = args.port is not None or bool(environment_port)
    try:
        server, selected_port, occupied = bind_loopback_server(
            preferred_port,
            allow_fallback=not explicit_port,
        )
    except ValueError:
        raise SystemExit("포트는 1~65535 범위여야 합니다.") from None
    except OSError as error:
        if error.errno == errno.EADDRINUSE:
            raise SystemExit(
                f"127.0.0.1:{preferred_port} 포트가 사용 중입니다. "
                "실행 중인 서버를 사용하거나 YOUTUBE_PORT=8766 또는 --port 8766을 지정하세요."
            ) from None
        raise
    server.youtube_api_key = api_key  # type: ignore[attr-defined]
    server.lookback_days = bounded_environment_integer("YOUTUBE_LOOKBACK_DAYS", 7, 1, 30)  # type: ignore[attr-defined]
    server.max_results = bounded_environment_integer("YOUTUBE_MAX_RESULTS", 25, 1, 50)  # type: ignore[attr-defined]
    server.queries = configured_queries()  # type: ignore[attr-defined]
    server.video_job_manager = VideoJobManager()  # type: ignore[attr-defined]
    server.max_video_bytes = bounded_environment_integer("VIDEO_MAX_UPLOAD_BYTES", DEFAULT_MAX_VIDEO_BYTES, 1_000_000, 5_000_000_000)  # type: ignore[attr-defined]
    if occupied:
        print(f"Port {', '.join(map(str, occupied))} is already in use; selected {selected_port}.")
    print(f"OpenXOntology workbench: http://127.0.0.1:{selected_port}/visualization/openxontology.html")
    print("Authorized local-video analysis is enabled. YouTube metadata search: " + ("enabled" if api_key else "disabled (YOUTUBE_API_KEY not set)"))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
