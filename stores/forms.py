from django import forms
from .models import Store


class StoreForm(forms.ModelForm):
    """Store edit form"""
    class Meta:
        model = Store
        fields = ['name', 'description', 'logo', 'banner', 'address', 'phone', 'email']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'address': forms.Textarea(attrs={'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
