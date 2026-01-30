from django import forms
from .models import Review, ReviewReply, ReviewReport


class MultipleFileInput(forms.ClearableFileInput):
    """Multiple dosya yükleme widget'ı"""
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    """Multiple dosya alanı"""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)
    
    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = [single_file_clean(data, initial)]
        return result


class ReviewForm(forms.ModelForm):
    """Ürün yorumu formu"""
    
    class Meta:
        model = Review
        fields = ['rating', 'title', 'comment']
        widgets = {
            'rating': forms.RadioSelect(choices=[(i, f'{i} Yıldız') for i in range(1, 6)]),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Yorum başlığı',
            }),
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Ürün hakkındaki düşüncelerinizi yazın...',
                'rows': 5,
            }),
        }
        labels = {
            'rating': 'Puan',
            'title': 'Başlık',
            'comment': 'Yorum',
        }
    
    def clean_rating(self):
        rating = self.cleaned_data.get('rating')
        if rating < 1 or rating > 5:
            raise forms.ValidationError('Puan 1-5 arasında olmalıdır.')
        return rating


class ReviewReplyForm(forms.ModelForm):
    """Satıcı yoruma cevap formu"""
    
    class Meta:
        model = ReviewReply
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Müşteriye cevabınızı yazın...',
                'rows': 4,
            }),
        }
        labels = {
            'content': 'Cevabınız',
        }
    
    def clean_content(self):
        content = self.cleaned_data.get('content')
        if len(content) < 10:
            raise forms.ValidationError('Cevap en az 10 karakter olmalıdır.')
        return content


class ReviewReportForm(forms.ModelForm):
    """Yorum şikayet formu"""
    
    class Meta:
        model = ReviewReport
        fields = ['reason', 'description']
        widgets = {
            'reason': forms.Select(attrs={
                'class': 'form-select',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Şikayet nedeninizi detaylı açıklayın...',
                'rows': 4,
            }),
        }
        labels = {
            'reason': 'Şikayet Nedeni',
            'description': 'Açıklama',
        }
