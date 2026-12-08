"""共有ファイルの権限を設定し、完成したファイルだけを確定する。"""

from contextlib import contextmanager
import os
from pathlib import Path
from stat import S_IMODE
from tempfile import NamedTemporaryFile


@contextmanager
def atomic_output_file(output, suffix):
    """新規は0644、既存は所有者・権限を引き継ぎ、失敗時は元ファイルを残す。

    従来の0600は0644へ補正する。呼び出し元は返されたバイナリファイルへ
    書き込み、ZIP等の書き込み処理を完了させてからこのコンテキストを抜ける。
    """
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        existing = output.stat()
    except FileNotFoundError:
        existing = None
    permissions = S_IMODE(existing.st_mode) & 0o777 if existing else 0o644
    if permissions == 0o600:
        permissions = 0o644
    temporary = None
    try:
        with NamedTemporaryFile(dir=output.parent, suffix=suffix, delete=False) as file:
            temporary = Path(file.name)
            yield file
        if os.name == "posix" and existing is not None:
            current = temporary.stat()
            if (current.st_uid, current.st_gid) != (existing.st_uid, existing.st_gid):
                os.chown(temporary, existing.st_uid, existing.st_gid)
        temporary.chmod(permissions)
        temporary.replace(output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
