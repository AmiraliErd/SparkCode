from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from rest_framework import status
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Course, Category, Enrollment
from .serializers import CourseListSerializer, CourseDetailSerializer
from .paginations import CoursePagination

class CourseListView(APIView):
    def get(self, request):
        courses = Course.objects.all()

        category_slug = request.query_params.get("category")
        if category_slug:
            try:
                category = Category.objects.get(slug=category_slug)
                sub_ids = list(category.subs.values_list("id", flat=True))
                sub_ids.append(category.id)
                courses = courses.filter(category_id__in=sub_ids)
            except Category.DoesNotExist:
                return Response({"error": "دسته‌بندی مورد نظر پیدا نشد."}, status=status.HTTP_404_NOT_FOUND)

        course_status = request.query_params.get("status")
        if course_status:
            courses = courses.filter(status=course_status)

        search_query = request.query_params.get("search")
        if search_query:
            courses = courses.filter(
                Q(title__icontains=search_query) |
                Q(category__title__icontains=search_query)
            )

        ordering = request.query_params.get("ordering")
        if ordering in ["created_at", "-created_at", "price", "-price"]:
            courses = courses.order_by(ordering)

        paginator = CoursePagination()
        paginated_courses = paginator.paginate_queryset(courses, request)
        serializer = CourseListSerializer(paginated_courses, many=True)

        return paginator.get_paginated_response(serializer.data)


class CourseDetailView(APIView):
    def get(self, request, slug):
        course = get_object_or_404(
            Course.objects.prefetch_related(
                "features",
                "faqs",
                "reviews__user",
                "chapters__videos",
                "instructor__user"
            ),
            slug=slug
        )

        # بررسی ثبت‌ نام دوره
        user_enrolled = (
            request.user.is_authenticated and
            Enrollment.objects.filter(user=request.user, course=course).exists()
        )

        serializer = CourseDetailSerializer(course, context={"request": request, "user_enrolled": user_enrolled})
        return Response(serializer.data, status=status.HTTP_200_OK)
