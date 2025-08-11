from django.shortcuts import render
from jdatetime import timedelta
from django.utils import timezone
import datetime
from rest_framework.views import APIView
import random
import string
import re
from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from user.models import OTP, User
from user.serializers import UserRegisterSerializer, PhoneLoginSerializer, UserProfileSerializer,\
      ChangePasswordSerializer
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
        

class SendOTPView(APIView):
    def generate_otp(self):
        return ''.join(random.choices(string.digits, k=8))

    def validate_phone_number(self, phone_number: str):
        pattern = r"^0(9[0-9]{1}[0-9]{1})\d{7}$"
        return bool(re.match(pattern, phone_number))

    def post(self, request):
        phone_number = request.data.get("phone_number")

        if not phone_number:
            return Response({"error": "شماره تلفن همراه را وارد کنید"}, status=status.HTTP_400_BAD_REQUEST)
        if not self.validate_phone_number(phone_number):
            return Response({"error": "شماره تلفن نامعتبر"}, status=status.HTTP_400_BAD_REQUEST)

        otp_for = "login" if User.objects.filter(phone_number=phone_number).exists() else "register"
        code = self.generate_otp()

        try:
            otp = OTP.objects.get(phone_number=phone_number, otp_for=otp_for)
            num_try = ((timezone.now() - otp.otp_expire - datetime.timedelta(minutes=2)) / datetime.timedelta(minutes=20))
            all_try = int(num_try) + otp.max_try if int(num_try) > 0 else otp.max_try
            is_expired = timezone.now() > otp.otp_expire

            if is_expired:  # اگر منقضی شده، آپدیت کن و max_try رو ریست کن
                otp.otp_code = code
                otp.max_try = 2
                otp.otp_expire = timezone.now() + datetime.timedelta(minutes=2)
                otp.save()
            else:
                if all_try <= 0:
                    return Response({"error": "محدودیت درخواست لطفا 20 دقیقه دیگه امتحان کنید"}, status=status.HTTP_400_BAD_REQUEST)

                otp.otp_code = code
                otp.max_try = 2 if all_try >= 3 else all_try - 1
                otp.otp_expire = timezone.now() + datetime.timedelta(minutes=2)
                otp.save()

        except OTP.DoesNotExist:
            OTP.objects.create(
                phone_number=phone_number,
                otp_for=otp_for,
                otp_code=code,
                otp_expire=timezone.now() + datetime.timedelta(minutes=2),
                max_try=2
            )

        # ارسال پیامک (برای تست کد در فرانت هم فرستاده می‌شود)
        # data = {
        #     'from': '50002710054854',
        #     'to': phone_number,
        #     'text': f'کدِ {"ورود" if otp_for == "login" else "ثبت‌نام"} شما به اسپارک کد \n {code}'
        # }
        # response = requests.post(
        #     'https://console.melipayamak.com/api/send/simple/2d475adf0f3f4fa3bf59f1a99eed0712',
        #     json=data
        # )
        # print(response)

        # if response.json().get("status") == "ارسال موفق بود":
        #     return Response({
        #         "message": "با موفقیت ارسال شد",
        #         "otp_code": code,  # برای تست
        #         "otp_for": otp_for,
        #         "code_expires_at": timezone.now() + datetime.timedelta(minutes=2)
        #     }, status=status.HTTP_200_OK)
        # else:
        return Response({
            "message": "ارسال کد با خطایی مواجه شد.",
            "otp_code": code,
            "otp_for": otp_for,
            "code_expires_at": timezone.now() + datetime.timedelta(minutes=2)
        }, status=status.HTTP_200_OK)
    

