"""
Views module for the ecommerce app.

Contains class-based views for product listing/detail, checkout and
profile pages, as well as function-based views for cart operations.
Also contains DRF viewsets for API endpoints.
"""

from decimal import Decimal
import json
import os

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy, reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.http import require_POST, require_http_methods
from django.views.generic import (
    ListView,
    DetailView,
    FormView,
    TemplateView,
)

from rest_framework import viewsets, permissions
from rest_framework.response import Response

from .models import (
    Product,
    Category,
    Cart,
    CartItem,
    Wishlist,
    Order,
    OrderItem,
    Review,
)
from .forms import (
    CheckoutForm,
    RegisterForm,
    LoginForm,
    ContactForm,
    ProfileForm,
)
from .serializers import ProductSerializer, CartSerializer, OrderSerializer
from .utils import calculate_cart_total, send_order_email


# -------------------- HOME --------------------

class HomeView(ListView):
    model = Product
    template_name = "testapp/home.html"
    context_object_name = "products"
    paginate_by = 12

    def get_queryset(self):
        return Product.objects.filter(
            is_active=True
        ).select_related("category").prefetch_related("images", "tags")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["categories"] = Category.objects.all().prefetch_related("products")
        return ctx


# -------------------- CATEGORY --------------------

class CategoryProductListView(ListView):
    model = Product
    template_name = "testapp/category.html"
    context_object_name = "products"
    paginate_by = 12

    def get_queryset(self):
        self.category = get_object_or_404(Category, slug=self.kwargs.get("slug"))
        return Product.objects.filter(category=self.category, is_active=True)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["category"] = self.category
        return ctx


# -------------------- PRODUCT DETAIL --------------------

class ProductDetailView(DetailView):
    model = Product
    template_name = "testapp/product_detail.html"
    context_object_name = "product"


@login_required
def add_review(request, slug):
    if request.method != "POST":
        return redirect("testapp:product_detail", slug=slug)

    product = get_object_or_404(Product, slug=slug)
    rating = int(request.POST.get("rating", 0))
    comment = request.POST.get("comment", "").strip()

    if rating < 1 or rating > 5:
        messages.error(request, "Rating must be between 1 and 5")
        return redirect(product.get_absolute_url())

    Review.objects.create(
        product=product, user=request.user, rating=rating, comment=comment
    )
    messages.success(request, "Thanks — your review was submitted.")
    return redirect(product.get_absolute_url())


# -------------------- WISHLIST --------------------

@login_required
def toggle_wishlist_ajax(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    product_id = request.POST.get("product_id")
    if not product_id:
        return JsonResponse({"error": "product_id required"}, status=400)

    product = get_object_or_404(Product, pk=product_id)
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)

    if wishlist.products.filter(pk=product.pk).exists():
        wishlist.products.remove(product)
        action = "removed"
        in_wishlist = False
    else:
        wishlist.products.add(product)
        action = "added"
        in_wishlist = True

    return JsonResponse({
        "success": True,
        "action": action,
        "in_wishlist": in_wishlist,
        "count": wishlist.products.count(),
    })


def wishlist_count_api(request):
    if not request.user.is_authenticated:
        return JsonResponse({"count": 0})
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    return JsonResponse({"count": wishlist.products.count()})


# -------------------- CART --------------------

def _get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    if not request.session.session_key:
        request.session.create()

    cart, _ = Cart.objects.get_or_create(session_key=request.session.session_key)
    return cart


def cart_view(request):
    cart = _get_or_create_cart(request)
    return render(request, "testapp/cart.html", {"cart": cart})


def add_to_cart(request):
    product_id = request.POST.get("product_id")
    quantity = int(request.POST.get("quantity", 1))
    product = get_object_or_404(Product, pk=product_id)

    cart = _get_or_create_cart(request)
    cart.add_product(product, quantity=quantity)

    messages.success(request, "Added to cart")
    return redirect(product.get_absolute_url())


def update_cart(request):
    cart = _get_or_create_cart(request)

    for key, val in request.POST.items():
        if key.startswith("quantity_"):
            try:
                item_id = int(key.split("_")[1])
                qty = int(val)
                item = cart.items.get(pk=item_id)

                if qty <= 0:
                    item.delete()
                else:
                    item.quantity = qty
                    item.unit_price = item.product.price
                    item.save()

            except Exception:
                continue

    messages.success(request, "Cart updated")
    return redirect("testapp:cart")


def clear_cart(request):
    cart = _get_or_create_cart(request)
    cart.clear()
    messages.success(request, "Cart cleared")
    return redirect("testapp:home")


