from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from api.models import Subscription

from .models import AuditLog
from .plans import effective_plan

User = get_user_model()


class UserBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email")


class SubscriptionSerializer(serializers.ModelSerializer):
    user = UserBriefSerializer(read_only=True)
    is_manual = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        fields = (
            "id", "plan", "status", "expires_at", "paypal_subscription_id",
            "created_at", "is_manual", "user",
        )
        read_only_fields = ("id", "paypal_subscription_id", "created_at", "user")

    def get_is_manual(self, obj):
        return obj.paypal_subscription_id.startswith("manual-")

    def validate_expires_at(self, value):
        # Only a CHANGED date must be in the future: re-saving an already
        # lapsed subscription with its current date is not an error.
        unchanged = self.instance is not None and value == self.instance.expires_at
        if value is not None and not unchanged and value <= timezone.now():
            raise serializers.ValidationError("Дата окончания должна быть в будущем.")
        return value


class NestedSubscriptionSerializer(SubscriptionSerializer):
    class Meta(SubscriptionSerializer.Meta):
        fields = tuple(f for f in SubscriptionSerializer.Meta.fields if f != "user")


class AdminUserSerializer(serializers.ModelSerializer):
    # allow_null: a user without a subscription serialises as null, not a missing key.
    subscription = NestedSubscriptionSerializer(read_only=True, allow_null=True)
    email = serializers.EmailField()
    # "pro" / "ultimate" only while the subscription is active and unexpired,
    # else "basic": the same rule as the ?plan= filter (see plans.py).
    effective_plan = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id", "username", "email", "first_name", "last_name", "is_active",
            "is_staff", "is_superuser", "date_joined", "last_login", "subscription",
            "effective_plan",
        )
        read_only_fields = ("id", "is_superuser", "date_joined", "last_login")
        extra_kwargs = {"first_name": {"required": False, "allow_blank": True}}

    def get_effective_plan(self, obj):
        return effective_plan(getattr(obj, "subscription", None))

    def validate_email(self, value):
        value = value.lower()
        qs = User.objects.filter(email__iexact=value)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Пользователь с таким email уже существует.")
        return value

    def validate_is_staff(self, value):
        request = self.context["request"]
        current = self.instance.is_staff if self.instance is not None else False
        if value != current and not request.user.is_superuser:
            raise serializers.ValidationError("Только суперпользователь может менять права сотрудника.")
        if self.instance is not None and self.instance.pk == request.user.pk and not value:
            raise serializers.ValidationError("Нельзя снять права сотрудника с самого себя.")
        return value

    def validate_is_active(self, value):
        request = self.context["request"]
        if self.instance is not None and self.instance.pk == request.user.pk and not value:
            raise serializers.ValidationError("Нельзя заблокировать самого себя.")
        return value


class CreateUserSerializer(AdminUserSerializer):
    password = serializers.CharField(write_only=True)

    class Meta(AdminUserSerializer.Meta):
        fields = AdminUserSerializer.Meta.fields + ("password",)

    def validate(self, attrs):
        try:
            validate_password(attrs["password"], User(username=attrs.get("username"), email=attrs.get("email")))
        except DjangoValidationError as exc:
            # Keyed by field so the form shows it under the password input.
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class SetPasswordSerializer(serializers.Serializer):
    password = serializers.CharField()

    def validate_password(self, value):
        validate_password(value, self.context["user"])
        return value


class GrantSubscriptionSerializer(serializers.Serializer):
    plan = serializers.ChoiceField(choices=[c[0] for c in Subscription.PLAN_CHOICES])
    expires_at = serializers.DateTimeField(required=False, allow_null=True)
    # Replace a live PayPal subscription (cancelling it in PayPal first).
    force = serializers.BooleanField(required=False, default=False)

    def validate_expires_at(self, value):
        if value is not None and value <= timezone.now():
            raise serializers.ValidationError("Дата окончания должна быть в будущем.")
        return value


class BulkUserActionSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(min_value=1, max_value=2**31 - 1), allow_empty=False, max_length=1000)
    action = serializers.ChoiceField(choices=["activate", "deactivate", "delete"])


class AuditLogSerializer(serializers.ModelSerializer):
    actor = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = (
            "id", "actor", "action", "target_type", "target_id", "target_repr",
            "details", "ip", "created_at",
        )

    def get_actor(self, obj):
        if obj.actor_id:
            return {"id": obj.actor_id, "username": obj.actor.username}
        if obj.actor_username:  # account deleted since: fall back to the snapshot
            return {"id": None, "username": obj.actor_username}
        return None
