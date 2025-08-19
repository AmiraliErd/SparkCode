from django.db import models
from django.conf import settings
from user.models import User, Instructor
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from django.utils.text import slugify

class Category(models.Model):
    parent = models.ForeignKey('self', blank=True, null=True, on_delete=models.CASCADE, related_name='subs')
    title = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    # def save(self, force_insert=False, force_update=False, using=None, update_fields=None):
    #     self.slug = slugify(self.title)
    #     super(Category, self).save()
    
    class Meta:
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"

    def __str__(self):
        return self.title


class Course(models.Model):
    class Level(models.TextChoices):
        BEGINNER = 'beginner', _('مقدماتی')
        INTERMEDIATE = 'intermediate', _('متوسط')
        ADVANCED = 'advanced', _('پیشرفته')

    class Status(models.TextChoices):
        ONGOING = 'ongoing', _('در حال برگزاری')
        FINISHED = 'finished', _('خاتمه یافته')
        COMING_SOON = 'coming_soon', _('به زودی')

    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name="courses")
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    thumbnail = models.ImageField(upload_to="courses/thumbnails/")
    price = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    discount_price = models.DecimalField(max_digits=12, decimal_places=0, blank=True, null=True)  # قیمت تخفیف
    intro_video = models.FileField(upload_to="courses/intro_videos/", null=True, blank=True)
    short_description = models.TextField()
    description = models.TextField()
    level = models.CharField(max_length=20, choices=Level.choices, default=Level.BEGINNER)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ONGOING)
    instructor = models.ManyToManyField(Instructor, related_name="courses")
    prerequisite = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    # def save(self, force_insert=False, force_update=False, using=None, update_fields=None):
    #     self.slug = slugify(self.title)
    #     super(Course, self).save()

    class Meta:
        verbose_name = "دوره"
        verbose_name_plural = "دوره‌ها"

    def __str__(self):
        return self.title

    @property
    def total_duration(self):
        total_seconds = sum(video.duration for video in Video.objects.filter(chapter__course=self))
        return total_seconds  # می‌توان تبدیل به ساعت/دقیقه کرد

    @property
    def average_rating(self):
        reviews = self.reviews.all()
        if reviews.exists():
            return round(sum(r.rating for r in reviews) / reviews.count(), 1)
        return 0


class Enrollment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    purchase_date = models.DateTimeField(auto_now_add=True)
    progress = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # درصد پیشرفت

    class Meta:
        unique_together = ('user', 'course')  # جلوگیری از خرید تکراری یک دوره


class CourseFeature(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="features")
    item = models.CharField(max_length=255)

    class Meta:
        verbose_name = "ویژگی دوره"
        verbose_name_plural = "ویژگی‌های دوره"

    def __str__(self):
        return f"{self.course} - {self.item}"


class FAQ(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="faqs")
    question = models.CharField(max_length=500)
    answer = models.TextField()

    class Meta:
        verbose_name = "سوال متداول"
        verbose_name_plural = "سوالات متداول"

    def __str__(self):
        return self.question


class CourseReview(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "نظر دوره"
        verbose_name_plural = "نظرات دوره"

    def __str__(self):
        return f"{self.user} - {self.course}"


class Chapter(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="chapters")
    title = models.CharField(max_length=200)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "سرفصل"
        verbose_name_plural = "سرفصل‌ها"
        ordering = ["order"]

    def __str__(self):
        return f"{self.course} - {self.title}"


class Video(models.Model):
    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name="videos")
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to="courses/videos/")
    duration = models.PositiveIntegerField()
    is_locked = models.BooleanField(default=False)  # برای 5 ویدیو اول
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "ویدیو"
        verbose_name_plural = "ویدیوها"
        ordering = ["order"]

    def __str__(self):
        return self.title