class UserRegisterView(APIView):
    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        if serializer.is_valid():
            tokens = serializer.save()
            return Response(tokens, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class PhoneLoginView(APIView):
    def post(self, request):
        serializer = PhoneLoginSerializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data
            return Response(data["tokens"], status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class PassLoginView(APIView):
    def post(self, request):
        username_email = request.data.get("username_email")
        password = request.data.get("password")

        if not username_email or not password:
            return Response({"error": "نام کاربری/ایمیل و رمز عبور الزامی است."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(Q(username=username_email) | Q(email=username_email))
        except User.DoesNotExist:
            return Response({"error": "کاربری با این مشخصات وجود ندارد."}, status=status.HTTP_404_NOT_FOUND)

        if not user.check_password(password):
            return Response({"error": "رمز عبور اشتباه است."}, status=status.HTTP_401_UNAUTHORIZED)

        refresh = RefreshToken.for_user(user)
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }, status=status.HTTP_200_OK)
    

class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user, context={"request": request})
        return Response(serializer.data)
    

class SendEmailOtpView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        code = str(random.randint(100000, 999999))
        otp_expire = timezone.now() + timedelta(minutes=2)


        try:
            otp = OTP.objects.get(phone_number=user.phone_number, otp_for='email')
            num_try = ((timezone.now() - otp.otp_expire - datetime.timedelta(minutes=2)) / datetime.timedelta(minutes=20))
            all_try = int(num_try) + otp.max_try if int(num_try) > 0 else otp.max_try
            is_expired = timezone.now() > otp.otp_expire

            if is_expired:  # اگر منقضی شده، آپدیت کن و max_try رو ریست کن
                otp.otp_code = code
                otp.max_try = 2
                otp.otp_expire = timezone.now() + datetime.timedelta(minutes=2)
                otp.save()
            else:
                if all_try <= 0:
                    return Response({"error": "محدودیت درخواست لطفا 20 دقیقه دیگه امتحان کنید"}, status=status.HTTP_400_BAD_REQUEST)

                otp.otp_code = code
                otp.max_try = 2 if all_try >= 3 else all_try - 1
                otp.otp_expire = timezone.now() + datetime.timedelta(minutes=2)
                otp.save()

        except OTP.DoesNotExist:
            OTP.objects.create(
                phone_number=user.phone_number,
                otp_code=code,
                otp_for="email",
                otp_expire=timezone.now() + datetime.timedelta(minutes=2),
                max_try=2
            )

        # ارسال ایمیل واقعی در صورت نیاز
        # send_email_otp(email, otp_code)

        return Response({"message": "کد تأیید ارسال شد.",
                            "otp_code": code,
                            "otp_for": "email",
                            "code_expires_at": otp_expire}, status=status.HTTP_200_OK)
    

class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            user = request.user
            new_password = serializer.validated_data['new_password']

            user.set_password(new_password)
            user.save()

            return Response({"message": "رمز عبور با موفقیت تغییر یافت."}, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SendForgetPassOtpView(APIView):
    def post(self, request):
        email = request.data.get("email")

        if User.objects.filter(email=email).exists():
            user = User.objects.get(email=email)
        else:
            return Response({"error": "کاربری با این ایمیل یافت نشد"}, status=status.HTTP_404_NOT_FOUND)

        code = str(random.randint(100000, 999999))
        otp_expire = timezone.now() + timedelta(minutes=2)

        try:
            otp = OTP.objects.get(phone_number=user.phone_number, otp_for='email')
            num_try = ((timezone.now() - otp.otp_expire - datetime.timedelta(minutes=2)) / datetime.timedelta(minutes=20))
            all_try = int(num_try) + otp.max_try if int(num_try) > 0 else otp.max_try
            is_expired = timezone.now() > otp.otp_expire

            if is_expired:  # اگر منقضی شده، آپدیت کن و max_try رو ریست کن
                otp.otp_code = code
                otp.max_try = 2
                otp.otp_expire = timezone.now() + datetime.timedelta(minutes=2)
                otp.save()
            else:
                if all_try <= 0:
                    return Response({"error": "محدودیت درخواست لطفا 20 دقیقه دیگه امتحان کنید"}, status=status.HTTP_400_BAD_REQUEST)

                otp.otp_code = code
                otp.max_try = 2 if all_try >= 3 else all_try - 1
                otp.otp_expire = timezone.now() + datetime.timedelta(minutes=2)
                otp.save()

        except OTP.DoesNotExist:
            OTP.objects.create(
                phone_number=user.phone_number,
                otp_code=code,
                otp_for="email",
                otp_expire=timezone.now() + datetime.timedelta(minutes=2),
                max_try=2
            )

        # ارسال ایمیل واقعی در مراحل نهایی
        # send_email_otp(email, otp_code)

        return Response({"message": "کد تأیید ارسال شد.",
                            "otp_code": code,
                            "otp_for": "email",
                            "code_expires_at": otp_expire}, status=status.HTTP_200_OK)


class CheckForgetPassOtpView(APIView):
    def post(self, request):
        email = request.data.get('email')
        otp_code = request.data.get('otp_code')
        password = request.data.get('password')
        confirm_password = request.data.get('confirm_password')

        if not email or not otp_code:
            return Response({"error": "ایمیل و کد تأیید الزامی هستند."},
                            status=status.HTTP_400_BAD_REQUEST)

        if not password or not confirm_password:
            return Response({"error": "رمز عبور و تکرار آن الزامی هستند."},
                            status=status.HTTP_400_BAD_REQUEST)

        if password != confirm_password:
            return Response({"error": "رمز عبور و تکرار آن مطابقت ندارند."},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({"error": "کاربری با این ایمیل وجود ندارد."}, status=status.HTTP_404_NOT_FOUND)

        try:
            otp = OTP.objects.get(
                phone_number=user.phone_number,
                otp_code=otp_code,
                otp_for="email"
            )
        except OTP.DoesNotExist:
            return Response({"error": "کد تأیید اشتباه است."}, status=status.HTTP_400_BAD_REQUEST)

        if otp.otp_expire < timezone.now():
            return Response({"error": "کد تأیید منقضی شده است."}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(password)
        user.save()

        return Response({"message": "رمز عبور با موفقیت تغییر یافت."}, status=status.HTTP_200_OK)
    