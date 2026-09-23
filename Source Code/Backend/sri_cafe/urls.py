from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from menu import views


urlpatterns = [

    path(
        "admin/",
        admin.site.urls
    ),

    # Home
    path(
        "",
        views.home,
        name="home"
    ),

    # Menu
    path(
        "menu/",
        views.menu,
        name="menu"
    ),

    # Menu Detail
    path(
        "menu/<int:id>/",
        views.menu_detail,
        name="menu_detail"
    ),

    # Order Form
    path(
        "menu/<int:id>/order/",
        views.order_form,
        name="order_form"
    ),

    # Payment Verification
    path(
        "payment/verify/",
        views.verify_payment,
        name="verify_payment"
    ),

    # Order Success
    path(
        "order/success/<int:id>/",
        views.order_success,
        name="order_success"
    ),

    # Order Status
    path(
        "order/status/<int:id>/",
        views.order_status,
        name="order_status"
    ),
    path(
    "order/status/<int:id>/api/",
    views.order_status_api,
    name="order_status_api"
    ),
    # Admin Dashboard
    path(
    "dashboard/",
    views.dashboard,
    name="dashboard"
    ),
   path(
    "sales-report/",
    views.sales_report,
    name="sales_report"
),

path(
    "sales-report/download/",
    views.download_sales_report,
    name="download_sales_report"
),
]


if settings.DEBUG:

    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )