from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),

    path(
        "<int:id>/",
        views.menu_detail,
        name="menu_detail"
    ),

    path(
        "<int:id>/order/",
        views.order_form,
        name="order_form"
    ),

    path(
        "order/success/<int:id>/",
        views.order_success,
        name="order_success"
    ),
     path(
        "payment/verify/",
        views.verify_payment,
        name="verify_payment"
    ),
]