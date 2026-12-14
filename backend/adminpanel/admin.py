from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor_username", "action", "target_type", "target_repr", "ip")
    list_filter = ("action", "target_type")
    search_fields = ("target_repr", "actor_username")
    list_select_related = ("actor",)

    # The audit trail is append-only: view it, never add, edit or delete.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
