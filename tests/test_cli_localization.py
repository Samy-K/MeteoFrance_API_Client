"""CLI localization and token-safety tests (no network)."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest


def test_main_source_selection_french(monkeypatch, capsys) -> None:
    """Drive only the source-selection prompts in main()."""
    import main as main_mod

    calls = {"mf": 0, "isd": 0}

    def fake_mf():
        calls["mf"] += 1
        return None, None, None, None, None

    def fake_isd():
        calls["isd"] += 1
        return None, None, None, None, None

    monkeypatch.setattr(main_mod, "_run_meteofrance", fake_mf)
    monkeypatch.setattr(main_mod, "_run_isd", fake_isd)

    inputs = iter(["1"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(inputs))

    main_mod.main()

    captured = capsys.readouterr()
    assert "Sélectionnez la source de données" in captured.out
    assert "Météo-France (API DPClim — stations françaises)" in captured.out
    assert "NOAA ISD-Lite (base mondiale)" in captured.out
    assert calls["mf"] == 1
    assert calls["isd"] == 0


def test_main_isd_source_selection_french(monkeypatch, capsys) -> None:
    import main as main_mod

    monkeypatch.setattr(
        main_mod,
        "_run_meteofrance",
        lambda: (None, None, None, None, None),
    )
    monkeypatch.setattr(
        main_mod,
        "_run_isd",
        lambda: (None, None, None, None, None),
    )
    monkeypatch.setattr("builtins.input", lambda _prompt="": "2")

    main_mod.main()
    captured = capsys.readouterr()
    assert "Sélectionnez la source de données" in captured.out


def test_confirm_yes_accepts_empty_and_rejects_non() -> None:
    import main as main_mod

    assert main_mod._confirm_yes.__doc__ is not None


def test_confirm_yes_behaviour(monkeypatch) -> None:
    import main as main_mod

    monkeypatch.setattr("builtins.input", lambda _p="": "")
    assert main_mod._confirm_yes("?") is True

    monkeypatch.setattr("builtins.input", lambda _p="": "O")
    assert main_mod._confirm_yes("?") is True

    for decline in ("n", "non", "no", "N", "NON"):
        monkeypatch.setattr("builtins.input", lambda _p="", d=decline: d)
        assert main_mod._confirm_yes("?") is False


def test_no_api_key_slice_in_main_source() -> None:
    source = Path("main.py").read_text(encoding="utf-8")
    assert "api_key[:32]" not in source
    assert "api_key[:" not in source


def test_credentials_log_does_not_leak_token(
    monkeypatch, tmp_path, caplog
) -> None:
    """_run_meteofrance must log credential status, never token content."""
    import main as main_mod

    cfg = tmp_path / "API_config.txt"
    secret = "SUPER_SECRET_TOKEN_VALUE_ABCDEF1234567890"
    cfg.write_text(
        "[Parameters]\n"
        f"APPLICATION_ID = app-id-xyz\n"
        f"TOKEN = \"{secret}\"\n"
        "DATA_SERVER = https://example.invalid\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def get_stations_list(self, _dept):
            return []

    monkeypatch.setattr(main_mod, "Client", FakeClient)

    inputs = iter(["1", "75"])  # mode dept, department 75 → empty list → return
    monkeypatch.setattr("builtins.input", lambda _p="": next(inputs))

    with caplog.at_level(logging.INFO):
        result = main_mod._run_meteofrance()

    assert result == (None, None, None, None, None)
    joined = "\n".join(r.message for r in caplog.records)
    assert secret not in joined
    assert "SUPER_SECRET" not in joined
    assert "app-id-xyz" not in joined
    assert "APPLICATION_ID configuré" in joined
    assert "TOKEN configuré" in joined


def test_cli_passes_application_id_when_token_empty(
    monkeypatch, tmp_path
) -> None:
    """CLI must forward APPLICATION_ID to Client when TOKEN is blank."""
    import main as main_mod

    (tmp_path / "API_config.txt").write_text(
        "[Parameters]\n"
        "APPLICATION_ID = oauth-client-credentials-test\n"
        "TOKEN =\n"
        "DATA_SERVER = https://example.invalid\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    captured: dict = {}

    class FakeClient:
        def __init__(self, api_key=None, application_id=None, base_url=None):
            captured["api_key"] = api_key
            captured["application_id"] = application_id
            captured["base_url"] = base_url

        def get_stations_list(self, _dept):
            return []

    monkeypatch.setattr(main_mod, "Client", FakeClient)
    inputs = iter(["1", "75"])
    monkeypatch.setattr("builtins.input", lambda _p="": next(inputs))

    result = main_mod._run_meteofrance()

    assert captured["api_key"] is None
    assert captured["application_id"] == "oauth-client-credentials-test"
    assert captured["base_url"] == "https://example.invalid"
    assert result == (None, None, None, None, None)


def test_cli_passes_token_when_application_id_empty(
    monkeypatch, tmp_path
) -> None:
    """CLI must forward TOKEN alone when APPLICATION_ID is blank."""
    import main as main_mod

    (tmp_path / "API_config.txt").write_text(
        "[Parameters]\n"
        "APPLICATION_ID =\n"
        "TOKEN = token-test\n"
        "DATA_SERVER = https://example.invalid\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    captured: dict = {}

    class FakeClient:
        def __init__(self, api_key=None, application_id=None, base_url=None):
            captured["api_key"] = api_key
            captured["application_id"] = application_id
            captured["base_url"] = base_url

        def get_stations_list(self, _dept):
            return []

    monkeypatch.setattr(main_mod, "Client", FakeClient)
    inputs = iter(["1", "75"])
    monkeypatch.setattr("builtins.input", lambda _p="": next(inputs))

    result = main_mod._run_meteofrance()

    assert captured["api_key"] == "token-test"
    assert captured["application_id"] is None
    assert captured["base_url"] == "https://example.invalid"
    assert result == (None, None, None, None, None)


def test_station_selector_empty_list_message_french() -> None:
    import pandas as pd
    from src.station_selector import select_isd_station

    with pytest.raises(
        ValueError, match="Liste de stations vide — aucune sélection possible"
    ):
        select_isd_station(pd.DataFrame())


def test_parse_coord_error_is_french() -> None:
    from src.utils import parse_coord

    with pytest.raises(
        ValueError, match="Impossible d’interpréter la coordonnée"
    ):
        parse_coord("coordonnée-invalide")


def test_parse_coord_valid_cases_unchanged() -> None:
    from src.utils import parse_coord

    assert parse_coord("48.85") == pytest.approx(48.85)
    assert parse_coord("48,85") == pytest.approx(48.85)
    assert parse_coord("44,38°N") == pytest.approx(44.38)
    assert parse_coord("4,64°E") == pytest.approx(4.64)
    assert parse_coord("-2.35") == pytest.approx(-2.35)
