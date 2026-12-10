from django.test import TestCase, override_settings
from django.urls import reverse
from django.contrib.auth.hashers import check_password, make_password
from .admin import UserAdminForm
from .models import orders, products, users


class OrderFlowTests(TestCase):
    def setUp(self):
        self.user = users.objects.create(
            firstname="Test",
            lastname="Buyer",
            mobile="1234567890",
            password=make_password("test-password"),
            date="2000-01-01",
            address="Test address",
        )
        self.product = products.objects.create(
            productname="Test product",
            price=10,
            category="Test",
            quantity=1,
        )

    def test_orders_redirects_anonymous_user_to_login(self):
        response = self.client.get(reverse("onlineshoping:orders"))

        self.assertRedirects(response, reverse("onlineshoping:login_view"))

    def test_root_displays_the_product_catalog(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test product")

    def test_orders_page_uses_the_logged_in_users_context(self):
        orders.objects.create(
            customer=self.user,
            product=self.product,
            day="2026-01-01T00:00:00+00:00",
        )
        session = self.client.session
        session["user_id"] = self.user.id
        session.save()

        response = self.client.get(reverse("onlineshoping:orders"))

        self.assertContains(response, "Your orders")
        self.assertContains(response, "Test product")
        self.assertContains(response, "Hi, Test")

    def test_login_and_name_demo_pages_render(self):
        self.assertEqual(
            self.client.get(reverse("onlineshoping:login_view")).status_code,
            200,
        )

        response = self.client.post(
            reverse("onlineshoping:login_view"),
            {"mobile": "invalid", "password": "anything"},
        )
        self.assertContains(response, "Invalid mobile number or password.")

        response = self.client.post("/get/", {"your_name": "A & B"})
        self.assertContains(response, "Hello, A &amp; B.")

    def test_logout_requires_post_and_clears_the_session(self):
        session = self.client.session
        session["user_id"] = self.user.id
        session.save()

        self.assertEqual(
            self.client.get(reverse("onlineshoping:logout")).status_code,
            405,
        )
        response = self.client.post(reverse("onlineshoping:logout"))

        self.assertRedirects(response, reverse("onlineshoping:login_view"))
        self.assertNotIn("user_id", self.client.session)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_custom_404_page_is_returned(self):
        response = self.client.get("/missing-page/")

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Page not found", status_code=404)

    def test_confirmation_redirects_anonymous_user_to_login(self):
        response = self.client.post(
            reverse("onlineshoping:confirmorder"),
            {"product_id": self.product.id},
        )

        self.assertRedirects(response, reverse("onlineshoping:login_view"))
        self.assertEqual(orders.objects.count(), 0)

    def test_confirmation_consumes_stock_and_refresh_does_not_repeat_order(self):
        session = self.client.session
        session["user_id"] = self.user.id
        session.save()

        response = self.client.post(
            reverse("onlineshoping:confirmorder"),
            {"product_id": self.product.id},
        )

        self.assertRedirects(
            response,
            reverse("onlineshoping:confirmorder"),
            fetch_redirect_response=False,
        )
        confirmation = self.client.get(reverse("onlineshoping:confirmorder"))
        self.assertContains(confirmation, "Order Confirmed!")
        self.assertEqual(orders.objects.count(), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 0)

        refreshed = self.client.get(reverse("onlineshoping:confirmorder"))
        self.assertRedirects(refreshed, reverse("onlineshoping:index"))
        self.assertEqual(orders.objects.count(), 1)

    def test_out_of_stock_product_cannot_be_ordered(self):
        self.product.quantity = 0
        self.product.save()
        session = self.client.session
        session["user_id"] = self.user.id
        session.save()

        response = self.client.post(
            reverse("onlineshoping:confirmorder"),
            {"product_id": self.product.id},
        )

        self.assertContains(response, "This product is out of stock.")
        self.assertEqual(orders.objects.count(), 0)

    def test_registration_rejects_invalid_and_duplicate_mobile_numbers(self):
        registration_data = {
            "f_name": "Another",
            "l_name": "Buyer",
            "mobile": "not-a-number",
            "password": "test-password",
            "date": "2000-01-01",
            "address": "Another address",
        }
        response = self.client.post(reverse("onlineshoping:register"), registration_data)
        self.assertContains(response, "Enter a valid mobile number.")
        self.assertEqual(users.objects.count(), 1)

        registration_data["mobile"] = str(self.user.mobile)
        response = self.client.post(reverse("onlineshoping:register"), registration_data)
        self.assertContains(response, "That mobile number is already registered.")
        self.assertEqual(users.objects.count(), 1)

    def test_registration_preserves_leading_zeroes_in_mobile_number(self):
        response = self.client.post(
            reverse("onlineshoping:register"),
            {
                "f_name": "New",
                "l_name": "Buyer",
                "mobile": "0123456789",
                "password": "sEcur3!value-9128",
                "date": "2000-01-01",
                "address": "New address",
            },
        )

        self.assertRedirects(response, reverse("onlineshoping:login_view"))
        self.assertTrue(users.objects.filter(mobile="0123456789").exists())

    def test_admin_form_hashes_new_password_and_keeps_existing_password(self):
        form = UserAdminForm(data={
            "firstname": "Admin",
            "lastname": "Created",
            "mobile": "0987654321",
            "date": "2000-01-01",
            "address": "Admin address",
            "password": "unrelated-Strong-Password-928!",
        })
        self.assertTrue(form.is_valid(), form.errors)
        admin_user = form.save()
        self.assertTrue(
            check_password("unrelated-Strong-Password-928!", admin_user.password)
        )

        edit_form = UserAdminForm(
            data={
                "firstname": self.user.firstname,
                "lastname": self.user.lastname,
                "mobile": self.user.mobile,
                "date": "2000-01-01",
                "address": self.user.address,
                "password": "",
            },
            instance=self.user,
        )
        self.assertTrue(edit_form.is_valid(), edit_form.errors)
        updated_user = edit_form.save()
        self.assertTrue(check_password("test-password", updated_user.password))
