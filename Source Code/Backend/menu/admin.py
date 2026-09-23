from django.contrib import admin
from django import forms
from .models import Menu, Contact, Order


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


class OrderAdminForm(forms.ModelForm):

    class Meta:
        model = Order
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Existing unpaid order
        if self.instance.pk and self.instance.payment_status != "PAID":

            self.fields["order_status"].choices = [
                choice
                for choice in self.fields["order_status"].choices
                if choice[0] != "COMPLETED"
            ]

    def clean(self):
        cleaned_data = super().clean()

        order_status = cleaned_data.get("order_status")

        # Safety check
        if (
            self.instance.pk
            and self.instance.payment_status != "PAID"
            and order_status == "COMPLETED"
        ):
            raise forms.ValidationError(
                "An unpaid order cannot be marked as Completed."
            )

        return cleaned_data


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    # Normal Order edit page
    form = OrderAdminForm

    list_display = (
        "id",
        "customer_name",
        "item",
        "quantity",
        "total_amount",
        "payment_status",
        "order_status",
        "ordered_at",
    )

    # Enable status dropdown in the Orders list
    list_editable = (
        "order_status",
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

    ordering = ("-ordered_at",)

    list_per_page = 20

    # IMPORTANT:
    # Use our custom form for list_editable
    def get_changelist_form(self, request, **kwargs):

        kwargs["form"] = OrderAdminForm

        return super().get_changelist_form(
            request,
            **kwargs
        )