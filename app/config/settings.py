# trace: DES-001, DES-009
"""製品の Django 設定。すべての値を環境変数から読み、未設定は安全側の既定値とする（DES-009）。"""

import os

from config.settings_base import build
from core.envconfig import load

globals().update(build(load(os.environ)))
