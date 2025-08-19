from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db import transaction
from rest_framework.permissions import IsAuthenticated, AllowAny
from product.models import Enrollment
from .models import Order, OrderItem, Course, DiscountCode, Payment
from .serializers import OrderSerializer
from django.utils import timezone
import requests
from django.conf import settings
import zibal.zibal as zibal


class OrderAddItemView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        course_slug = request.data.get("course_slug")
        if not course_slug:
            return Response({"error": "شناسه دوره الزامی است"}, status=status.HTTP_400_BAD_REQUEST)

        course = get_object_or_404(Course, slug=course_slug)

        # جلوگیری از افزودن دوره‌ای که قبلاً خریداری شده
        if Enrollment.objects.filter(user=request.user, course=course).exists():
            return Response({"error": "این دوره قبلاً توسط شما ثبت‌نام شده است."},
                            status=status.HTTP_400_BAD_REQUEST)

        # سفارش پرداخت‌ نشده کاربر
        order = Order.objects.filter(user=request.user, is_paid=False).first()
        created_order = False
        if order is None:
            order = Order.objects.create(user=request.user)
            created_order = True

        # عدم افزودن تکراری همان دوره
        if OrderItem.objects.filter(order=order, course=course).exists():
            return Response({"error": "این دوره قبلاً به سبد خرید اضافه شده است."},
                            status=status.HTTP_400_BAD_REQUEST)

        item_price = course.discount_price if course.discount_price is not None else course.price
        OrderItem.objects.create(order=order, course=course, price=item_price)

        order.total_price = order.calculate_total()
        order.save(update_fields=["total_price"])

        serializer = OrderSerializer(order)
        return Response(serializer.data,
                         status=status.HTTP_201_CREATED if created_order else status.HTTP_200_OK)


class OrderRemoveItemView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def delete(self, request, item_id):
        item = get_object_or_404(OrderItem.objects.select_related("order"),
            id=item_id,
            order__user=request.user,
            order__is_paid=False,
        )
        order = item.order
        item.delete()

        if not order.items.exists():
            order_id = order.id
            order.delete()
            return Response(
                {"message": "سفارش شما حذف شد",
                 "order_deleted": True,
                 "order_id": order_id},
                status=status.HTTP_200_OK
            )

        # در غیر این‌صورت total_price را آپدیت کن
        order.total_price = order.calculate_total()
        order.save(update_fields=["total_price"])

        return Response({"message": "آیتم از سبد خرید حذف شد.", "order_deleted": False},
                         status=status.HTTP_200_OK)


class ApplyDiscountView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        order = get_object_or_404(Order, id=order_id, is_paid=False, user=request.user)
        code_name = request.data.get("code")

        if order.is_discounted:
            return Response({"error": "تخفیف بر روی سبد خرید شما اعمال شده است"}, status=status.HTTP_400_BAD_REQUEST)
        else:
            discount_code = DiscountCode.objects.filter(
                name=code_name,
                is_active=True,
                valid_from__lte=timezone.now(),
                valid_to__gte=timezone.now(),
                quantity__gt=0
            ).exists()

            if not discount_code:
                return Response({"error": "کد تخفیف معتبر نیست"}, status=status.HTTP_400_BAD_REQUEST)

            discount = get_object_or_404(
                DiscountCode,
                name=code_name,
                is_active=True,
                valid_from__lte=timezone.now(),
                valid_to__gte=timezone.now(),
                quantity__gt=0
            )

            total = order.calculate_total()

            if discount.discount_type == "percent":
                discount_amount = (total * discount.discount_value) / 100
            else:
                discount_amount = discount.discount_value

            final_price = max(total - discount_amount, 0)

            discount.quantity -= 1
            order.total_price = final_price
            order.is_discounted = True
            order.save()
            discount.save()

            return Response({
                "message": "کد تخفیف با موفقیت اعمال شد",
                "price": total,
                "discount_price": discount.discount_value,
                "discount_type": discount.discount_type,
                "final_price": final_price
            }, status=status.HTTP_200_OK)
        

