import ipaddress

from django.conf import settings

from .models import AuditLog


def client_ip(request):
    """Caller IP. X-Forwarded-For is client-controlled, so it is only used
    when TRUST_X_FORWARDED_FOR is on (i.e. behind a proxy that sets it)."""
    remote = request.META.get("REMOTE_ADDR") or None
    if settings.TRUST_X_FORWARDED_FOR:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
        try:
            return str(ipaddress.ip_address(forwarded))
        except ValueError:
            pass  # missing or malformed: fall back to the socket address
    return remote


def log(request, action, target=None, details=None):
    """Record an admin action. `target` is any model instance (or None).

    Never put secrets (passwords, tokens) in `details`.
    """
    actor = request.user if request.user.is_authenticated else None
    return AuditLog.objects.create(
        actor=actor,
        actor_username=actor.get_username() if actor else "",
        action=action,
        target_type=target._meta.model_name if target is not None else "",
        target_id=str(target.pk) if target is not None else "",
        target_repr=str(target)[:255] if target is not None else "",
        details=details or {},
        ip=client_ip(request),
    )
