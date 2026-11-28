"""Accounts app configuration."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Authentication profiles, roles, and audit events."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "Accounts"

    def ready(self) -> None:
        """Register model write-audit signal handlers."""
        from django.apps import apps
        from django.db.models.signals import m2m_changed

        from . import signals

        for model in apps.get_models():
            for field in model._meta.many_to_many:
                m2m_changed.connect(
                    signals.audit_many_to_many,
                    sender=field.remote_field.through,
                    dispatch_uid=f"accounts.audit_m2m.{field.remote_field.through._meta.label_lower}",
                    weak=False,
                )
