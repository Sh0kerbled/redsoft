from django.contrib import admin

from .models import Subscription


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "status", "paypal_subscription_id", "created_at")
    list_filter = ("plan", "status")
    search_fields = ("user__username", "user__email", "paypal_subscription_id")
    list_select_related = ("user",)
