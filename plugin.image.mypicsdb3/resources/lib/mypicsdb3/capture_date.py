"""Resolve indexed capture dates consistently without changing source files."""
from .models import MetadataResult
from .utils import local_datetime_from_timestamp


FILE_MTIME_SOURCE = "File mtime fallback"


def resolve_capture_date(metadata: MetadataResult, mtime: float, settings,
                         media_type: str = "picture") -> None:
    if metadata.taken_at:
        return
    metadata.taken_at = None
    metadata.taken_source = None
    if media_type == "picture" and not getattr(settings, "use_file_mtime_fallback", True):
        return
    try:
        metadata.taken_at = local_datetime_from_timestamp(mtime)
    except (ValueError, TypeError, OverflowError, OSError):
        return
    metadata.taken_source = FILE_MTIME_SOURCE
