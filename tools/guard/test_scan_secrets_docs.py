#!/usr/bin/env python3
"""Unit tests cho scan_secrets.py — nhánh phát hiện credential Wi-Fi trong docs (DMXT-61).

Chạy bằng pytest:  python3 -m pytest tools/guard/test_scan_secrets_docs.py -q
Chạy trực tiếp:    python3 tools/guard/test_scan_secrets_docs.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCAN_SCRIPT = ROOT / "tools" / "guard" / "scan_secrets.py"


def _run_scan(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCAN_SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=ROOT,
    )


def test_detects_doc_wifi_slash_pair(tmp_path: Path) -> None:
    doc = tmp_path / "roadmap.md"
    # Nối runtime để bản thân file test không chứa chuỗi giả mật khẩu dạng literal.
    fake_ssid = "Hotspot" + "Lab"
    fake_pw = "AbcDef" + "9876"
    doc.write_text(f"- keys.json đã cập nhật {fake_ssid}/{fake_pw}\n", encoding="utf-8")
    p = _run_scan("--path", str(doc))
    assert p.returncode == 1, p.stdout
    assert "doc-wifi-slash-pair" in p.stdout


def test_detects_doc_pass_phrase(tmp_path: Path) -> None:
    doc = tmp_path / "notes.md"
    fake_pw = "Qwerty" + "12345"
    doc.write_text(f'Kết nối hotspot với password "{fake_pw}"\n', encoding="utf-8")
    p = _run_scan("--path", str(doc))
    assert p.returncode == 1, p.stdout
    assert "doc-pass-phrase" in p.stdout


def test_allows_wifi_placeholders_in_docs(tmp_path: Path) -> None:
    doc = tmp_path / "state.md"
    doc.write_text(
        "- keys.json đã cập nhật <WIFI_SSID>/<WIFI_PASSWORD>\n"
        "- fallback: wifi_password = \"<WIFI_PASSWORD>\"\n",
        encoding="utf-8",
    )
    p = _run_scan("--path", str(doc))
    assert p.returncode == 0, p.stdout
    assert "SECRET-SCAN OK" in p.stdout


def test_wifi_espnow_stability_docs_are_clean() -> None:
    for rel in (
        "docs/roadmaps/wifi-espnow-stability.state.md",
        "docs/roadmaps/wifi-espnow-stability.roadmap.json",
    ):
        p = _run_scan("--path", rel)
        assert p.returncode == 0, f"{rel}: {p.stdout}"


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_detects_doc_wifi_slash_pair(tmp)
        test_detects_doc_pass_phrase(tmp)
        test_allows_wifi_placeholders_in_docs(tmp)
    test_wifi_espnow_stability_docs_are_clean()
    print("TEST-SCAN-SECRETS-DOCS OK (4 passed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
