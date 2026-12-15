from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, UserProfile
from django.contrib.auth.password_validation import validate_password
import uuid


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'date_joined',
                  'is_email_verified']
        read_only_fields = ['id', 'is_email_verified', 'date_joined']


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = '__all__'
        read_only_fields = ['user']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ['email', 'password', 'password2', 'first_name', 'last_name']

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        # REQUIRED_FIELDS includes 'username', but the frontend never sends
        # one - derive a unique username from the email instead of crashing
        # in create_user().
        email = validated_data['email']
        base = email.split('@')[0][:20] or 'user'
        username = base
        while User.objects.filter(username=username).exists():
            username = f"{base}_{uuid.uuid4().hex[:6]}"
        validated_data['username'] = username
        user = User.objects.create_user(**validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()

    def validate(self, data):
        # USERNAME_FIELD is 'email' on the custom user, so pass it as `username`
        user = authenticate(username=data.get('email'), password=data.get('password'))
        if user and user.is_active:
            data['user'] = user
            return data
        raise serializers.ValidationError('Invalid credentials')
