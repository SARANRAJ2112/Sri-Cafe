import csv
import razorpay
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib import messages
from .models import Menu, Contact , Order
from django.utils import timezone
from django.db.models import Count, Sum
from datetime import timedelta
from .models import Order
from django.http import HttpResponse
from django.conf import settings

def home(request):

    if request.method == "POST":

        Contact.objects.create(
            name=request.POST["name"],
            email=request.POST["email"],
            message=request.POST["message"]
        )

        messages.success(
            request,
            "Thank you! Your message has been sent successfully."
        )

        return redirect("home")

    menu_items = Menu.objects.all()

    context = {
        "menu_items": menu_items
    }

    return render(request, "home.html", context)
def menu(request):

    menu_items = Menu.objects.all()

    context = {
        "menu_items": menu_items
    }

    return render(request, "menu.html", context)

def menu_detail(request, id):

    item = get_object_or_404(Menu, id=id)

    return render(request, "menu_detail.html", {
        "item": item
    })
def order_form(request, id):

    item = get_object_or_404(Menu, id=id)

    if request.method == "POST":

        customer_name = request.POST.get("customer_name")
        phone = request.POST.get("phone")
        quantity = int(request.POST.get("quantity", 1))
        address = request.POST.get("address")

        # Calculate total amount
        total_amount = item.price * quantity

        # Create Django order
        order = Order.objects.create(
            item=item,
            customer_name=customer_name,
            phone=phone,
            quantity=quantity,
            address=address,
            total_amount=total_amount,
        )

        # Razorpay client
        client = razorpay.Client(
            auth=(
                settings.RAZORPAY_KEY_ID,
                settings.RAZORPAY_KEY_SECRET
            )
        )

        # Convert rupees to paise
        amount_in_paise = int(total_amount * 100)

        # Create Razorpay order
        razorpay_order = client.order.create({
                "amount": amount_in_paise,
                "currency": "INR",
                "receipt": f"order_{order.id}",
                "payment_capture": 1,
            })
        print("RAZORPAY KEY:", settings.RAZORPAY_KEY_ID)
        print("RAZORPAY ORDER ID:", razorpay_order["id"])
        print("RAZORPAY AMOUNT:", razorpay_order["amount"])

        # Save Razorpay Order ID
        order.razorpay_order_id = razorpay_order["id"]
        order.save()

        return render(request, "payment.html", {
            "order": order,
            "razorpay_order": razorpay_order,
            "razorpay_key": settings.RAZORPAY_KEY_ID,
        })

    return render(request, "order_form.html", {
        "item": item
    })
def order_success(request, id):
    order = get_object_or_404(Order, id=id)

    print("SUCCESS ORDER:", order.id)
    print("ITEM:", order.item.name)
    print("QUANTITY:", order.quantity)
    print("TOTAL:", order.total_amount)
    print("CUSTOMER:", order.customer_name)
    print("PHONE:", order.phone)

    return render(request, "order_success.html", {
        "order": order,
    })
def order_status(request, id):

    order = get_object_or_404(
        Order,
        id=id
    )

    return render(
        request,
        "order_status.html",
        {
            "order": order
        }
    )
def order_status_api(request, id):

    order = get_object_or_404(
        Order,
        id=id
    )

    return JsonResponse({
        "order_status": order.order_status,
        "order_status_display": order.get_order_status_display(),
        "payment_status": order.payment_status,
    })

