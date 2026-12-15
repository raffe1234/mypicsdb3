from dataclasses import replace
import hashlib
import os

import pytest
from PIL import Image

from mypicsdb3.capture_date import FILE_MTIME_SOURCE, resolve_capture_date
from mypicsdb3.config import Settings, from_getter
from mypicsdb3.db.catalog import Catalog
from mypicsdb3.db.engine import DatabaseEngine
from mypicsdb3.filesystem import LocalFilesystem
from mypicsdb3.metadata_mapping import MetadataMappingRule, metadata_index_signature
from mypicsdb3.metadata_refresh import MetadataRefresher
from mypicsdb3.models import MetadataResult
from mypicsdb3.scanner import Scanner
from mypicsdb3.utils import stable_json_hash
from mypicsdb3.metadata_mapping import METADATA_EXTRACTOR_REVISION, metadata_mapping_signature


def test_default_and_signature(tmp_path):
    settings = Settings(str(tmp_path))
    assert from_getter(lambda key: '', str(tmp_path)).use_file_mtime_fallback is True
    assert from_getter(lambda key: False if key == 'use_file_mtime_fallback' else '', str(tmp_path)).use_file_mtime_fallback is False
    assert from_getter(lambda key: 'false' if key == 'use_file_mtime_fallback' else '', str(tmp_path)).use_file_mtime_fallback is False
    legacy_hash = stable_json_hash({
        'extractor_revision': METADATA_EXTRACTOR_REVISION,
        'mapping': metadata_mapping_signature(()),
        'settings': {'read_xmp': True, 'read_iptc': True, 'store_gps': False,
                     'metadata_prefix_mb': 4, 'deep_metadata_max_mb': 64},
    })
    assert metadata_index_signature(settings) == legacy_hash
    assert metadata_index_signature(replace(settings, use_file_mtime_fallback=False)) != legacy_hash


@pytest.mark.parametrize('mtime', [None, float('nan'), float('inf'), 10**30])
def test_invalid_timestamp_is_unknown(tmp_path, mtime):
    result = MetadataResult(taken_source='stale')
    resolve_capture_date(result, mtime, Settings(str(tmp_path)))
    assert result.taken_at is None and result.taken_source is None


def make_images(root):
    root.mkdir()
    known = root / 'known.jpg'
    unknown = root / 'unknown.jpg'
    digitized = root / 'digitized.jpg'
    for path, tag in [(known, 36867), (unknown, None), (digitized, 36868)]:
        exif = Image.Exif()
        if tag:
            exif[34665] = {tag: '1952:07:17 12:34:56' if tag == 36867 else '2001:08:19 12:00:00'}
        Image.new('RGB', (32, 32)).save(path, exif=exif)
        os.utime(path, (1720000000, 1720000000))
    (root / 'clip.mp4').write_bytes(b'video placeholder')
    os.utime(root / 'clip.mp4', (1720000000, 1720000000))
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}


