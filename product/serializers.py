from rest_framework import serializers
from .models import Course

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