# trace: CMP-014
"""利用者・APIトークン・監査ログ（DES-003 エンティティ／主要データ構造）。"""

from __future__ import annotations

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models import Q


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email: str, password: str, name: str, role: str, registered_at) -> User:
        user = self.model(email=email, name=name, role=role, registered_at=registered_at)
        user.set_password(password)
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    ROLE_BUYER = "buyer"
    ROLE_ADMIN = "admin"
    ROLE_CHOICES = [(ROLE_BUYER, "購入者"), (ROLE_ADMIN, "管理者")]

    id = models.BigAutoField(primary_key=True)
    email = models.CharField(max_length=254, unique=True)
    name = models.CharField(max_length=50)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    registered_at = models.DateTimeField()

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["name", "role", "registered_at"]

    class Meta:
        db_table = "accounts_user"
        constraints = [
            models.CheckConstraint(condition=Q(role__in=["buyer", "admin"]), name="accounts_user_role_check"),
        ]

    def __str__(self) -> str:
        return f"User#{self.pk}"


class ApiToken(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="api_tokens")
    token_digest = models.CharField(max_length=64, unique=True)
    issued_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_apitoken"


class AuditLog(models.Model):
    EVENT_LOGIN_SUCCESS = "login_success"
    EVENT_LOGIN_FAILURE = "login_failure"
    EVENT_LOGOUT = "logout"
    EVENT_INITIAL_DATA_LOAD = "initial_data_load"
    EVENT_CHOICES = [
        (EVENT_LOGIN_SUCCESS, "ログイン成功"),
        (EVENT_LOGIN_FAILURE, "ログイン失敗"),
        (EVENT_LOGOUT, "ログアウト"),
        (EVENT_INITIAL_DATA_LOAD, "初期データ一括投入"),
    ]
    RESULT_SUCCESS = "success"
    RESULT_FAILURE = "failure"
    RESULT_CHOICES = [(RESULT_SUCCESS, "成功"), (RESULT_FAILURE, "失敗")]

    id = models.BigAutoField(primary_key=True)
    occurred_at = models.DateTimeField()
    event_type = models.CharField(max_length=32, choices=EVENT_CHOICES)
    user_id = models.BigIntegerField(null=True, blank=True)
    result = models.CharField(max_length=10, choices=RESULT_CHOICES)
    detail = models.CharField(max_length=1000, null=True, blank=True)

    class Meta:
        db_table = "accounts_auditlog"
        constraints = [
            models.CheckConstraint(
                condition=Q(event_type__in=["login_success", "login_failure", "logout", "initial_data_load"]),
                name="accounts_auditlog_event_type_check",
            ),
            models.CheckConstraint(
                condition=Q(result__in=["success", "failure"]), name="accounts_auditlog_result_check"
            ),
            models.CheckConstraint(
                condition=(
                    Q(event_type__in=["login_success", "logout"], result="success", user_id__isnull=False)
                    | Q(event_type="login_failure", result="failure")
                    | Q(event_type="initial_data_load", user_id__isnull=True)
                ),
                name="accounts_auditlog_state_check",
            ),
        ]
