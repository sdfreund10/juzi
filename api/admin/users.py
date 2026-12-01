from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.forms import (
    AdminUserCreationForm,
    UserChangeForm,
)
from django.contrib.auth.models import User

from api.services.accounts import apply_login_email

USERNAME_FIELD = "username"
EMAIL_LABEL = "Email"
EMAIL_HELP = "Login email. Saved to both username and email."


class EmailUsernameCreationForm(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = (USERNAME_FIELD,)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[USERNAME_FIELD].label = EMAIL_LABEL
        self.fields[USERNAME_FIELD].help_text = EMAIL_HELP

    def clean_username(self):
        # Validate shape + normalize before uniqueness checks see the value.
        user = User()
        return apply_login_email(user, self.cleaned_data[USERNAME_FIELD])

    def save(self, commit=True):
        user = super().save(commit=False)
        apply_login_email(user, self.cleaned_data[USERNAME_FIELD])
        if commit:
            user.save()
            self.save_m2m()
        return user


class EmailUsernameChangeForm(UserChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[USERNAME_FIELD].label = EMAIL_LABEL
        self.fields[USERNAME_FIELD].help_text = EMAIL_HELP

    def clean_username(self):
        user = self.instance
        return apply_login_email(user, self.cleaned_data[USERNAME_FIELD])

    def save(self, commit=True):
        user = super().save(commit=False)
        apply_login_email(user, self.cleaned_data[USERNAME_FIELD])
        if commit:
            user.save()
            self.save_m2m()
        return user


class EmailUserAdmin(DjangoUserAdmin):
    form = EmailUsernameChangeForm
    add_form = EmailUsernameCreationForm
    list_display = (USERNAME_FIELD, "email", "is_staff", "is_active")
    search_fields = (USERNAME_FIELD, "email")
    ordering = (USERNAME_FIELD,)


admin.site.unregister(User)
admin.site.register(User, EmailUserAdmin)
admin.site.index_template = "admin/juzi_index.html"
