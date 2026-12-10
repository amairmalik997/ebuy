from django.urls import path
from . import views


app_name = "onlineshoping"

urlpatterns = [
    path("", views.pro, name="home"),
    path("onlineshoping/", views.onlineshoping),
    path("pro/", views.pro, name="index"),
    path("get/", views.get),
    path("form/", views.form, name="register"),
    path("login_view/", views.login_view, name="login_view"),
    path("logout/", views.logout, name="logout"),
    path("ordersummary/", views.ordersummary, name="ordersummary"),
    path("confirmorder/", views.confirmorder, name="confirmorder"),
    path("orders/", views.order_list, name="orders"),
]