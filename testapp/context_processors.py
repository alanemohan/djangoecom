from .views import _get_or_create_cart


def global_counts(request):
    """
    Provide cart_count and wishlist_count to all templates.

    cart_count: number of items in the current user's cart (user or session)
    wishlist_count: number of products in user's wishlist (0 for anonymous)
    """

    cart_count = 0
    wishlist_count = 0

    # ----- CART COUNT -----
    try:
        # Only create/retrieve cart if:
        # 1. The user is authenticated, OR
        # 2. The session already has a cart (session_key exists)
        if request.user.is_authenticated or request.session.session_key:
            cart = _get_or_create_cart(request)
            cart_count = cart.items.count()
    except Exception:
        cart_count = 0

    # ----- WISHLIST COUNT -----
    try:
        if request.user.is_authenticated:
            wishlist = getattr(request.user, "wishlist", None)
            if wishlist:
                wishlist_count = wishlist.products.count()
    except Exception:
        wishlist_count = 0

    return {
        "cart_count": cart_count,
        "wishlist_count": wishlist_count,
    }
