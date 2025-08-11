from django.urls import path
from .views import SendOTPView, UserRegisterView, PhoneLoginView, PassLoginView, UserProfileView,\
     SendEmailOtpView, ChangePasswordView, SendForgetPassOtpView, CheckForgetPassOtpView

app_name = 'user'
urlpatterns = [
    path("auth/send-otp/", SendOTPView.as_view()),
    path("auth/register/", UserRegisterView.as_view()),
    path("auth/phone-login/", PhoneLoginView.as_view()),
    path("auth/pass-login/", PassLoginView.as_view()),
    path("send-email-otp/", SendEmailOtpView.as_view()),
    path("change-password/", ChangePasswordView.as_view()),
    path("forget-password/send-otp/", SendForgetPassOtpView.as_view()),
    path("forget-password/check-otp/", CheckForgetPassOtpView.as_view()),
    path("profile/", UserProfileView.as_view()),
]
