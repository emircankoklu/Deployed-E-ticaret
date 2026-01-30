from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta

from .models import Review, ReviewImage, ReviewReply, ReviewReport
from .forms import ReviewForm, ReviewReplyForm, ReviewReportForm
from orders.models import OrderItem
from products.models import Product


@login_required
def review_create(request, order_item_id):
    """Sipariş edilen ürün için yorum oluştur"""
    order_item = get_object_or_404(
        OrderItem, 
        id=order_item_id, 
        order__user=request.user,
        status='delivered'
    )
    
    # Zaten yorum yapılmış mı kontrol et
    if Review.objects.filter(user=request.user, order_item=order_item).exists():
        messages.warning(request, 'Bu ürün için zaten yorum yapmışsınız.')
        return redirect('orders:order_detail', order_id=order_item.order.id)
    
    if request.method == 'POST':
        form = ReviewForm(request.POST, request.FILES)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.product = order_item.product
            review.order_item = order_item
            review.save()
            
            # Resimleri kaydet
            images = request.FILES.getlist('images')
            for image in images[:5]:  # Maksimum 5 resim
                ReviewImage.objects.create(review=review, image=image)
            
            # Ürün rating'ini güncelle
            order_item.product.update_rating()
            
            messages.success(request, 'Yorumunuz başarıyla eklendi.')
            return redirect('orders:order_detail', order_id=order_item.order.id)
    else:
        form = ReviewForm()
    
    context = {
        'form': form,
        'order_item': order_item,
    }
    return render(request, 'reviews/review_form.html', context)


@login_required
def review_edit(request, review_id):
    """Yorumu düzenle (3 gün içinde)"""
    review = get_object_or_404(Review, id=review_id, user=request.user)
    
    # Düzenleme süresi kontrolü (3 gün)
    if not review.can_edit():
        messages.error(request, 'Yorum düzenleme süresi dolmuş.')
        return redirect('products:product_detail', slug=review.product.slug)
    
    if request.method == 'POST':
        form = ReviewForm(request.POST, request.FILES, instance=review)
        if form.is_valid():
            review = form.save(commit=False)
            review.is_edited = True
            review.save()
            
            # Yeni resimler ekle
            images = request.FILES.getlist('images')
            current_count = review.images.count()
            for image in images[:5-current_count]:
                ReviewImage.objects.create(review=review, image=image)
            
            # Ürün rating'ini güncelle
            review.product.update_rating()
            
            messages.success(request, 'Yorumunuz güncellendi.')
            return redirect('products:product_detail', slug=review.product.slug)
    else:
        form = ReviewForm(instance=review)
    
    context = {
        'form': form,
        'review': review,
        'is_edit': True,
    }
    return render(request, 'reviews/review_form.html', context)


@login_required
def review_delete(request, review_id):
    """Yorumu sil"""
    review = get_object_or_404(Review, id=review_id, user=request.user)
    product = review.product
    
    if request.method == 'POST':
        review.delete()
        product.update_rating()
        messages.success(request, 'Yorumunuz silindi.')
        return redirect('products:product_detail', slug=product.slug)
    
    return render(request, 'reviews/review_confirm_delete.html', {'review': review})


@login_required
def review_reply(request, review_id):
    """Satıcı olarak yoruma cevap ver"""
    review = get_object_or_404(Review, id=review_id)
    
    # Sadece ürün sahibi satıcı cevap verebilir
    if not hasattr(request.user, 'store') or review.product.store != request.user.store:
        messages.error(request, 'Bu yoruma cevap verme yetkiniz yok.')
        return redirect('products:product_detail', slug=review.product.slug)
    
    # Zaten cevap verilmiş mi kontrol et
    if hasattr(review, 'reply'):
        messages.warning(request, 'Bu yoruma zaten cevap verilmiş.')
        return redirect('products:product_detail', slug=review.product.slug)
    
    if request.method == 'POST':
        form = ReviewReplyForm(request.POST)
        if form.is_valid():
            reply = form.save(commit=False)
            reply.review = review
            reply.seller = request.user
            reply.save()
            
            messages.success(request, 'Cevabınız eklendi.')
            return redirect('products:product_detail', slug=review.product.slug)
    else:
        form = ReviewReplyForm()
    
    context = {
        'form': form,
        'review': review,
    }
    return render(request, 'reviews/review_reply_form.html', context)


@login_required
def review_report(request, review_id):
    """Yorumu şikayet et"""
    review = get_object_or_404(Review, id=review_id)
    
    # Kendi yorumunu şikayet edemez
    if review.user == request.user:
        messages.error(request, 'Kendi yorumunuzu şikayet edemezsiniz.')
        return redirect('products:product_detail', slug=review.product.slug)
    
    # Daha önce şikayet edilmiş mi
    if ReviewReport.objects.filter(review=review, reported_by=request.user).exists():
        messages.warning(request, 'Bu yorumu zaten şikayet ettiniz.')
        return redirect('products:product_detail', slug=review.product.slug)
    
    if request.method == 'POST':
        form = ReviewReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.review = review
            report.reported_by = request.user
            report.save()
            
            messages.success(request, 'Şikayetiniz alındı, incelenecektir.')
            return redirect('products:product_detail', slug=review.product.slug)
    else:
        form = ReviewReportForm()
    
    context = {
        'form': form,
        'review': review,
    }
    return render(request, 'reviews/review_report_form.html', context)


@login_required
def review_image_delete(request, image_id):
    """Yorum resmini sil (AJAX)"""
    image = get_object_or_404(ReviewImage, id=image_id, review__user=request.user)
    
    if request.method == 'POST':
        image.delete()
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})
