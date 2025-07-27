from django.urls import path
from .views import ContactSendView,\
    ContactListView,\
    ContactReplyView,\
    CooperationRequestView,\
    CooperationListView,\
    CooperationReplyView


app_name = 'contact'
urlpatterns = [
    path("send/", ContactSendView.as_view()),
    path("list/", ContactListView.as_view()),
    path("reply/", ContactReplyView.as_view()),
    path("cooperation/request/", CooperationRequestView.as_view()),
    path("cooperation/list/", CooperationListView.as_view()),
    path("cooperation/reply/", CooperationReplyView.as_view()),
]