def add_to_cart_ajax(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    product_id = request.POST.get("product_id")
    quantity = int(request.POST.get("quantity", 1))

    product = get_object_or_404(Product, pk=product_id)
    cart = _get_or_create_cart(request)

    item = cart.add_product(product, quantity=quantity)
    return JsonResponse({
        "success": True,
        "item_id": item.id,
        "cart_total": str(cart.total),
        "cart_count": cart.items.count(),
    })


def remove_from_cart_ajax(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    item_id = request.POST.get("item_id")
    cart = _get_or_create_cart(request)

    try:
        item = cart.items.get(pk=item_id)
        item.delete()
    except CartItem.DoesNotExist:
        return JsonResponse({"error": "Item not found"}, status=404)

    return JsonResponse({
        "success": True,
        "cart_total": str(cart.total),
        "cart_count": cart.items.count(),
    })


# -------------------- CHECKOUT --------------------

class CheckoutView(FormView):
    template_name = "testapp/checkout.html"
    form_class = CheckoutForm
    success_url = reverse_lazy("testapp:home")

    def dispatch(self, request, *args, **kwargs):
        self.cart = _get_or_create_cart(request)

        if not self.cart.items.exists():
            messages.warning(request, "Your cart is empty")
            return redirect("testapp:cart")

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        with transaction.atomic():
            user = self.request.user if self.request.user.is_authenticated else None

            order = Order.objects.create(
                user=user,
                first_name=form.cleaned_data["first_name"],
                last_name=form.cleaned_data.get("last_name", ""),
                email=form.cleaned_data["email"],
                phone=form.cleaned_data["phone"],
                address_line1=form.cleaned_data["address_line1"],
                address_line2=form.cleaned_data.get("address_line2", ""),
                city=form.cleaned_data["city"],
                postal_code=form.cleaned_data["postal_code"],
                country=form.cleaned_data.get("country", ""),
                payment_method=form.cleaned_data.get("payment_method", "stripe"),
            )

            for item in self.cart.items.all():
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                )

            order.calculate_total()
            order.save()

            self.cart.clear()

            try:
                send_order_email(order)
            except Exception:
                pass

        messages.success(self.request, "Order placed successfully")
        return redirect("testapp:order_confirmation", pk=order.pk)


def order_confirmation(request, pk):
    order = get_object_or_404(Order, pk=pk)
    return render(request, "testapp/order_confirmation.html", {"order": order})


# -------------------- SEARCH --------------------

class SearchView(ListView):
    model = Product
    template_name = "testapp/search.html"
    context_object_name = "products"
    paginate_by = 12

    def get_queryset(self):
        q = self.request.GET.get("q", "")
        qs = Product.objects.filter(is_active=True)

        if q:
            qs = qs.filter(name__icontains=q) | qs.filter(description__icontains=q)

        minp = self.request.GET.get("min_price")
        maxp = self.request.GET.get("max_price")

        if minp:
            qs = qs.filter(price__gte=Decimal(minp))
        if maxp:
            qs = qs.filter(price__lte=Decimal(maxp))

        return qs.distinct()


# -------------------- REGISTER / LOGIN --------------------

class RegisterView(FormView):
    template_name = "testapp/register.html"
    form_class = RegisterForm
    success_url = reverse_lazy("testapp:register")

    def form_valid(self, form):
        user = form.save()

        messages.success(self.request, "Registration successful. Please sign in.")
        return redirect(reverse("testapp:login") + "?registered=1")


class LoginView(FormView):
    template_name = "testapp/login.html"
    form_class = LoginForm
    success_url = reverse_lazy("testapp:home")

    def form_valid(self, form):
        user = authenticate(
            self.request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
        )

        if not user:
            form.add_error(None, "Invalid credentials")
            return self.form_invalid(form)

        login(self.request, user)

        if not form.cleaned_data.get("remember_me"):
            self.request.session.set_expiry(0)

        redirect_to = self.request.GET.get("next") or self.request.POST.get("next")
        if redirect_to:
            return redirect(redirect_to)

        messages.success(self.request, "Logged in")
        return super().form_valid(form)


def logout_view(request):
    logout(request)
    messages.info(request, "Logged out")
    return redirect("testapp:home")


# -------------------- SIMPLE PAGES --------------------

class AboutView(TemplateView):
    template_name = "testapp/about.html"


class TermsView(TemplateView):
    template_name = "testapp/terms.html"


class PrivacyView(TemplateView):
    template_name = "testapp/privacy.html"


class ProductsView(ListView):
    model = Product
    template_name = "testapp/products.html"
    context_object_name = "products"
    paginate_by = 20


class WishlistView(LoginRequiredMixin, TemplateView):
    template_name = "testapp/wishlist.html"


# -------------------- CONTACT --------------------

class ContactView(FormView):
    template_name = "testapp/contact.html"
    form_class = ContactForm
    success_url = reverse_lazy("testapp:contact")

    def form_valid(self, form):
        send_mail(
            f"Contact form: {form.cleaned_data['subject']}",
            form.cleaned_data["message"],
            form.cleaned_data["email"],
            ["webmaster@localhost"],
            fail_silently=True,
        )
        messages.success(self.request, "Message sent. We'll get back to you soon.")
        return super().form_valid(form)


# -------------------- PROFILE --------------------

class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = "testapp/profile.html"


@method_decorator(login_required, name="dispatch")
class ProfileEditView(FormView):
    template_name = "testapp/profile_edit.html"
    form_class = ProfileForm
    success_url = reverse_lazy("testapp:profile")

    def get_initial(self):
        user = self.request.user
        profile = getattr(user, "profile", None)

        initial = {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
        }

        if profile:
            initial.update({
                "phone": profile.phone,
                "address": profile.address,
                "city": profile.city,
                "postal_code": profile.postal_code,
            })

        return initial

    def form_valid(self, form):
        user = self.request.user

        user.first_name = form.cleaned_data["first_name"]
        user.last_name = form.cleaned_data["last_name"]
        user.email = form.cleaned_data["email"]
        user.save()

        profile = getattr(user, "profile", None)
        if not profile:
            from .models import UserProfile
            profile = UserProfile.objects.create(user=user)

        profile.phone = form.cleaned_data["phone"]
        profile.address = form.cleaned_data["address"]
        profile.city = form.cleaned_data["city"]
        profile.postal_code = form.cleaned_data["postal_code"]
        profile.save()

        messages.success(self.request, "Profile updated")
        return super().form_valid(form)


# -------------------- SUBSCRIBE --------------------

@require_POST
def subscribe(request):
    email = request.POST.get("email")

    if not email:
        return JsonResponse({"success": False, "error": "Email required"}, status=400)

    from django.conf import settings

    try:
        send_mail(
            "Thanks for subscribing to MyStore",
            "You have successfully subscribed to MyStore updates.",
            getattr(settings, "DEFAULT_FROM_EMAIL", None),
            [email],
            fail_silently=True,
        )
    except Exception:
        return JsonResponse({"success": False, "error": "Failed to send"}, status=500)

    return JsonResponse({"success": True})


# -------------------- PRODUCT IMAGE UPLOAD --------------------

def upload_product_image(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Method not allowed"}, status=405)

    if not request.user.is_authenticated:
        return JsonResponse({"success": False, "error": "Authentication required"}, status=403)

    try:
        product_id = request.POST.get("product_id")
        if not product_id:
            return JsonResponse({"success": False, "error": "product_id required"}, status=400)

        try:
            product = Product.objects.get(pk=product_id)
        except Product.DoesNotExist:
            return JsonResponse({"success": False, "error": "Product not found"}, status=404)

        image = request.FILES.get("image")
        if not image:
            return JsonResponse({"success": False, "error": "Image file required"}, status=400)

        if not image.content_type.startswith("image/"):
            return JsonResponse({"success": False, "error": "File must be an image"}, status=400)

        if image.size > 5 * 1024 * 1024:
            return JsonResponse({"success": False, "error": "Image too large (max 5MB)"}, status=400)

        from .models import ProductImage

        replace = request.POST.get("replace") == "1"

        if replace:
            for ex in product.images.all():
                try:
                    if ex.image:
                        ex.image.delete(save=False)
                except Exception:
                    pass
                ex.delete()

            try:
                if product.main_image:
                    product.main_image.delete(save=False)
            except Exception:
                pass

            product.main_image = None
            product.save()

        pi = ProductImage.objects.create(
            product=product,
            image=image,
            alt_text=f"Product image for {product.name}",
        )

        product.main_image = pi.image
        product.save()

        url = pi.image.url if pi.image else ""
        if not url:
            return JsonResponse({"success": False, "error": "Failed to get image URL"}, status=500)

        return JsonResponse({"success": True, "image_url": url})

    except ValidationError as e:
        return JsonResponse({"success": False, "error": str(e)}, status=400)

    except Exception as e:
        return JsonResponse({"success": False, "error": f"Server error: {e}"}, status=500)


# -------------------- API VIEWSETS --------------------

class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.filter(is_active=True).prefetch_related("images", "tags")
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]


class CartViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request):
        cart = _get_or_create_cart(request)
        serializer = CartSerializer(cart)
        return Response(serializer.data)


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all().select_related("user")
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
