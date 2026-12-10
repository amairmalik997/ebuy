from django import forms
from django.contrib import admin
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import orders, products, users


class UserAdminForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        strip=False,
    )

    class Meta:
        model = users
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._existing_password = self.instance.password if self.instance.pk else None
        self.fields["password"].required = self._existing_password is None
        if self._existing_password is not None:
            self.fields["password"].help_text = "Leave blank to keep the current password."

    def clean_password(self):
        password = self.cleaned_data.get("password", "")
        if not password:
            if self._existing_password is None:
                raise ValidationError("A password is required for a new customer.")
            return ""
        validate_password(password, self.instance)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data["password"]
        user.password = make_password(password) if password else self._existing_password
        if commit:
            user.save()
            self.save_m2m()
        return user


@admin.register(users)
class UserAdmin(admin.ModelAdmin):
    form = UserAdminForm
    list_display = ("firstname", "lastname", "mobile", "date")
    search_fields = ("firstname", "lastname", "mobile")


admin.site.register(products)
admin.site.register(orders)
