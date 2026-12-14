from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "target_type", "target_repr", "ip")
    list_filter = ("action", "target_type")
    search_fields = ("target_repr", "actor__username")
    list_select_related = ("actor",)

    def has_change_permission(self, request, obj=None):
        return False  # the audit trail is append-only
