from django.urls import path
from .views import OrderAddItemView, OrderRemoveItemView, ApplyDiscountView
     

app_name = 'cart'
urlpatterns = [
    path("orders/add-item/", OrderAddItemView.as_view()),
    path("orders/remove-item/<int:item_id>/", OrderRemoveItemView.as_view()),
    path("apply-discount/<int:order_id>/", ApplyDiscountView.as_view()),
]
