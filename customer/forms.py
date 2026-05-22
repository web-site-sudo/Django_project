from django import forms
from .models import Customer, Order


class RegisterForm(forms.ModelForm):
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput())
    password2 = forms.CharField(label='Confirm Password', widget=forms.PasswordInput())


    class Meta:
        model = Customer
        fields = ['name', 'email','phone']
        

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords do not match.")
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user

class LoginForm(forms.Form):
    phone = forms.CharField(label='Phone Number', max_length=10 , widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Phone number'})),
    password = forms.CharField(label='Password', widget=forms.PasswordInput(attrs={'class': 'form-control'}))



class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(
        label="Email",
        max_length=200,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email'
        })
    )
    

class ResetPasswordForm(forms.Form):
    new_password = forms.CharField(
        label="New Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter new password'}),
        min_length=8
    )
    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter confirm password'}),
        min_length=8
    )

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get("new_password")
        confirm_password = cleaned_data.get("confirm_password")
        if new_password and confirm_password and new_password != confirm_password:
            raise forms.ValidationError("Passwords do not match")
        return cleaned_data



# class OrderForm(forms.ModelForm):
#     product_id = forms.IntegerField(widget=forms.HiddenInput())
#     quantity = forms.IntegerField(
#         min_value=1,
#         widget=forms.NumberInput(attrs={'class': 'form-control number-input', 'id': 'id_quantity'}),
#         initial=1
#     )
#     shipping_address = forms.CharField(
#         widget=forms.Textarea(attrs={'class': 'form-control textarea', 'rows': 3, 'id': 'id_shipping_address'}),
#         required=True
#     )

#     class Meta:
#         model = Order
#         fields = ['shipping_address']

#     def __init__(self, *args, **kwargs):
#         self.product = kwargs.pop('product', None)
#         self.customer = kwargs.pop('customer', None)
#         super().__init__(*args, **kwargs)
#         if self.product:
#             self.fields['product_id'].initial = self.product.id
#         if self.customer and self.customer.address:
#             self.fields['shipping_address'].initial = self.customer.address
#         self.fields['quantity'].initial = 1

#     def clean(self):
#         cleaned_data = super().clean()
#         if not self.product:
#             raise forms.ValidationError("Product not found")
from django import forms

class OrderForm(forms.Form):
    product_id = forms.IntegerField(widget=forms.HiddenInput())
    quantity = forms.DecimalField(
        max_digits=10,
        decimal_places=3,
        min_value=0.001,
        label="Quantity",
        initial=1.000,
        widget=forms.NumberInput(attrs={'class': 'form-control number-input', 'step': '0.001'})
    )
    unit = forms.ChoiceField(
        choices=[('g', 'Grams'), ('kg', 'Kilograms')],
        label="Unit",
        initial='kg',
        widget=forms.Select(attrs={'class': 'form-control unit-select'})
    )

    def __init__(self, *args, **kwargs):
        self.product = kwargs.pop('product', None)
        self.customer = kwargs.pop('customer', None)
        super().__init__(*args, **kwargs)
        if self.product:
            self.fields['product_id'].initial = self.product.id  # Set initial value
            self.initial['product_id'] = self.product.id  # Ensure it’s in initial dict

    def clean(self):
        cleaned_data = super().clean()
        quantity = cleaned_data.get('quantity')
        unit = cleaned_data.get('unit')

        if quantity and unit:
            if unit == 'g':
                cleaned_data['quantity_in_kg'] = quantity / 1000
            else:
                cleaned_data['quantity_in_kg'] = quantity
        return cleaned_data

# customer/forms.py
from django import forms
from .models import BulkOrderRequest
from django.utils import timezone


class BulkOrderRequestForm(forms.ModelForm):
    class Meta:
        model = BulkOrderRequest
        fields = ['quantity', 'order_confirmation_date', 'delivery_date', 'product', 'description']
        
        widgets = {
            'quantity': forms.NumberInput(attrs={'class':'form-control','step': '0.001', 'min': '0.001', 'placeholder': 'Enter quantity in kg'}),
            'order_confirmation_date': forms.DateTimeInput(attrs={'class':'form-control','type': 'datetime-local','placeholder': 'Enter order confirmation date and time'}),
            'delivery_date': forms.DateTimeInput(attrs={'class':'form-control','type': 'datetime-local', 'placeholder': 'Enter delivery date and time'}),
            'product': forms.Select(attrs={'class': 'form-select', 'placeholder': 'Select product'}),
            
            'description': forms.Textarea(attrs={'class':'form-control','rows': 4, 'cols': 50, 'placeholder': 'Describe your order'}),
        }
        labels = {
            'quantity': 'Quantity (kg):',
            'order_confirmation_date': 'Order Confirmation Date and Time (deadline for seller responses):',
            'delivery_date': 'Delivery Date and Time:',
            'product': 'Product : ',
            'description': 'Description:',
        }

    def clean(self):
        cleaned_data = super().clean()
        order_confirmation_date = cleaned_data.get('order_confirmation_date')
        delivery_date = cleaned_data.get('delivery_date')

        if order_confirmation_date and delivery_date:
            if order_confirmation_date <= timezone.now():
                raise forms.ValidationError("Order confirmation date must be in the future.")
            if order_confirmation_date >= delivery_date:
                raise forms.ValidationError("Order confirmation date must be before delivery date.")

        return cleaned_data













