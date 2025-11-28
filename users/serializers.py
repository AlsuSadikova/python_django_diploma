"""
Serializers for users API.
"""
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Profile


class SignInSerializer(serializers.Serializer):
    """Serializer for sign in"""
    username = serializers.CharField()
    password = serializers.CharField()


class SignUpSerializer(serializers.Serializer):
    """Serializer for sign up"""
    username = serializers.CharField()
    password = serializers.CharField(min_length=6)
    password_confirm = serializers.CharField()
    email = serializers.EmailField(required=False)
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)

    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError('Пароли не совпадают')
        return data


class ProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile"""
    fullName = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    phone = serializers.CharField(source='profile.phone', allow_blank=True, required=False)

    class Meta:
        model = User
        fields = ['fullName', 'email', 'phone', 'avatar']

    def get_fullName(self, obj):
        return obj.get_full_name() or obj.username

    def get_avatar(self, obj):
        if hasattr(obj, 'profile') and obj.profile.avatar:
            request = self.context.get('request')
            return {
                'src': request.build_absolute_uri(obj.profile.avatar.url) if request else obj.profile.avatar.url,
                'alt': obj.username
            }
        return {'src': None, 'alt': obj.username}

    def update(self, instance, validated_data):
        profile_data = validated_data.pop('profile', {})

        # Update user
        instance.email = validated_data.get('email', instance.email)
        full_name = validated_data.get('fullName', '')
        if full_name:
            name_parts = full_name.split(' ', 1)
            instance.first_name = name_parts[0]
            instance.last_name = name_parts[1] if len(name_parts) > 1 else ''
        instance.save()

        # Update profile
        if hasattr(instance, 'profile'):
            profile = instance.profile
            profile.phone = profile_data.get('phone', profile.phone)
            profile.save()

        return instance


class AvatarSerializer(serializers.ModelSerializer):
    """Serializer for avatar upload"""
    avatar = serializers.ImageField()

    class Meta:
        model = Profile
        fields = ['avatar']

    def validate_avatar(self, value):
        if value.size > 2 * 1024 * 1024:  # 2MB
            raise serializers.ValidationError('Размер файла не должен превышать 2 МБ')
        return value


class PasswordChangeSerializer(serializers.Serializer):
    """Serializer for password change"""
    currentPassword = serializers.CharField()
    newPassword = serializers.CharField(min_length=6)
    passwordConfirm = serializers.CharField()

    def validate(self, data):
        if data['newPassword'] != data['passwordConfirm']:
            raise serializers.ValidationError('Пароли не совпадают')
        return data
