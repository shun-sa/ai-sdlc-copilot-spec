# trace: CMP-015, CMP-014
"""画面送信トークン（DES-003、二重送信ガード CMP-015 が使用）。個人情報・入力値を保存しない。"""

from __future__ import annotations

from django.db import models
from django.db.models import Q


class FormSubmission(models.Model):
    STATUS_PROCESSING = "PROCESSING"
    STATUS_DONE = "DONE"

    token = models.CharField(max_length=32, primary_key=True)
    owner_key = models.CharField(max_length=64)
    status = models.CharField(max_length=12)
    result_url = models.CharField(max_length=512, null=True, blank=True)
    message_level = models.CharField(max_length=10, null=True, blank=True)
    message = models.CharField(max_length=500, null=True, blank=True)
    created_at = models.DateTimeField()

    class Meta:
        db_table = "web_formsubmission"
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=["PROCESSING", "DONE"]), name="web_formsubmission_status_check"
            ),
        ]
