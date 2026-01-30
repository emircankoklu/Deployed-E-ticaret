from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import User, SellerApplication, Notification
from .forms import UserRegistrationForm, UserLoginForm, ProfileForm, SellerApplicationForm


def login_view(request):
    """User login"""
    if request.user.is_authenticated:
        return redirect('core:home')
    
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.is_banned:
                messages.error(request, f'Hesabınız yasaklanmış. Sebep: {user.ban_reason}')
                return redirect('accounts:login')
            
            login(request, user)
            
            # Update IP
            user.last_ip = get_client_ip(request)
            user.save()
            
            next_url = request.GET.get('next', 'core:home')
            messages.success(request, f'Hoş geldiniz, {user.username}!')
            return redirect(next_url)
    else:
        form = UserLoginForm()
    
    return render(request, 'accounts/login.html', {'form': form})


def register_view(request):
    """User registration"""
    if request.user.is_authenticated:
        return redirect('core:home')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.registration_ip = get_client_ip(request)
            user.save()
            
            # Check for suspicious multiple accounts from same IP
            check_suspicious_registration(user)
            
            login(request, user)
            messages.success(request, 'Hesabınız oluşturuldu!')
            return redirect('core:home')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'accounts/register.html', {'form': form})


def logout_view(request):
    """User logout"""
    logout(request)
    messages.info(request, 'Çıkış yaptınız.')
    return redirect('core:home')


@login_required
def profile_view(request):
    """View user profile"""
    user = request.user

    # Get order summary
    from orders.models import Order
    orders = Order.objects.filter(buyer=user)
    total_spent = sum(o.total for o in orders.filter(status__in=['paid', 'completed', 'delivered']))

    context = {
        'profile_user': user,
        'order_count': orders.count(),
        'total_spent': total_spent,
    }

    # Eğer sipariş yoksa uygun bir mesaj ekle
    if not orders.exists():
        context['no_orders_message'] = 'Henüz bir siparişiniz bulunmamaktadır.'

    return render(request, 'accounts/profile.html', context)


@login_required
def profile_edit_view(request):
    """Edit user profile"""
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profil güncellendi.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)
    
    return render(request, 'accounts/profile_edit.html', {'form': form})


@login_required
def seller_application_view(request):
    """Apply to become a seller"""
    # Check if already a seller
    if request.user.is_seller:
        messages.info(request, 'Zaten bir satıcısınız.')
        return redirect('stores:profile')
    
    # Check for pending application
    pending = SellerApplication.objects.filter(
        user=request.user,
        status=SellerApplication.Status.PENDING
    ).exists()
    
    if pending:
        messages.info(request, 'Bekleyen bir başvurunuz var.')
        return redirect('accounts:profile')
    
    if request.method == 'POST':
        form = SellerApplicationForm(request.POST)
        if form.is_valid():
            application = form.save(commit=False)
            application.user = request.user
            application.save()
            
            # Notify admins
            admins = User.objects.filter(role=User.Role.ADMIN)
            for admin in admins:
                Notification.objects.create(
                    user=admin,
                    notification_type=Notification.Type.INFO,
                    title='Yeni Satıcı Başvurusu',
                    message=f'{request.user.username} satıcı olmak için başvurdu.',
                    link='/yonetim/basvurular/'
                )
            
            messages.success(request, 'Başvurunuz alındı. En kısa sürede incelenecektir.')
            return redirect('accounts:profile')
    else:
        form = SellerApplicationForm()
    
    return render(request, 'accounts/seller_application.html', {'form': form})


@login_required
def notifications_view(request):
    """View all notifications"""
    notifications = Notification.objects.filter(user=request.user)
    
    # Mark all as read
    if request.GET.get('mark_all_read'):
        notifications.filter(is_read=False).update(is_read=True)
        return redirect('accounts:notifications')
    
    return render(request, 'accounts/notifications.html', {'notifications': notifications})


@login_required
@require_POST
def mark_notification_read(request, pk):
    """Mark single notification as read"""
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    notification.is_read = True
    notification.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    return redirect(notification.link or 'accounts:notifications')


# Helper functions
def get_client_ip(request):
    """Get client IP address"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def check_suspicious_registration(user):
    """Check for multiple accounts from same IP"""
    if not user.registration_ip:
        return
    
    same_ip_count = User.objects.filter(
        registration_ip=user.registration_ip
    ).exclude(pk=user.pk).count()
    
    if same_ip_count >= 3:
        # Flag as risky
        user.is_risky = True
        user.risk_reason = f'Aynı IP\'den çok fazla hesap açılmış ({same_ip_count + 1} hesap)'
        user.save()
        
        # Notify admins
        admins = User.objects.filter(role=User.Role.ADMIN)
        for admin in admins:
            Notification.objects.create(
                user=admin,
                notification_type=Notification.Type.WARNING,
                title='Şüpheli Kayıt Tespit Edildi',
                message=f'{user.username} şüpheli kayıt davranışı gösteriyor.',
                link='/yonetim/riskli-kullanicilar/'
            )
