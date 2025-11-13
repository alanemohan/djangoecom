from django.contrib import admin
from .models import (
    Category,
    Tag,
    Product,
    ProductImage,
    Review,
    Cart,
    CartItem,
    Wishlist,
    Order,
    OrderItem,
    UserProfile,
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "is_active", "created_at")
    list_filter = ("is_active", "category")
    search_fields = ("name", "sku", "description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline]


class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent")
    prepopulated_fields = {"slug": ("name",)}


class TagAdmin(admin.ModelAdmin):
    list_display = ("name",)
    prepopulated_fields = {"slug": ("name",)}


class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "created_at")
    search_fields = ("product__name", "user__username", "comment")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    readonly_fields = ("product", "quantity", "unit_price")
    extra = 0


class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "payment_method", "total", "created_at")
    list_filter = ("status", "payment_method", "created_at")
    inlines = [OrderItemInline]
    readonly_fields = ("total",)


class WishlistAdmin(admin.ModelAdmin):
    list_display = ("user",)
    filter_horizontal = ("products",)


class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "city")


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0


class CartAdmin(admin.ModelAdmin):
    list_display = ("cart_name", "user", "session_key", "updated_at")
    inlines = [CartItemInline]

    def cart_name(self, obj):
        return str(obj)
    cart_name.short_description = "Cart"


# Register models
admin.site.register(Category, CategoryAdmin)
admin.site.register(Tag, TagAdmin)
admin.site.register(Product, ProductAdmin)
admin.site.register(Review, ReviewAdmin)
admin.site.register(Order, OrderAdmin)
admin.site.register(OrderItem)  # 🔥 FIXED: Missing registration
admin.site.register(Wishlist, WishlistAdmin)
admin.site.register(UserProfile, UserProfileAdmin)
admin.site.register(Cart, CartAdmin)
admin.site.register(CartItem)  