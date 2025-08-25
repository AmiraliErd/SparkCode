from rest_framework import serializers
from .models import Course, Chapter, Video, CourseFeature, FAQ, CourseReview, Instructor


class VideoSerializer(serializers.ModelSerializer):
    file = serializers.SerializerMethodField()
    is_locked = serializers.SerializerMethodField()

    class Meta:
        model = Video
        fields = ["id", "title", "duration", "file", "is_locked"]

    def get_file(self, obj):
        request = self.context.get("request")
        user_enrolled = self.context.get("user_enrolled", False)
        if obj.is_locked and not user_enrolled:
            return None
        return request.build_absolute_uri(obj.file.url) if obj.file else None

    def get_is_locked(self, obj):
        user_enrolled = self.context.get("user_enrolled", False)
        return obj.is_locked and not user_enrolled


class ChapterSerializer(serializers.ModelSerializer):
    videos = VideoSerializer(many=True)

    class Meta:
        model = Chapter
        fields = ["id", "title", "videos"]


class CourseFeatureSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseFeature
        fields = ["item"]


class FAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQ
        fields = ["question", "answer"]


class CourseReviewSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="user.full_name")

    class Meta:
        model = CourseReview
        fields = ["user", "rating", "comment", "created_at"]


class InstructorSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="user.full_name")

    class Meta:
        model = Instructor
        fields = ["full_name", "bio", "avatar"]


class CourseListSerializer(serializers.ModelSerializer):
    instructor = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            'id',
            'slug',
            'thumbnail',
            'title',
            'level',
            'status',
            'instructor',
            'price',
            'total_duration',
            'instructor'
        ]

    def get_instructor(self, obj):
        return [str(ins) for ins in obj.instructor.all()]


class CourseDetailSerializer(serializers.ModelSerializer):
    instructor = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = "__all__"

    def get_instructor(self, obj):
        return [str(ins) for ins in obj.instructor.all()]


class CourseDetailSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.title", default=None)
    features = CourseFeatureSerializer(many=True)
    faqs = FAQSerializer(many=True)
    reviews = CourseReviewSerializer(many=True)
    chapters = ChapterSerializer(many=True)
    instructor = InstructorSerializer(many=True)
    thumbnail = serializers.SerializerMethodField()
    total_duration = serializers.ReadOnlyField()
    average_rating = serializers.ReadOnlyField()

    class Meta:
        model = Course
        fields = [
            "id",
            "slug",
            "title",
            "thumbnail",
            "level",
            "status",
            "instructor",
            "description",
            "short_description",
            "category",
            "features",
            "prerequisite",
            "faqs",
            "reviews",
            "chapters",
            "total_duration",
            "average_rating",
            "price",
            "discount_price",
        ]

    def get_thumbnail(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.thumbnail.url) if obj.thumbnail else None

    # تبدیل یک شئ به دیکشنری و اعمال تغییرات روی اون
    def to_representation(self, instance):
        """قیمت رو فقط وقتی کاربر ثبت‌نام نکرده برگردونیم"""
        representation = super().to_representation(instance)
        user_enrolled = self.context.get("user_enrolled", False)
        if user_enrolled:
            representation.pop("price", None)
            representation.pop("discount_price", None)
        return representation