def exercise_catalog(settings, root):
    hashes = make_images(root)
    settings = replace(settings, include_videos=True, read_iptc=False)
    off = replace(settings, use_file_mtime_fallback=False)
    catalog = Catalog(DatabaseEngine(settings))
    catalog.initialize()
    source = catalog.sync_sources([{'label': 'Photos', 'uri': str(root)}])[0]
    catalog.set_source_enabled(source.id, True)
    fs = LocalFilesystem()
    def scan(s):
        return Scanner(catalog, fs, s).scan_sources()
    def rows():
        return {r['filename']: r for r in catalog.recent_added(20)}
    assert scan(settings).pictures_added == 4
    before = rows()
    unknown_id = before['unknown.jpg']['id']
    assert before['unknown.jpg']['taken_source'] == FILE_MTIME_SOURCE
    assert str(before['known.jpg']['taken_at']) == '1952-07-17 12:34:56'
    assert str(before['digitized.jpg']['taken_at']) == '2001-08-19 12:00:00'
    assert catalog.toggle_favorite(unknown_id)
    collection_id = catalog.create_collection("Historical photos")
    assert catalog.add_picture_to_collection(collection_id, unknown_id)
    assert scan(settings).pictures_unchanged == 4
    assert scan(off).pictures_updated == 4
    after = rows()
    assert after['unknown.jpg']['id'] == unknown_id
    assert after['unknown.jpg']['taken_at'] is None
    assert after['unknown.jpg']['taken_source'] is None
    assert after['unknown.jpg']['discovered_at'] == before['unknown.jpg']['discovered_at']
    assert after['known.jpg']['taken_at'] == before['known.jpg']['taken_at']
    assert after['clip.mp4']['taken_at'] == before['clip.mp4']['taken_at']
    assert [r['id'] for r in catalog.favorites(20)] == [unknown_id]
    assert catalog.ordered_collection_picture_ids(collection_id) == [unknown_id]
    assert [r['id'] for r in catalog.pictures_without_date(20)] == [unknown_id]
    assert catalog.undated_summary()['picture_count'] == 1
    assert unknown_id not in [r['id'] for r in catalog.pictures_for_year(2024, 20)]
    assert unknown_id not in [r['id'] for r in catalog.on_this_day(7, 3, 2026, 20)]
    query = {'version': 1, 'root': {'type': 'group', 'children': [
        {'type': 'rule', 'field': 'taken_date', 'operator': 'is_null'}]}}
    assert [r['id'] for r in catalog.query_pictures(query, 20)] == [unknown_id]
    query['root']['children'] = [{'type': 'rule', 'field': 'taken_date', 'operator': 'between', 'from': '1900-01-01', 'to': '2100-01-01'}]
    assert unknown_id not in [r['id'] for r in catalog.query_pictures(query, 20)]
    assert scan(off).pictures_unchanged == 4
    assert scan(settings).pictures_updated == 4
    assert rows()['unknown.jpg']['taken_source'] == FILE_MTIME_SOURCE
    # Single, folder and all refresh apply the same policy, never changing scan dates.
    old = rows()['unknown.jpg']
    MetadataRefresher(catalog, fs, off).refresh_picture(unknown_id)
    assert rows()['unknown.jpg']['taken_at'] is None
    assert rows()['unknown.jpg']['last_seen_at'] == old['last_seen_at']
    MetadataRefresher(catalog, fs, settings).refresh_folder(old['folder_id'])
    assert rows()['unknown.jpg']['taken_source'] == FILE_MTIME_SOURCE
    MetadataRefresher(catalog, fs, off).refresh_all()
    assert rows()['unknown.jpg']['taken_at'] is None
    # Respect the user's existing mapping override.
    catalog.set_metadata_mapping_rule(MetadataMappingRule('exif', 'EXIF DateTimeDigitized', None, 20))
    assert scan(off).errors == 0
    assert rows()['digitized.jpg']['taken_at'] is None
    assert rows()['known.jpg']['taken_at'] == before['known.jpg']['taken_at']
    assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()} == hashes
    # Simulate a source that can be listed/stat'ed but not opened.
    class Unreadable(LocalFilesystem):
        def open_binary(self, path):
            raise OSError('offline')
    failed = Scanner(catalog, Unreadable(), settings).scan_sources()
    assert failed.errors >= 3
    assert rows()['known.jpg']['taken_at'] == before['known.jpg']['taken_at']
    with pytest.raises(OSError):
        MetadataRefresher(catalog, Unreadable(), settings).refresh_picture(before['known.jpg']['id'])
    assert rows()['known.jpg']['taken_at'] == before['known.jpg']['taken_at']


def test_capture_date_sqlite(tmp_path):
    exercise_catalog(Settings(str(tmp_path / 'profile')), tmp_path / 'photos')


def test_invalid_original_date_does_not_override_valid_digitized_date(tmp_path):
    from mypicsdb3.metadata import extract_metadata

    path = tmp_path / 'invalid.jpg'
    exif = Image.Exif()
    exif[34665] = {36867: '1952:99:17 12:34:56', 36868: '2001:08:19 12:00:00'}
    Image.new('RGB', (32, 32)).save(path, exif=exif)
    result = extract_metadata(str(path), LocalFilesystem(), Settings(str(tmp_path)), path.stat().st_size)
    assert result.taken_at == '2001-08-19 12:00:00'
    assert result.taken_source == 'EXIF DateTimeDigitized'
