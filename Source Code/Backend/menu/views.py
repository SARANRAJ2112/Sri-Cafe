from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Menu, Contact , Order
import razorpay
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