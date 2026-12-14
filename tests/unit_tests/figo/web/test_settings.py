"""``figo web``'s settings: where the checkout, packs, and uploads are, and the token."""

from __future__ import annotations

from pathlib import Path

import pytest

from figo.web.settings import Settings


def test_settings_find_the_checkout_and_the_data(isolated_home: Path) -> None:
    settings = Settings.load()
    # The extension comes from the checkout; data from the user's home.
    assert settings.extension == settings.checkout / "pi"
    assert (settings.extension / "figo" / "index.ts").is_file()
    assert settings.packs == isolated_home / "packs"
    assert settings.uploads == isolated_home / "cache" / "web-uploads"
    assert settings.sessions == isolated_home / ".pi-web-sessions"
    assert settings.host == "127.0.0.1" and settings.port == 3090


def test_a_checkout_without_the_extension_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match=str(tmp_path)):
        Settings.load(checkout=tmp_path)


def test_each_settings_has_its_own_token() -> None:
    first, second = Settings.load(), Settings.load()
    assert first.token != second.token
    assert len(first.token) >= 32
