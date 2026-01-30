from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST

from .models import Conversation, Message
from accounts.models import Notification


@login_required
def conversation_list(request):
    """List user conversations"""
    if request.user.is_seller:
        conversations = Conversation.objects.filter(seller=request.user)
    else:
        conversations = Conversation.objects.filter(buyer=request.user)
    
    return render(request, 'messaging/list.html', {'conversations': conversations})


@login_required
def my_reports(request):
    """List user's product reports and admin decisions"""
    from products.models import ProductReport
    
    reports = ProductReport.objects.filter(reporter=request.user).select_related('product', 'reviewed_by').order_by('-created_at')
    
    return render(request, 'messaging/my_reports.html', {'reports': reports})


@login_required
def conversation_detail(request, pk):
    """View conversation messages"""
    conversation = get_object_or_404(Conversation, pk=pk)
    
    # Check permission
    if request.user not in [conversation.buyer, conversation.seller]:
        messages.error(request, 'Bu konuşmaya erişim yetkiniz yok.')
        return redirect('messaging:list')
    
    # Mark messages as read
    conversation.messages.exclude(sender=request.user).filter(is_read=False).update(is_read=True)
    
    return render(request, 'messaging/detail.html', {'conversation': conversation})


@login_required
@require_POST
def send_message(request, pk):
    """Send message in conversation"""
    conversation = get_object_or_404(Conversation, pk=pk)
    
    # Check permission
    if request.user not in [conversation.buyer, conversation.seller]:
        messages.error(request, 'Bu konuşmaya mesaj gönderemezsiniz.')
        return redirect('messaging:list')
    
    content = request.POST.get('content', '').strip()
    if not content:
        messages.error(request, 'Mesaj boş olamaz.')
        return redirect('messaging:detail', pk=pk)
    
    # Create message
    message = Message.objects.create(
        conversation=conversation,
        sender=request.user,
        content=content
    )
    
    # Check for aggressive content
    message.check_aggressive_content()
    
    # Notify recipient
    recipient = conversation.seller if request.user == conversation.buyer else conversation.buyer
    Notification.objects.create(
        user=recipient,
        notification_type=Notification.Type.MESSAGE,
        title='Yeni Mesaj',
        message=f'{request.user.username} size mesaj gönderdi.',
        link=f'/mesajlar/{conversation.id}/'
    )
    
    return redirect('messaging:detail', pk=pk)
