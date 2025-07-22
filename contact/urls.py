from django.urls import path
from .views import ContactSendView, ContactListView, ContactReplyView


app_name = 'contact'
urlpatterns = [
    path("send/", ContactSendView.as_view()),
    path("list/", ContactListView.as_view()),
    path("reply/", ContactReplyView.as_view()),
]
