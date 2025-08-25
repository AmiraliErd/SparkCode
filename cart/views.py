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

    def get(self, request):
        user_order = Order.objects.filter(user=request.user, is_paid=False)
        serializer = OrderSerializer(user_order, many=False)

        return Response(serializer.data, status=status.HTTP_200_OK)


ZIBAL_MERCHANT = "zibal"  # برای تست
ZIBAL_CALLBACK = "http://127.0.0.1:8000/api/payment/callback/"
class PaymentRequestAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order = Order.objects.filter(user=request.user, is_paid=False).first()
        if not order or not order.items.exists():
            return Response({"error": "سبد خرید شما خالی است."}, status=400)

        amount = order.total_price * 10
        payment = Payment.objects.create(order=order, amount=amount)

        payload = {
            "merchant": ZIBAL_MERCHANT,
            "callbackUrl": ZIBAL_CALLBACK,
            "amount": amount,
            "orderId": str(order.id),
            "mobile": getattr(request.user, "phone", ""),
            "description": f"پرداخت سفارش {order.id}",
        }
        response = requests.post("https://gateway.zibal.ir/v1/request", json=payload).json()

        if response["result"] != 100:
            return Response({"detail": "خطا در ایجاد تراکنش", "error": response}, status=400)

        payment.track_id = response["trackId"]
        payment.save()

        # لینک پرداخت زیبال
        pay_url = f"https://gateway.zibal.ir/start/{response['trackId']}"

        return Response({
            "message": "تراکنش ساخته شد.",
            "payment_url": pay_url,
            "track_id": payment.track_id
        }, status=200)
    

class PaymentCallbackAPIView(APIView):
    permission_classes = [AllowAny]  # چون زیبال صدا میزنه

    def get(self, request):
        track_id = request.query_params.get("trackId")
        if not track_id:
            return Response({"detail": "trackId یافت نشد."}, status=400)

        payment = get_object_or_404(Payment, track_id=track_id)
        verify_payload = {
            "merchant": ZIBAL_MERCHANT,
            "trackId": track_id
        }
        verify_response = requests.post("https://gateway.zibal.ir/v1/verify", json=verify_payload).json()

        if verify_response["result"] == 100:  # موفق
            payment.status = "success"
            payment.ref_number = verify_response.get("refNumber")
            payment.save()

            order = payment.order
            order.is_paid = True
            order.save()

            # ایجاد Enrollment برای همه‌ی آیتم‌ها
            for item in order.items.all():
                Enrollment.objects.get_or_create(user=order.user, course=item.course)

            return Response({"message": "پرداخت موفقیت‌آمیز بود."}, status=200)

        else:  # ناموفق
            payment.status = "failed"
            payment.save()
            return Response({
                "message": "پرداخت ناموفق بود.",
                "zibal_result": verify_response["result"]
            }, status=400)



# class MyCartView(APIView):
#     permission_classes = [IsAuthenticated]
    
#     def get(self, request):
#         user = request.user
        
#         user_order = Order.objects.filter(user=user, is_paid=False).order_by('')        
        
#         ser = OrderSerializer(user_order,many=False)
#         return Response(ser.data, status=status.HTTP_200_OK)