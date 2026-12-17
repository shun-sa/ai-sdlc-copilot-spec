#!/usr/bin/env python
# trace: DES-001, IF-027
"""Django 管理コマンドの入口（migrate・load_initial_data 等）。"""

import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
