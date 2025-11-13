from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Order


User = get_user_model()


# ----------------------------
# Register Form
# ----------------------------
class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email


# ----------------------------
# Login Form
# ----------------------------
class LoginForm(forms.Form):
    username = forms.CharField()
    password = forms.CharField(widget=forms.PasswordInput)
    remember_me = forms.BooleanField(required=False, initial=False)


# ----------------------------
# Checkout Form
# ----------------------------
class CheckoutForm(forms.Form):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField()
    phone = forms.CharField(max_length=32)
    address_line1 = forms.CharField(max_length=255)
    address_line2 = forms.CharField(max_length=255, required=False)
    city = forms.CharField(max_length=120)
    postal_code = forms.CharField(max_length=20)
    country = forms.CharField(max_length=120, required=False)
    payment_method = forms.ChoiceField(choices=Order.PAYMENT_CHOICES)

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "")
        if not all(c.isdigit() or c in "+ -()" for c in phone):
            raise forms.ValidationError("Enter a valid phone number")
        return phone


# ----------------------------
# Contact Form
# ----------------------------
class ContactForm(forms.Form):
    name = forms.CharField(max_length=150)
    email = forms.EmailField()
    subject = forms.CharField(max_length=200)
    message = forms.CharField(widget=forms.Textarea)


# ----------------------------
# Profile Edit Form
# ----------------------------
class ProfileForm(forms.Form):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField()
    phone = forms.CharField(max_length=30, required=False)
    address = forms.CharField(widget=forms.Textarea, required=False)
    city = forms.CharField(max_length=120, required=False)
    postal_code = forms.CharField(max_length=20, required=False)
