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


# class CourseDetailView(APIView):
#     def get(self, request, slug):
#         course = get_object_or_404(Course.objects.prefetch_related(
#             "features", "faqs", "reviews", "chapters__videos", "instructor__user"
#         ), slug=slug)

#         # بررسی ثبت‌نام
#         user_enrolled = False
#         if request.user.is_authenticated:
#             user_enrolled = Enrollment.objects.filter(user=request.user, course=course).exists()

#         # لیست ویدیوها
#         chapter_videos = []
#         videos_data = []
#         video_counter = 0
#         for chapter in course.chapters.all():
#             chapter_videos = []
#             for video in chapter.videos.all():
#                 video_counter += 1
#                 if not user_enrolled and video_counter > 5:
#                     locked = True
#                 else:
#                     locked = False

#                 chapter_videos.append({
#                     "id": video.id,
#                     "title": video.title,
#                     "duration": video.duration,
#                     "file": None if locked else request.build_absolute_uri(video.file.url),
#                     "is_locked": locked
#                 })

#             videos_data.append({
#                 "id": chapter.id,
#                 "title": chapter.title,
#                 "videos": chapter_videos
#             })

#         # دیتا بر اساس وضعیت ثبت‌نام
#         course_data = {
#             "id": course.id,
#             "title": course.title,
#             "thumbnail": request.build_absolute_uri(course.thumbnail.url),
#             "level": course.level,
#             "status": course.status,
#             "instructor": [inst.user.full_name for inst in course.instructor.all()],
#             "description": course.description,
#             "short_description": course.short_description,
#             "category": course.category.title if course.category else None,
#             "features": [f.item for f in course.features.all()],
#             "faqs": [{"question": f.question, "answer": f.answer} for f in course.faqs.all()],
#             "reviews": [
#                 {
#                     "user": r.user.full_name,
#                     "rating": r.rating,
#                     "comment": r.comment,
#                     "created_at": r.created_at
#                 }
#                 for r in course.reviews.all()
#             ],
#             "chapters": videos_data,
#             "total_duration": course.total_duration,
#             "average_rating": course.average_rating
#         }

#         if not user_enrolled:
#             course_data["price"] = course.price
#             course_data["discount_price"] = course.discount_price

#         return Response(course_data, status=status.HTTP_200_OK)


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

        # بررسی ثبت‌نام کاربر
        user_enrolled = (
            request.user.is_authenticated and
            Enrollment.objects.filter(user=request.user, course=course).exists()
        )

        # ساخت لیست ویدیوها بر اساس is_locked
        chapters_data = []
        for chapter in course.chapters.all():
            videos_data = []
            for video in chapter.videos.all():
                locked = video.is_locked and not user_enrolled
                videos_data.append({
                    "id": video.id,
                    "title": video.title,
                    "duration": video.duration,
                    "file": None if locked else request.build_absolute_uri(video.file.url),
                    "is_locked": locked
                })

            chapters_data.append({
                "id": chapter.id,
                "title": chapter.title,
                "videos": videos_data
            })

        course_data = {
            "id": course.id,
            "title": course.title,
            "thumbnail": request.build_absolute_uri(course.thumbnail.url),
            "level": course.level,
            "status": course.status,
            "instructor": [inst.user.full_name for inst in course.instructor.all()],
            "description": course.description,
            "short_description": course.short_description,
            "category": course.category.title if course.category else None,
            "features": [f.item for f in course.features.all()],
            "faqs": [{"question": f.question, "answer": f.answer} for f in course.faqs.all()],
            "reviews": [
                {
                    "user": r.user.full_name,
                    "rating": r.rating,
                    "comment": r.comment,
                    "created_at": r.created_at
                }
                for r in course.reviews.all()
            ],
            "chapters": chapters_data,
            "total_duration": course.total_duration,
            "average_rating": course.average_rating
        }

        # فقط برای کاربرانی که ثبت‌نام نکرده‌اند
        if not user_enrolled:
            course_data["price"] = course.price
            course_data["discount_price"] = course.discount_price

        return Response(course_data, status=status.HTTP_200_OK)