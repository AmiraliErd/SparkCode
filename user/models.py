from django.db import models
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from .managers import UserManager


class Role(models.Model):
    name = models.CharField(max_length=32, null=False, blank=False, unique=True, choices=[('admin', 'ادمین'), ('user', 'کاربر عادی'), ('instructors', 'مدرس'), ('support', 'پشتیبانی')])

    def __str__(self):
        return self.name


class User(AbstractBaseUser, PermissionsMixin):
    username = models.CharField(max_length=64, null=False, blank=False, unique=True)
    phone_number = models.CharField(max_length=11, null=False, blank=False, db_index=True, unique=True, )
    full_name = models.CharField(max_length=64, null=True, blank=True)
    email = models.EmailField(unique=True, null=True, blank=True)
    password = models.CharField(null=True, blank=True, max_length=255)
    is_active = models.BooleanField(default=False)
    role = models.ForeignKey("Role", on_delete=models.CASCADE, null=False, blank=False)
    profile_img = models.ImageField(upload_to='profile_img', null=True, blank=True, default="profile_img/default.png")
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['phone_number']

    objects = UserManager()

    def __str__(self):
        return f"{self.full_name} - {self.phone_number}"


class Instructor(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    bio = models.TextField(blank=True, null=True)
    avatar = models.ImageField(upload_to="instructors/", blank=True, null=True)

    class Meta:
        verbose_name = "مدرس"
        verbose_name_plural = "مدرسین"

    def __str__(self):
        return self.user.full_name


class OTP(models.Model):
    phone_number = models.CharField(max_length=11)
    otp_code = models.CharField(max_length=8)
    otp_expire = models.DateTimeField(null=False, blank=False)
    max_try = models.IntegerField(default=3)
    otp_for = models.CharField(max_length=50, default="login")

    class Meta:
        verbose_name = 'otp'
        verbose_name_plural = 'otps'
        db_table = 'otp'

    def __str__(self):
        return f"{self.phone_number} - {self.otp_code}"
