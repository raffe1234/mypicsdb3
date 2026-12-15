from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Tuple

from .preferences import DEFAULT_ALBUM_VIEW_MODE, normalize_album_view_mode
from .rating_policy import RATING_POLICY_ALL, normalize_rating_policy
from .utils import parse_bool, parse_int, split_csv, split_pipe


LEGACY_DEFAULT_PICTURE_EXTENSIONS = (
    "jpg",
    "jpeg",
    "png",
    "gif",
    "bmp",
    "tif",
    "tiff",
    "webp",
    "heic",
    "heif",
    "avif",
)
DEFAULT_PICTURE_EXTENSIONS = LEGACY_DEFAULT_PICTURE_EXTENSIONS + ("nef",)


def _picture_extensions(value: Any) -> Tuple[str, ...]:
    """Return configured extensions and upgrade the unchanged legacy default."""
    configured = split_csv(str(value or ""))
    if not configured or configured == LEGACY_DEFAULT_PICTURE_EXTENSIONS:
        return DEFAULT_PICTURE_EXTENSIONS
    return configured


@dataclass(frozen=True)
class Settings:
    profile_path: str
    database_backend: str = "sqlite"
    widget_limit: int = 10
    home_widget_limit: int = 10
    random_home_refresh_hours: int = 2
    browser_page_size: int = 100
    show_notifications: bool = True
    minimum_rating_policy: str = RATING_POLICY_ALL
    album_view_mode: int = DEFAULT_ALBUM_VIEW_MODE
    auto_scan: bool = False
    scan_interval_hours: int = 24
    startup_delay_seconds: int = 60
    pause_during_playback: bool = True
    extensions: Tuple[str, ...] = DEFAULT_PICTURE_EXTENSIONS
    include_videos: bool = False
    video_extensions: Tuple[str, ...] = ("mp4", "mov", "m4v", "mkv", "avi", "mpg", "mpeg", "mts", "m2ts", "webm")
    exclude_fragments: Tuple[str, ...] = ("@eadir", ".thumbnails", "#recycle", "@recycle")
    exclude_hidden: bool = True
    batch_size: int = 100
    read_xmp: bool = True
    read_iptc: bool = True
    use_file_mtime_fallback: bool = True
    store_gps: bool = False
    reverse_geocoding_enabled: bool = False
    reverse_geocoding_endpoint: str = "https://nominatim.openstreetmap.org"
    metadata_prefix_mb: int = 4
    deep_metadata_max_mb: int = 64
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_database: str = "mypicsdb3"
    mysql_username: str = "kodi"
    mysql_password: str = ""
    mysql_auto_create: bool = False
    mysql_connect_timeout: int = 5
    missing_retention_days: int = 30
    debug_logging: bool = False

    @property
    def sqlite_path(self) -> str:
        return self.profile_path.rstrip("/\\") + "/mypicsdb3.sqlite"


def resolve_home_widget_limit(
    widget_value: Any, legacy_home_value: Any, migration_complete: Any
) -> int:
    """Resolve the single home-row count across the 0.3.5 compatibility split.

    Version 0.3.5 introduced ``home_widget_limit`` beside the original
    ``widget_limit`` setting. Existing installations therefore often retained
    the user's real value in ``widget_limit`` while the new setting stayed at
    its default of 10. During the one-time migration, a non-default newer value
    wins only when the original setting is still at an old/default value.
    Afterwards ``widget_limit`` is the sole source of truth.
    """
    widget_limit = parse_int(widget_value, 10, 4, 40)
    legacy_home_limit = parse_int(legacy_home_value, 10, 4, 40)
    if parse_bool(migration_complete, False):
        return widget_limit
    if legacy_home_limit != 10 and widget_limit in {10, 15}:
        return legacy_home_limit
    return widget_limit


def from_getter(getter: Callable[[str], Any], profile_path: str) -> Settings:
    backend = str(getter("database_backend") or "sqlite").strip().lower()
    if backend not in {"sqlite", "mysql"}:
        backend = "sqlite"
    home_widget_limit = resolve_home_widget_limit(
        getter("widget_limit"),
        getter("home_widget_limit"),
        getter("home_widget_limit_migrated_v2"),
    )
    fallback = getter("use_file_mtime_fallback")
    return Settings(
        profile_path=profile_path,
        database_backend=backend,
        widget_limit=home_widget_limit,
        home_widget_limit=home_widget_limit,
        random_home_refresh_hours=parse_int(
            getter("random_home_refresh_hours"), 2, 1, 720
        ),
        browser_page_size=parse_int(getter("browser_page_size"), 100, 10, 500),
        show_notifications=parse_bool(getter("show_notifications"), True),
        minimum_rating_policy=normalize_rating_policy(getter("minimum_rating_policy")),
        album_view_mode=normalize_album_view_mode(getter("album_view_mode")),
        auto_scan=parse_bool(getter("auto_scan"), False),
        scan_interval_hours=parse_int(getter("scan_interval_hours"), 24, 1, 720),
        startup_delay_seconds=parse_int(getter("startup_delay_seconds"), 60, 0, 3600),
        pause_during_playback=parse_bool(getter("pause_during_playback"), True),
        extensions=_picture_extensions(getter("extensions")),
        include_videos=parse_bool(getter("include_videos"), False),
        video_extensions=split_csv(str(getter("video_extensions") or "mp4,mov,m4v,mkv,avi,mpg,mpeg,mts,m2ts,webm")),
        exclude_fragments=split_pipe(str(getter("exclude_fragments") or "")),
        exclude_hidden=parse_bool(getter("exclude_hidden"), True),
        batch_size=parse_int(getter("batch_size"), 100, 10, 2000),
        read_xmp=parse_bool(getter("read_xmp"), True),
        read_iptc=parse_bool(getter("read_iptc"), True),
        use_file_mtime_fallback=parse_bool(
            None if fallback == "" else fallback, True
        ),
        store_gps=parse_bool(getter("store_gps"), False),
        reverse_geocoding_enabled=parse_bool(getter("reverse_geocoding_enabled"), False),
        reverse_geocoding_endpoint=str(
            getter("reverse_geocoding_endpoint") or "https://nominatim.openstreetmap.org"
        ).strip(),
        metadata_prefix_mb=parse_int(getter("metadata_prefix_mb"), 4, 1, 32),
        deep_metadata_max_mb=parse_int(getter("deep_metadata_max_mb"), 64, 1, 1024),
        mysql_host=str(getter("mysql_host") or "127.0.0.1").strip(),
        mysql_port=parse_int(getter("mysql_port"), 3306, 1, 65535),
        mysql_database=str(getter("mysql_database") or "mypicsdb3").strip(),
        mysql_username=str(getter("mysql_username") or "kodi").strip(),
        mysql_password=str(getter("mysql_password") or ""),
        mysql_auto_create=parse_bool(getter("mysql_auto_create"), False),
        mysql_connect_timeout=parse_int(getter("mysql_connect_timeout"), 5, 1, 60),
        missing_retention_days=parse_int(getter("missing_retention_days"), 30, 0, 3650),
        debug_logging=parse_bool(getter("debug_logging"), False),
    )
