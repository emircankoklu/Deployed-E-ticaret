from django.conf import settings


def cart_context(request):
    """Add cart info to all templates"""
    cart = request.session.get(settings.CART_SESSION_ID, {})
    cart_count = sum(item.get('quantity', 0) for item in cart.values())
    
    return {
        'cart_count': cart_count,
    }
