from django.urls import path

from . import views

urlpatterns = [
    path("config/", views.payments_config, name="payments-config"),
    path("create-subscription/", views.create_subscription, name="create-subscription"),
    path("activate-subscription/", views.activate_subscription, name="activate-subscription"),
    path("cancel-subscription/", views.cancel_subscription, name="cancel-subscription"),
    path("my-subscription/", views.my_subscription, name="my-subscription"),
    path("webhook/", views.paypal_webhook, name="paypal-webhook"),
]
