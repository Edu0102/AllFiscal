import sys

from toolbox.core import ocr


def test_frozen_usa_tesseract_ao_lado_do_exe(tmp_path, monkeypatch):
    exe = tmp_path / "tesseract" / "tesseract.exe"
    exe.parent.mkdir()
    exe.touch()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "Toolbox.exe"))
    assert ocr.caminho_tesseract() == exe


def test_frozen_sem_arquivo_devolve_none(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "Toolbox.exe"))
    monkeypatch.setattr(ocr.shutil, "which", lambda _: None)
    assert ocr.caminho_tesseract() is None
