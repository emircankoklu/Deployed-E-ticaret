from django import forms
from .models import Message


class MessageForm(forms.ModelForm):
    """Mesaj gönderme formu"""
    
    class Meta:
        model = Message
        fields = ['content', 'image']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Mesajınızı yazın...',
                'rows': 3,
            }),
            'image': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
            }),
        }
        labels = {
            'content': 'Mesaj',
            'image': 'Resim (Opsiyonel)',
        }
    
    def clean_content(self):
        content = self.cleaned_data.get('content')
        
        if not content or len(content.strip()) == 0:
            raise forms.ValidationError('Mesaj boş olamaz.')
        
        # Agresif içerik kontrolü
        aggressive_words = [
            'aptal', 'salak', 'gerizekalı', 'mal', 'ahmak',
            'hırsız', 'dolandırıcı', 'sahtekâr', 'yalancı',
            'lanet', 'kahretsin', 'siktir', 'bok', 'piç',
        ]
        
        content_lower = content.lower()
        found_words = [word for word in aggressive_words if word in content_lower]
        
        if found_words:
            # Agresif içerik tespit edildi, uyarı ver ama engelleme
            pass  # Model seviyesinde is_aggressive flag'i set edilecek
        
        return content
