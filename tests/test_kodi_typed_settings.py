from __future__ import annotations

import types

from mypicsdb3 import kodi


class TypedSettings:
    def getInt(self, setting_id):
        if setting_id == "home_widget_limit":
            return 39
        raise KeyError(setting_id)

    def getBool(self, setting_id):
        raise KeyError(setting_id)

    def getString(self, setting_id):
        raise KeyError(setting_id)


class AddonWithTypedSettings:
    def getSettings(self):
        return TypedSettings()

    def getSetting(self, setting_id):
        values = {
            "home_widget_limit": "10",
            "widget_limit": "15",
            "browser_page_size": "100",
        }
        return values.get(setting_id, "")


class LegacyAddon:
    def getSetting(self, setting_id):
        return "27" if setting_id == "home_widget_limit" else ""


def context_for(addon):
    context = kodi.KodiContext.__new__(kodi.KodiContext)
    context.addon = addon
    context.profile_path = "/tmp/mypicsdb3"
    return context


def test_kodi_20_typed_integer_setting_wins_over_stale_legacy_string():
    settings = context_for(AddonWithTypedSettings()).load_settings()

    assert settings.home_widget_limit == 39
    assert settings.widget_limit == 39
    assert settings.browser_page_size == 100


def test_legacy_setting_reader_remains_supported():
    settings = context_for(LegacyAddon()).load_settings()

    assert settings.home_widget_limit == 27
    assert settings.widget_limit == 27


def test_gui_language_tag_prefers_iso_639_1_with_region(monkeypatch):
    module = types.SimpleNamespace(
        ISO_639_1=1,
        ISO_639_2=2,
        getLanguage=lambda language_format, region=False: (
            "sv_SE" if language_format == 1 and region else "swe"
        ),
    )
    monkeypatch.setattr(kodi, "xbmc", module)

    assert context_for(LegacyAddon()).gui_language_tag() == "sv-SE"


def test_translate_ignores_noncallable_vfs_hook_and_uses_legacy_fallback(monkeypatch):
    monkeypatch.setattr(kodi, "xbmcvfs", types.SimpleNamespace(translatePath=None))
    monkeypatch.setattr(
        kodi,
        "xbmc",
        types.SimpleNamespace(translatePath=lambda path: "/translated/" + path),
    )

    assert kodi.KodiContext.translate("special://profile") == "/translated/special://profile"


def test_typed_capture_policy_false_wins_over_legacy_true():
    class Typed(TypedSettings):
        def getBool(self, setting_id):
            if setting_id == "use_file_mtime_fallback":
                return False
            return super().getBool(setting_id)

    class Addon(AddonWithTypedSettings):
        def getSettings(self):
            return Typed()

        def getSetting(self, setting_id):
            if setting_id == "use_file_mtime_fallback":
                return "true"
            return super().getSetting(setting_id)

    assert context_for(Addon()).load_settings().use_file_mtime_fallback is False
    assert context_for(LegacyAddon()).load_settings().use_file_mtime_fallback is True
