from django.urls import path
from .views import SendOTPView, UserRegisterView, PhoneLoginView, PassLoginView

app_name = 'user'
urlpatterns = [
    path("auth/send-otp/", SendOTPView.as_view()),
    path("auth/register/", UserRegisterView.as_view()),
    path("auth/phone-login/", PhoneLoginView.as_view()),
    path("auth/pass-login/", PassLoginView.as_view())
]