def verify_payment(request):

    if request.method != "POST":
        return redirect("home")

    payment_id = request.POST.get("razorpay_payment_id")
    razorpay_order_id = request.POST.get("razorpay_order_id")
    signature = request.POST.get("razorpay_signature")

    # Make sure all Razorpay values exist
    if not payment_id or not razorpay_order_id or not signature:
        return render(
            request,
            "payment_failed.html",
            {
                "error": "Payment verification data is missing."
            }
        )

    # IMPORTANT:
    # Find the order using OUR database's Razorpay order ID.
    order = get_object_or_404(
        Order,
        razorpay_order_id=razorpay_order_id
    )

    # -------------------------------------------------
    # DUPLICATE PROTECTION
    # -------------------------------------------------

    if order.payment_status == "PAID":

        print("PAYMENT ALREADY VERIFIED:", order.id)

        return redirect(
            "order_success",
            id=order.id
        )

    # -------------------------------------------------
    # RAZORPAY CLIENT
    # -------------------------------------------------

    client = razorpay.Client(
        auth=(
            settings.RAZORPAY_KEY_ID,
            settings.RAZORPAY_KEY_SECRET
        )
    )

    try:

        # -------------------------------------------------
        # STEP 1: VERIFY SIGNATURE
        # -------------------------------------------------

        client.utility.verify_payment_signature({
            "razorpay_order_id": order.razorpay_order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature,
        })

        print("SIGNATURE VERIFIED:", payment_id)

        # -------------------------------------------------
        # STEP 2: FETCH PAYMENT FROM RAZORPAY
        # -------------------------------------------------

        payment = client.payment.fetch(payment_id)

        print("RAZORPAY PAYMENT STATUS:", payment["status"])

        # -------------------------------------------------
        # STEP 3: CHECK PAYMENT STATUS
        # -------------------------------------------------

        if payment["status"] != "captured":

            print(
                "PAYMENT NOT CAPTURED:",
                payment["status"]
            )

            return render(
                request,
                "payment_failed.html",
                {
                    "order": order,
                    "error": (
                        "Payment was authorised but "
                        "has not been captured yet."
                    )
                }
            )

        # -------------------------------------------------
        # STEP 4: SAVE VERIFIED PAYMENT
        # -------------------------------------------------

        order.razorpay_payment_id = payment_id
        order.payment_status = "PAID"

        order.save(
            update_fields=[
                "razorpay_payment_id",
                "payment_status",
            ]
        )

        print(
            "PAYMENT VERIFIED AND MARKED PAID:",
            order.id
        )

        # -------------------------------------------------
        # STEP 5: SUCCESS PAGE
        # -------------------------------------------------

        return redirect(
            "order_success",
            id=order.id
        )

    except razorpay.errors.SignatureVerificationError:

        order.payment_status = "FAILED"

        order.save(
            update_fields=[
                "payment_status"
            ]
        )

        print(
            "PAYMENT SIGNATURE VERIFICATION FAILED:",
            order.id
        )

        return render(
            request,
            "payment_failed.html",
            {
                "order": order,
                "error": "Payment verification failed."
            }
        )

    except Exception as e:

        print(
            "PAYMENT VERIFICATION ERROR:",
            str(e)
        )

        return render(
            request,
            "payment_failed.html",
            {
                "order": order,
                "error": "Unable to verify payment."
            }
        )
