from django.contrib import admin
from .models import Menu, Contact , Order


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "category")
    search_fields = ("name", "category")
    list_filter = ("category",)


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "created_at")
    search_fields = ("name", "email")
    list_filter = ("created_at",)
@admin.register(Order)

class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "customer_name",
        "item",
        "quantity",
        "total_amount",
        "payment_status",
        "order_status",
        "ordered_at",
    )

    list_filter = (
        "payment_status",
        "order_status",
        "ordered_at",
    )

    search_fields = (
        "customer_name",
        "phone",
        "razorpay_order_id",
        "razorpay_payment_id",
    )