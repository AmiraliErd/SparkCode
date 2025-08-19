from django.urls import path
from .views import OrderAddItemView, OrderRemoveItemView, ApplyDiscountView, CartDetailView,\
      CancelDiscountView, PaymentRequestView, PaymentVerifyView
     

app_name = 'cart'
urlpatterns = [
    path("orders/cart-detail/<int:order_id>/", CartDetailView.as_view()),
    path("orders/add-item/", OrderAddItemView.as_view()),
    path("orders/remove-item/<int:item_id>/", OrderRemoveItemView.as_view()),
    path("orders/apply-discount/<int:order_id>/", ApplyDiscountView.as_view()),
    path("orders/cancel-discount/<int:order_id>/", CancelDiscountView.as_view()),
    path("payment/request/<int:order_id>/", PaymentRequestView.as_view()),
    path("payment/verify/", PaymentVerifyView.as_view()),
]
