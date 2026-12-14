from django.urls import path

from . import views

# export/ and bulk/ come before the <int:pk>/ routes.
urlpatterns = [
    path("stats/", views.StatsView.as_view()),
    path("system/", views.SystemView.as_view()),
    path("users/", views.UserListCreateView.as_view()),
    path("users/bulk/", views.UserBulkView.as_view()),
    path("users/export/", views.UserExportView.as_view()),
    path("users/<int:pk>/", views.UserDetailView.as_view()),
    path("users/<int:pk>/set-password/", views.UserSetPasswordView.as_view()),
    path("users/<int:pk>/grant-subscription/", views.UserGrantSubscriptionView.as_view()),
    path("users/<int:pk>/revoke-subscription/", views.UserRevokeSubscriptionView.as_view()),
    path("subscriptions/", views.SubscriptionListView.as_view()),
    path("subscriptions/export/", views.SubscriptionExportView.as_view()),
    path("subscriptions/<int:pk>/", views.SubscriptionDetailView.as_view()),
    path("audit-log/", views.AuditLogListView.as_view()),
]