class CancelDiscountView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        order = get_object_or_404(Order, id=order_id, is_paid=False, user=request.user)
        code_name = request.data.get("code")

        if not order.is_discounted:
            return Response({"error": "کد تخفیفی بر روی سبد خرید شما اعمال نشده است"}, status=status.HTTP_400_BAD_REQUEST)
        else:
            discount_code = DiscountCode.objects.filter(
                name=code_name,
                is_active=True,
                valid_from__lte=timezone.now(),
                valid_to__gte=timezone.now(),
                quantity__gt=0
            ).exists()

            if not discount_code:
                return Response({"error": "کد تخفیف معتبر نیست"}, status=status.HTTP_400_BAD_REQUEST)

            discount = get_object_or_404(
                DiscountCode,
                name=code_name,
                is_active=True,
                valid_from__lte=timezone.now(),
                valid_to__gte=timezone.now(),
                quantity__gt=0
            )

            total = float(order.total_price)
            if discount.discount_type == "percent":
                final_price = total / (1 - (discount.discount_value/100))
            else:
                final_price = total + discount.discount_value

            discount.quantity += 1
            order.total_price = final_price
            order.is_discounted = False
            order.save()
            discount.save()

            return Response({
                "message": "کد تخفیف حذف شد",
                "price": total,
                "discount_price": discount.discount_value,
                "discount_type": discount.discount_type,
                "final_price": final_price
            }, status=status.HTTP_200_OK)


class CartDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        order = get_object_or_404(Order, id=order_id, is_paid=False, user=request.user)
        serializer = OrderSerializer(order)

        return Response(serializer.data, status=status.HTTP_200_OK)


class PaymentRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        order = get_object_or_404(Order, id=order_id, user=request.user, is_paid=False)

        if order.items.count() == 0:
            return Response({"error": "سبد خرید خالی است"}, status=status.HTTP_400_BAD_REQUEST)

        zb = zibal.zibal(settings.ZIBAL_MERCHANT_ID, settings.ZIBAL_CALLBACK_URL)
        amount = int(order.total_price) * 10

        request_to_zibal = zb.request(amount)
        
        if request_to_zibal['result'] != 100:  # یعنی موفق نبوده
            return Response({"error": zb.request_result(request_to_zibal['result'])}, status=status.HTTP_400_BAD_REQUEST)
        else:
            track_id = request_to_zibal['trackId']

            payment = Payment.objects.create(
                order=order,
                track_id=track_id,
                amount=amount,
                status="pending"
            )

            return Response({
                "message": "درخواست پرداخت ایجاد شد",
                "track_id": track_id,
                "payment_url": f"https://gateway.zibal.ir/start/{track_id}/"
            }, status=status.HTTP_201_CREATED)
    

class PaymentVerifyView(APIView):
    permission_classes = [AllowAny]  # چون زیبال صدا میزنه

    def get(self, request):
        track_id = request.query_params.get("trackId")
        if not track_id:
            return Response({"error": "trackId الزامی است"}, status=status.HTTP_400_BAD_REQUEST)

        payment = get_object_or_404(Payment, track_id=track_id)

        zb = zibal.zibal(settings.ZIBAL_MERCHANT_ID, settings.ZIBAL_CALLBACK_URL)
        verify_zibal = zb.verify(track_id)
        verify_result = verify_zibal['result']
        
        if verify_result == 100:
            payment.status = "success"
            payment.ref_number = verify_zibal['refNumber']
            payment.save()

            order = payment.order
            order.is_paid = True
            order.save()

            # ساخت Enrollment برای هر course
            for item in order.items.all():
                Enrollment.objects.get_or_create(user=order.user, course=item.course)

            return Response({
                "message": "پرداخت با موفقیت انجام شد",
                "ref_number": payment.ref_number,
                "amount": payment.amount
            }, status=status.HTTP_200_OK)

        else:
            payment.status = "failed"
            payment.save()
            return Response({"error": zb.verify_result(verify_result)}, status=status.HTTP_400_BAD_REQUEST)
        