"""PDF確定時の権限と、失敗時に既存PDFを残すことを検証する。"""

from contextlib import contextmanager
import os
from pathlib import Path
from stat import S_IMODE, S_IFREG
from types import SimpleNamespace

import pytest

from cndx_corp_batch.domains.generate_all_power_report.services import pdf_service
from cndx_corp_batch.domains.common_services import file_save_service


def test_new_pdf_is_shared_only_after_writing(tmp_path, monkeypatch):
    output = tmp_path / "reports" / "report.pdf"
    chmod = Path.chmod
    modes = []

    def check_chmod(path, mode, **kwargs):
        assert path.read_bytes() == b"%PDF-new"
        assert not output.exists()
        modes.append(mode)
        return chmod(path, mode, **kwargs)

    monkeypatch.setattr(Path, "chmod", check_chmod)
    pdf_service.save_pdf(b"%PDF-new", output)
    assert output.read_bytes() == b"%PDF-new"
    assert modes == [0o644]
    assert list(output.parent.iterdir()) == [output]


@pytest.mark.parametrize("old_mode,new_mode", [(0o600, 0o644), (0o640, 0o640), (0o644, 0o644), (0o664, 0o664)])
def test_existing_permissions_are_preserved_except_legacy_0600(tmp_path, monkeypatch, old_mode, new_mode):
    output = tmp_path / "report.pdf"
    output.write_bytes(b"%PDF-old")
    real_stat, chmod = Path.stat, Path.chmod
    original = output.stat()
    modes = []

    def metadata(path, *args, **kwargs):
        if path == output:
            return SimpleNamespace(st_mode=S_IFREG | old_mode, st_uid=original.st_uid, st_gid=original.st_gid)
        return real_stat(path, *args, **kwargs)

    def record_chmod(path, mode, **kwargs):
        modes.append(mode)
        return chmod(path, mode, **kwargs)

    monkeypatch.setattr(Path, "stat", metadata)
    monkeypatch.setattr(Path, "chmod", record_chmod)
    pdf_service.save_pdf(b"%PDF-new", output)
    assert modes == [new_mode]
    assert output.read_bytes() == b"%PDF-new"
    assert list(tmp_path.iterdir()) == [output]


@pytest.mark.parametrize("operation", ["chmod", "replace"])
def test_permission_or_replace_failure_keeps_original_and_cleans_temporary(tmp_path, monkeypatch, operation):
    output = tmp_path / "report.pdf"
    output.write_bytes(b"%PDF-old")
    original = getattr(Path, operation)

    def fail(path, *args, **kwargs):
        if path.name.endswith(".pdf.tmp"):
            raise PermissionError("permission denied")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, operation, fail)
    with pytest.raises(PermissionError, match="permission denied"):
        pdf_service.save_pdf(b"%PDF-new", output)
    assert output.read_bytes() == b"%PDF-old"
    assert list(tmp_path.iterdir()) == [output]


def test_partial_write_failure_keeps_original_and_cleans_temporary(tmp_path, monkeypatch):
    output = tmp_path / "report.pdf"
    output.write_bytes(b"%PDF-old")
    factory = file_save_service.NamedTemporaryFile

    @contextmanager
    def failed_file(*args, **kwargs):
        with factory(*args, **kwargs) as file:
            write = file.write

            def partial_write(data):
                write(data[:3])
                raise OSError("write failed")

            file.write = partial_write
            yield file

    monkeypatch.setattr(file_save_service, "NamedTemporaryFile", failed_file)
    with pytest.raises(OSError, match="write failed"):
        pdf_service.save_pdf(b"%PDF-new", output)
    assert output.read_bytes() == b"%PDF-old"
    assert list(tmp_path.iterdir()) == [output]


@pytest.mark.skipif(os.name != "posix", reason="POSIXの所有者・グループを検証する")
def test_posix_owner_group_and_mode_are_preserved(tmp_path):
    if os.geteuid() != 0:
        pytest.skip("別UIDの所有者を設定できるrootの検証環境で実行する")
    output = tmp_path / "report.pdf"
    output.write_bytes(b"%PDF-old")
    os.chown(output, 1000, 65534)
    output.chmod(0o640)
    pdf_service.save_pdf(b"%PDF-new", output)
    info = output.stat()
    assert (info.st_uid, info.st_gid, S_IMODE(info.st_mode)) == (1000, 65534, 0o640)
    assert output.read_bytes() == b"%PDF-new"


@pytest.mark.skipif(os.name != "posix", reason="POSIXの所有者の変更失敗を検証する")
def test_chown_failure_keeps_original(tmp_path, monkeypatch):
    output = tmp_path / "report.pdf"
    output.write_bytes(b"%PDF-old")
    original = output.stat()
    real_stat = Path.stat

    def metadata(path, *args, **kwargs):
        if path == output:
            return SimpleNamespace(st_mode=original.st_mode, st_uid=original.st_uid + 1, st_gid=original.st_gid)
        return real_stat(path, *args, **kwargs)

    def fail(*args):
        raise PermissionError("chown denied")

    monkeypatch.setattr(Path, "stat", metadata)
    monkeypatch.setattr(os, "chown", fail)
    with pytest.raises(PermissionError, match="chown denied"):
        pdf_service.save_pdf(b"%PDF-new", output)
    assert output.read_bytes() == b"%PDF-old"
    assert list(tmp_path.iterdir()) == [output]
