from django import forms
from .models import Product, Category, Campaign, Coupon, ProductVariant


class ProductForm(forms.ModelForm):
    """Product creation/edit form"""
    images = forms.FileField(
        required=False,
        widget=forms.ClearableFileInput(attrs={'multiple': True})
    )
    
    class Meta:
        model = Product
        fields = [
            'name', 'category', 'description', 'short_description',
            'price', 'discount_price', 'stock', 'status', 'sale_type',
            'preorder_date', 'restriction_reason', 'is_bundle', 'is_featured', 'specs'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
            'specs': forms.Textarea(attrs={'rows': 4, 'placeholder': '{"Çözünürlük": "2560x1440", "Panel": "IPS"}'}),
            'preorder_date': forms.DateInput(attrs={'type': 'date'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-control'


class CampaignForm(forms.ModelForm):
    """Campaign form"""
    class Meta:
        model = Campaign
        fields = ['name', 'description', 'discount_type', 'discount_value', 'products', 'start_date', 'end_date', 'is_active']
        widgets = {
            'start_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'products': forms.CheckboxSelectMultiple(),
        }
    
    def __init__(self, *args, store=None, **kwargs):
        super().__init__(*args, **kwargs)
        if store:
            self.fields['products'].queryset = Product.objects.filter(store=store, status='active')
        for name, field in self.fields.items():
            if name != 'products' and not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-control'


class CouponForm(forms.ModelForm):
    """Coupon form for admin"""
    class Meta:
        model = Coupon
        fields = [
            'code', 'name', 'description', 'coupon_type', 'discount_value',
            'scope', 'categories', 'min_order_amount', 'max_discount',
            'usage_limit', 'per_user_limit', 'start_date', 'end_date', 'is_active', 'is_single_use'
        ]
        widgets = {
            'start_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'categories': forms.CheckboxSelectMultiple(),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != 'categories' and not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-control'


class ProductVariantForm(forms.ModelForm):
    """Product variant form"""
    class Meta:
        model = ProductVariant
        fields = ['name', 'value', 'price_modifier', 'stock', 'sku']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
