from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.hashers import make_password, check_password
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST
from django.db import IntegrityError, transaction
from django.db.models import F
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from django.utils.dateparse import parse_date
from .models import products, users, orders


def _mobile_number(value):
    if (
        not value
        or len(value) > 20
        or not value.isascii()
        or not value.isdecimal()
        or not value.strip("0")
    ):
        return None
    return value


def _order_summary_context(user, product, error=None):
    return {
        "user": user,
        "product": product,
        "error": error,
    }


def onlineshoping(request):
    return redirect("onlineshoping:home")


def pro(request):
    prodata = products.objects.all()
    user = users.objects.filter(id=request.session.get("user_id")).first()
    if request.session.get("user_id") and user is None:
        request.session.flush()
    return render(request, "onlineshoping/index.html", {
        "value": prodata,
        "username": user.firstname if user else "",
    })


def get(request):
    name = ""
    if request.method == "POST":
        name = request.POST.get("your_name", "").strip()
    return render(request, "onlineshoping/home.html", {"name": name})


def form(request):
    if request.method == "POST":
        fname = request.POST.get("f_name", "").strip()
        lname = request.POST.get("l_name", "").strip()
        mobile = _mobile_number(request.POST.get("mobile", "").strip())
        raw_password = request.POST.get("password", "")
        date = parse_date(request.POST.get("date", ""))
        address = request.POST.get("address", "").strip()
        error = None

        if not fname or len(fname) > 100 or not lname or len(lname) > 100:
            error = "Enter a first and last name of 100 characters or fewer."
        elif mobile is None:
            error = "Enter a valid mobile number."
        elif not raw_password or not date or not address:
            error = "Complete all fields with valid values."
        elif date > timezone.localdate():
            error = "Date of birth cannot be in the future."
        else:
            user_obj = users(
                firstname=fname,
                lastname=lname,
                mobile=mobile,
                date=date,
                address=address,
                password="",
            )
            try:
                validate_password(raw_password, user_obj)
            except ValidationError as exc:
                error = " ".join(exc.messages)
            else:
                user_obj.password = make_password(raw_password)
                try:
                    with transaction.atomic():
                        user_obj.save()
                except IntegrityError:
                    error = "That mobile number is already registered."
                else:
                    return redirect("onlineshoping:login_view")

        return render(request, "onlineshoping/form.html", {
            "error": error,
            "form_data": request.POST,
        })

    return render(request, "onlineshoping/form.html")


def login_view(request):
    error = None
    if request.method == "POST":
        mobile = _mobile_number(request.POST.get("mobile", "").strip())
        password = request.POST.get("password", "")
        if mobile is None or not password:
            error = "Invalid mobile number or password."
        else:
            try:
                user = users.objects.get(mobile=mobile)
            except users.DoesNotExist:
                error = "Invalid mobile number or password."
            else:
                if check_password(password, user.password):
                    request.session["user_id"] = user.id
                    return redirect("onlineshoping:index")
                error = "Invalid mobile number or password."

    return render(request, "onlineshoping/login.html", {"error": error})


@never_cache
@require_POST
def logout(request):
    request.session.flush()
    return redirect("onlineshoping:login_view")


@require_POST
def ordersummary(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("onlineshoping:login_view")
    try:
        user = users.objects.get(id=user_id)
    except users.DoesNotExist:
        request.session.flush()
        return redirect("onlineshoping:login_view")

    product_id = request.POST.get("product_id")
    product = get_object_or_404(products, id=product_id)
    return render(request, "onlineshoping/ordersummary.html",
                  _order_summary_context(user, product))


@require_http_methods(["GET", "POST"])
def confirmorder(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("onlineshoping:login_view")

    user = users.objects.filter(id=user_id).first()
    if user is None:
        request.session.flush()
        return redirect("onlineshoping:login_view")

    if request.method == "GET":
        order_id = request.session.pop("last_order_id", None)
        if not order_id:
            return redirect("onlineshoping:index")
        order = orders.objects.filter(
            id=order_id, customer=user
        ).select_related("product").first()
        if order is None:
            return redirect("onlineshoping:index")
        return render(request, "onlineshoping/confirmorder.html", {"order": order})

    product = get_object_or_404(products, id=request.POST.get("product_id"))
    with transaction.atomic():
        stock_updated = products.objects.filter(
            id=product.id, quantity__gt=0
        ).update(quantity=F("quantity") - 1)
        if stock_updated:
            product.refresh_from_db()
            order = orders.objects.create(
                customer=user,
                product=product,
                day=timezone.now().isoformat(),
            )

    if not stock_updated:
        product.refresh_from_db()
        return render(
            request,
            "onlineshoping/ordersummary.html",
            _order_summary_context(user, product, "This product is out of stock."),
        )

    request.session["last_order_id"] = order.id
    return redirect("onlineshoping:confirmorder")

def order_list(request):
    user_id = request.session.get("user_id")

    if not user_id:
        return redirect("onlineshoping:login_view")
    user = users.objects.filter(id=user_id).first()
    if user is None:
        request.session.flush()
        return redirect("onlineshoping:login_view")
    all_orders = orders.objects.filter(customer=user).select_related("product")
    return render(request, "onlineshoping/orders.html", {
        "value": all_orders,
        "username": user.firstname,
    })


def page_not_found(request, exception):
    return render(request, "onlineshoping/404.html", status=404)