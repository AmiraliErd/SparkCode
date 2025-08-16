from django.urls import path
from .views import CourseListView, CourseDetailView
     

app_name = 'product'
urlpatterns = [
    path("courses-list/", CourseListView.as_view()),
    path("course-detail/<slug:slug>/", CourseDetailView.as_view()),
]
