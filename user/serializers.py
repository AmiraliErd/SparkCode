from rest_framework import serializers
from django.utils import timezone
from user.models import User, OTP
from rest_framework_simplejwt.tokens import RefreshToken


class UserRegisterSerializer(serializers.Serializer):
    phone_number = serializers.CharField()
    full_name = serializers.CharField()
    username = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)
    otp_code = serializers.CharField()

    def validate(self, attrs):
        phone_number = attrs.get('phone_number')
        otp_code = attrs.get('otp_code')
        password = attrs.get('password')
        confirm_password = attrs.get('confirm_password')

        try:
            otp = OTP.objects.get(phone_number=phone_number, otp_code=otp_code, otp_for="register")
        except OTP.DoesNotExist:
            raise serializers.ValidationError({"error": "کد وارد شده معتبر نیست"})

        if otp.otp_expire < timezone.now():
            raise serializers.ValidationError({"error": "کد منقضی شده است"})

        if User.objects.filter(phone_number=phone_number).exists():
            raise serializers.ValidationError({"error": "کاربری با این شماره قبلاً ثبت‌نام کرده است"})

        if password != confirm_password:
            raise serializers.ValidationError({"error": "رمز عبور و تکرار آن یکسان نیستند."})

        if User.objects.filter(email=attrs['email']).exists():
            raise serializers.ValidationError({"error": "این ایمیل قبلاً استفاده شده است."})

        return attrs


    def create(self, validated_data):
        user = User.objects.create_user(
            phone_number=validated_data['phone_number'],
            full_name=validated_data['full_name'],
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            is_active=True,
        )
        user.is_active = True
        user.save()

        refresh = RefreshToken.for_user(user)
        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }
    

class PhoneLoginSerializer(serializers.Serializer):
    phone_number = serializers.CharField()
    otp_code = serializers.CharField()

    def validate(self, attrs):
        phone_number = attrs.get("phone_number")
        otp_code = attrs.get("otp_code")

        try:
            otp = OTP.objects.get(phone_number=phone_number, otp_code=otp_code, otp_for="login")
        except OTP.DoesNotExist:
            raise serializers.ValidationError({"error": "کد وارد شده معتبر نیست یا برای لاگین صادر نشده است"})

        if otp.otp_expire < timezone.now():
            raise serializers.ValidationError({"error": "کد منقضی شده است"})

        try:
            user = User.objects.get(phone_number=phone_number)
        except User.DoesNotExist:
            raise serializers.ValidationError({"error": "کاربری با این شماره ثبت‌نام نکرده است"})

        refresh = RefreshToken.for_user(user)
        return {
            "tokens": {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            }
        }
    

class ChangePasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp_code = serializers.CharField()
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_new_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context['request'].user

        if attrs['email'] != user.email:
            raise serializers.ValidationError({"error": "ایمیل وارد شده با ایمیل حساب شما مطابقت ندارد."})

        if not user.check_password(attrs['current_password']):
            raise serializers.ValidationError({"error": "رمز عبور فعلی نادرست است."})

        if attrs['new_password'] != attrs['confirm_new_password']:
            raise serializers.ValidationError({"error": "رمز عبور جدید و تکرار آن مطابقت ندارند."})

        try:
            otp = OTP.objects.get(
                phone_number=user.phone_number,
                otp_code=attrs['otp_code'],
                otp_for="email"
            )
        except OTP.DoesNotExist:
            raise serializers.ValidationError({"error": "کد تأیید نامعتبر است."})

        if otp.otp_expire < timezone.now():
            raise serializers.ValidationError({"error": "کد تأیید منقضی شده است."})

        return attrs


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "phone_number",
            "full_name",
            "email",
            "role",
            "profile_img",
        ]
