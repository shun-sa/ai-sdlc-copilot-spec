# trace: CMP-011, IF-027
"""初期データ一括投入コマンド：python manage.py load_initial_data <定義ファイル> [--reset]

終了コード：成功 0、失敗 1、引数の誤り 2。成功・失敗とも監査ログ initial_data_load を1件記録する
（失敗は削除・登録を取り消したうえで別トランザクションで記録する）。パスワード・メールアドレス・氏名は出力しない。
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from accounts import audit
from core import logging as applog
from core.requestctx import request_id_var
from operations import seed_loader

ARGUMENT_HELP = (
    "指定できる内容：定義ファイル（1件）と、"
    "既存データ（監査ログを除く）を削除してから投入する指定 --reset。"
)
NOTHING_LOADED = "何も投入しませんでした。"


# trace: IF-027
def _record_failure() -> None:
    try:
        audit.record_independent(audit.INITIAL_DATA_LOAD, audit.FAILURE, None, seed_loader.zero_counts())
    except Exception as exc:  # 監査ログを記録できない障害は記録しない（E-060-06）
        applog.error("load_initial_data", "audit_log_failure", exc)


# trace: IF-027
class Command(BaseCommand):
    help = "定義ファイル（UTF-8 JSON）から初期データを一括投入する。"

    def create_parser(self, prog_name, subcommand, **kwargs):
        parser = super().create_parser(prog_name, subcommand, **kwargs)

        def argument_error(message):
            _record_failure()
            applog.job("load_initial_data", "failure", seed_loader.zero_counts(), error_type="ARGUMENT_ERROR")
            raise CommandError(f"実行時の指定が誤っています。{ARGUMENT_HELP}{NOTHING_LOADED}", returncode=2)

        parser.error = argument_error
        parser.allow_abbrev = False
        return parser

    def run_from_argv(self, argv):
        try:
            return super().run_from_argv(argv)
        except CommandError as error:  # 引数の解析時の誤り（実行前に検出したもの）
            self.stderr.write(f"CommandError: {error}")
            sys.exit(error.returncode)

    def add_arguments(self, parser):
        parser.add_argument("definition_file", nargs="?", help="投入する定義ファイル（UTF-8 の JSON）")
        parser.add_argument("--reset", action="store_true", help="監査ログ以外の全データを削除してから投入する")

    def execute(self, *args, **options):
        token = request_id_var.set(f"job-{uuid.uuid4()}")
        try:
            return super().execute(*args, **options)
        finally:
            request_id_var.reset(token)

    def handle(self, *args, **options):
        path = options.get("definition_file")
        if not path:
            _record_failure()
            applog.job("load_initial_data", "failure", seed_loader.zero_counts(), error_type="ARGUMENT_ERROR")
            raise CommandError(f"定義ファイルが指定されていません。{ARGUMENT_HELP}{NOTHING_LOADED}", returncode=2)
        try:
            counts = seed_loader.load(Path(path), do_reset=bool(options.get("reset")))
        except seed_loader.SeedError as error:
            _record_failure()
            applog.job(
                "load_initial_data",
                "failure",
                seed_loader.zero_counts(),
                [item.as_log() for item in error.violations],
                error_type="DEFINITION_ERROR" if error.violations else "INPUT_ERROR",
            )
            lines = [error.reason, *[item.line() for item in error.violations], NOTHING_LOADED]
            raise CommandError("\n".join(lines), returncode=error.exit_code) from None
        except Exception as exc:
            applog.error("load_initial_data", "system_error", exc)
            _record_failure()
            applog.job("load_initial_data", "failure", seed_loader.zero_counts(), error_type="SYSTEM_ERROR")
            raise CommandError(f"システム障害のため{NOTHING_LOADED}", returncode=1) from None

        applog.job("load_initial_data", "success", counts)
        out = ["初期データ一括投入に成功しました。"]
        out.extend(f"{label}: {counts[key]}件" for key, label in seed_loader.COUNT_LABELS)
        self.stdout.write("\n".join(out))
        sys.stdout.flush()
