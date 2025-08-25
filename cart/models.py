from django.db import models
from user.models import User
from product.models import Course


class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    total_price = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    is_discounted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    is_paid = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'سفارش'
        verbose_name_plural = 'سفارش ها'

    def calculate_total(self):
        total = sum(item.price for item in self.items.all())
        return total

    def __str__(self):
        return f"{self.id} - {self.user.full_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='items')
    price = models.DecimalField(max_digits=12, decimal_places=0, default=0)

    class Meta:
        verbose_name = 'آیتم سفارش'
        verbose_name_plural = 'آیتم های سفارش'

    def __str__(self):
        return f"{self.order.user.full_name} - {self.course.title}"

    class Meta:
        unique_together = ('order', 'course')


class DiscountCode(models.Model):
    name = models.CharField(max_length=10, unique=True)
    discount_type = models.CharField(max_length=10, default='percent', choices=[
        ('percent', 'درصدی'), ('fixed', 'مبلغ ثابت'),])
    discount_value = models.PositiveIntegerField(default=0)
    quantity = models.SmallIntegerField(default=1)
    valid_from = models.DateTimeField(null=True, blank=True)
    valid_to = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'کد تخفیف'
        verbose_name_plural = 'کد های تخفیف'

    def __str__(self):
        return self.name


class DiscountUsage(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="discount_usage")
    discount = models.ForeignKey(DiscountCode, on_delete=models.CASCADE, related_name="usages")
    used_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "استفاده از کد تخفیف"
        verbose_name_plural = "سوابق استفاده از کد تخفیف"

    def __str__(self):
        return f"Order {self.order.id} - {self.discount.name}"

    
class Payment(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="payment")
    track_id = models.CharField(max_length=50, blank=True, null=True)   # از زیبال
    ref_number = models.CharField(max_length=50, blank=True, null=True) # بعد از وریفای
    amount = models.PositiveIntegerField()  # مبلغ ریال
    status = models.CharField(max_length=20, default="pending", choices=[
        ('pending', 'در حال پرداخت'), ('success', 'پرداخت موفق'), ('failed', 'پرداخت ناموفق')])
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment {self.id} for Order {self.order.id} ({self.status})"