def dashboard(request):

    # =========================
    # BASIC DASHBOARD COUNTS
    # =========================

    total_orders = Order.objects.count()

    paid_orders = Order.objects.filter(
        payment_status="PAID"
    ).count()

    total_sales = Order.objects.filter(
        payment_status="PAID"
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or 0


    # =========================
    # ORDER STATUS
    # =========================

    pending_orders = Order.objects.filter(
        order_status="PLACED"
    ).count()

    preparing_orders = Order.objects.filter(
        order_status="PREPARING"
    ).count()

    ready_orders = Order.objects.filter(
        order_status="READY"
    ).count()

    completed_orders = Order.objects.filter(
        order_status="COMPLETED"
    ).count()


    # =========================
    # TODAY
    # =========================

    today = timezone.localdate()

    today_orders = Order.objects.filter(
        ordered_at__date=today
    ).count()

    today_paid_orders = Order.objects.filter(
        ordered_at__date=today,
        payment_status="PAID"
    ).count()

    today_sales = Order.objects.filter(
        ordered_at__date=today,
        payment_status="PAID"
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or 0

    today_completed_orders = Order.objects.filter(
        ordered_at__date=today,
        order_status="COMPLETED"
    ).count()


    # =========================
    # THIS MONTH
    # =========================

    month_start = today.replace(day=1)

    monthly_orders = Order.objects.filter(
        ordered_at__date__gte=month_start
    ).count()

    monthly_paid_orders = Order.objects.filter(
        ordered_at__date__gte=month_start,
        payment_status="PAID"
    ).count()

    monthly_sales = Order.objects.filter(
        ordered_at__date__gte=month_start,
        payment_status="PAID"
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or 0


    # =========================
    # LATEST 5 ORDERS
    # =========================

    recent_orders = Order.objects.select_related(
        "item"
    ).order_by(
        "-ordered_at"
    )[:5]


    # =========================
    # TOP SELLING ITEMS
    # =========================

    top_items = Order.objects.filter(
        payment_status="PAID"
    ).values(
        "item__name"
    ).annotate(
        order_count=Count("id"),
        total_quantity=Sum("quantity")
    ).order_by(
        "-total_quantity"
    )[:5]


    # =========================
    # LAST 7 DAYS SALES
    # =========================

    sales_data = []

    for i in range(6, -1, -1):

        date = today - timedelta(days=i)

        total = Order.objects.filter(
            ordered_at__date=date,
            payment_status="PAID"
        ).aggregate(
            total=Sum("total_amount")
        )["total"] or 0

        sales_data.append({
            "date": date.strftime("%a"),
            "amount": float(total),
        })


    # =========================
    # CONTEXT
    # =========================

    context = {

        # Overall
        "total_orders": total_orders,
        "paid_orders": paid_orders,
        "total_sales": total_sales,

        # Status
        "pending_orders": pending_orders,
        "preparing_orders": preparing_orders,
        "ready_orders": ready_orders,
        "completed_orders": completed_orders,

        # Today
        "today_orders": today_orders,
        "today_paid_orders": today_paid_orders,
        "today_sales": today_sales,
        "today_completed_orders": today_completed_orders,

        # This month
        "monthly_orders": monthly_orders,
        "monthly_paid_orders": monthly_paid_orders,
        "monthly_sales": monthly_sales,

        # Orders
        "recent_orders": recent_orders,

        # Top items
        "top_items": top_items,

        # Chart
        "sales_data": sales_data,
    }

    
    
    return render(
        request,
        "dashboard.html",
        context
    )
def download_sales_report(request):

    orders = Order.objects.filter(
        payment_status="PAID"
    ).select_related(
        "item"
    ).order_by(
        "-ordered_at"
    )

    response = HttpResponse(
        content_type="text/csv"
    )

    response["Content-Disposition"] = (
        'attachment; filename="sri_cafe_sales_report.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Order ID",
        "Customer",
        "Phone",
        "Item",
        "Quantity",
        "Total Amount",
        "Payment Status",
        "Order Status",
        "Ordered At",
    ])

    for order in orders:

        writer.writerow([
            order.id,
            order.customer_name,
            order.phone,
            order.item.name,
            order.quantity,
            order.total_amount,
            order.payment_status,
            order.order_status,
            order.ordered_at,
        ])

    return response
def sales_report(request):

    today = timezone.localdate()

    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")

    report_type = request.GET.get("report", "today")

    if report_type == "today":

        start_date = today
        end_date = today

    elif report_type == "7days":

        start_date = today - timedelta(days=6)
        end_date = today

    elif report_type == "month":

        start_date = today.replace(day=1)
        end_date = today

    elif report_type == "custom":

        if start_date:
            start_date = timezone.datetime.strptime(
                start_date,
                "%Y-%m-%d"
            ).date()
        else:
            start_date = today

        if end_date:
            end_date = timezone.datetime.strptime(
                end_date,
                "%Y-%m-%d"
            ).date()
        else:
            end_date = today

    orders = Order.objects.filter(
        payment_status="PAID",
        ordered_at__date__gte=start_date,
        ordered_at__date__lte=end_date
    ).select_related(
        "item"
    ).order_by(
        "-ordered_at"
    )

    total_orders = orders.count()

    total_sales = orders.aggregate(
        total=Sum("total_amount")
    )["total"] or 0

    total_quantity = orders.aggregate(
        total=Sum("quantity")
    )["total"] or 0

    top_items = orders.values(
        "item__name"
    ).annotate(
        quantity=Sum("quantity")
    ).order_by(
        "-quantity"
    )[:5]

    context = {
        "orders": orders,
        "start_date": start_date,
        "end_date": end_date,
        "report_type": report_type,
        "total_orders": total_orders,
        "total_sales": total_sales,
        "total_quantity": total_quantity,
        "top_items": top_items,
    }

    return render(
        request,
        "sales_report.html",
        context
    )