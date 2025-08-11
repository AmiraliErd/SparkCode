from django.urls import path
from .views import SendOTPView

app_name = 'user'
urlpatterns = [
    path("auth/send-otp/", SendOTPView.as_view()),
]
