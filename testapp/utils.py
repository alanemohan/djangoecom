from decimal import Decimal
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

from .models import Cart, Order


def calculate_cart_total(cart: Cart) -> Decimal:
    """Return the total for a cart as a Decimal."""
    return cart.total


def send_order_email(order: Order):
    """Send a simple order confirmation email to the customer and site admin."""
    
    subject = f"Order confirmation - #{order.pk}"
    
    message = render_to_string(
        "testapp/emails/order_confirmation.txt",
        {"order": order}
    )

    from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@example.com")

    send_mail(
        subject,
        message,
        from_email,
        [order.email],
        fail_silently=False,
        bcc=["webmaster@localhost"]  # BCC admin as your comment states
    )
