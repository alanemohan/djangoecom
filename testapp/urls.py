from django.urls import path, include
from rest_framework import routers

from . import views

app_name = "testapp"

router = routers.DefaultRouter()

# Register API endpoints
router.register("products", views.ProductViewSet, basename="api-products")
router.register("cart", views.CartViewSet, basename="api-cart")
router.register("orders", views.OrderViewSet, basename="api-orders")

urlpatterns = [
    # Frontend pages
    path("", views.HomeView.as_view(), name="home"),
    path("category/<slug:slug>/", views.CategoryProductListView.as_view(), name="category_detail"),
    path("product/upload-image/", views.upload_product_image, name="product_upload_image"),
    path("product/<slug:slug>/", views.ProductDetailView.as_view(), name="product_detail"),
    path("product/<slug:slug>/review/", views.add_review, name="product_add_review"),

    # Cart
    path("cart/", views.cart_view, name="cart"),
    path("cart/add/", views.add_to_cart, name="cart_add"),
    path("cart/update/", views.update_cart, name="cart_update"),
    path("cart/clear/", views.clear_cart, name="cart_clear"),
    path("cart/add-ajax/", views.add_to_cart_ajax, name="cart_add_ajax"),
    path("cart/remove-ajax/", views.remove_from_cart_ajax, name="cart_remove_ajax"),

    path("checkout/", views.CheckoutView.as_view(), name="checkout"),
    path("order/confirmation/<int:pk>/", views.order_confirmation, name="order_confirmation"),

    # Search
    path("search/", views.SearchView.as_view(), name="search"),

    # Auth / profile
    path("accounts/register/", views.RegisterView.as_view(), name="register"),
    path("accounts/login/", views.LoginView.as_view(), name="login"),
    path("accounts/logout/", views.logout_view, name="logout"),
    path("accounts/profile/", views.ProfileView.as_view(), name="profile"),
    path("accounts/profile/edit/", views.ProfileEditView.as_view(), name="profile_edit"),

    # Subscription
    path("subscribe/", views.subscribe, name="subscribe"),

    # Pages
    path("about/", views.AboutView.as_view(), name="about"),
    path("contact/", views.ContactView.as_view(), name="contact"),
    path("terms/", views.TermsView.as_view(), name="terms"),
    path("privacy/", views.PrivacyView.as_view(), name="privacy"),
    path("products/", views.ProductsView.as_view(), name="products"),

    # Wishlist
    path("wishlist/", views.WishlistView.as_view(), name="wishlist"),
    path("wishlist/toggle/", views.toggle_wishlist_ajax, name="wishlist_toggle_ajax"),
    path("wishlist/count/", views.wishlist_count_api, name="wishlist_count_api"),

    # API
    path("api/", include(router.urls)),
]
