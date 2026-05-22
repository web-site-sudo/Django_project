from django import forms
from django.contrib.auth.hashers import make_password
from .models import Seller, Product, Price
from customer.models import OrderItem
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
import re


class SellerRegistrationForm(forms.ModelForm):
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    password2 = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )

    class Meta:
        model = Seller
        fields = [
            'username', 'first_name', 'last_name', 'business_name', 'phone_number', 
            'email', 'aadhar_number', 'profile_photo', 'street_address', 'city', 
            'state', 'country', 'postal_code', 'latitude', 'longitude'
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter username'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter first name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Last name'}),
            'business_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter business name'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter phone number'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter email'}),
            'aadhar_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Aadhar number'}),
            'profile_photo': forms.FileInput(attrs={'class': 'form-control'}),
            'street_address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter street address'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter city'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter state'}),
            'country': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter country'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter postal code'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter latitude (e.g., 12.9716)'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter longitude (e.g., 77.5946)'}),
        }

    # Validate password strength
    def clean_password1(self):
        password = self.cleaned_data.get("password1")

        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters long.")
        
        if not re.search(r'[A-Z]', password):
            raise ValidationError("Password must contain at least one uppercase letter.")
        
        if not re.search(r'[a-z]', password):
            raise ValidationError("Password must contain at least one lowercase letter.")
        
        if not re.search(r'[0-9]', password):
            raise ValidationError("Password must contain at least one number.")
        
        if not re.search(r'[\W_]', password):  # Non-alphanumeric characters (special characters)
            raise ValidationError("Password must contain at least one special character.")

        return password

    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')

        # Validate phone number format (10 digits only)
        if not re.match(r'^\d{10}$', phone_number):
            raise ValidationError("Phone number must be a valid 10-digit number.")

        return phone_number

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and Seller.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already in use by another seller.")
        return email

    def clean_aadhar_number(self):
        aadhar_number = self.cleaned_data.get('aadhar_number')
        if not re.match(r'^\d{12}$', aadhar_number):
            raise ValidationError("Aadhar number must be a valid 12-digit number.")
        return aadhar_number

    def clean_latitude(self):
        latitude = self.cleaned_data.get('latitude')
        if latitude is not None:
            if latitude < -90 or latitude > 90:
                raise forms.ValidationError("Latitude must be between -90 and 90 degrees.")
        return latitude

    def clean_longitude(self):
        longitude = self.cleaned_data.get('longitude')
        if longitude is not None:
            if longitude < -180 or longitude > 180:
                raise forms.ValidationError("Longitude must be between -180 and 180 degrees.")
        return longitude

    # Validate that passwords match
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords do not match.")

        return cleaned_data

    def save(self, commit=True):
        seller = super().save(commit=False)
        seller.set_password(self.cleaned_data["password1"])  # Hash password before saving
        if commit:
            seller.save()
        return seller
    

# seller/forms.py
from django import forms
from .models import Seller
class SellerProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = Seller
        fields = [
            'first_name',
            'last_name',
            'business_name',
            'email',
            'phone_number',
            'profile_photo',
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter first name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter last name'}),
            'business_name': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter business name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control','placeholder': 'Enter email'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter phone number'}),
            'profile_photo': forms.FileInput(attrs={'class': 'form-control'}),
        }
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            if Seller.objects.filter(email=email).exclude(id=self.instance.id).exists():
                raise forms.ValidationError("This email is already in use by another seller.")
        return email

    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')
        if phone_number:
            if Seller.objects.filter(phone_number=phone_number).exclude(id=self.instance.id).exists():
                raise forms.ValidationError("This phone number is already in use by another seller.")
        return phone_number
    
class SellerLocationUpdateForm(forms.ModelForm):
    class Meta:
        model = Seller
        fields = [
            
            'street_address',
            'city',
            'state',
            'country',
            'postal_code',
            'latitude',
            'longitude',
            
        ]
        widgets = {
            
            'street_address': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter street address'}),
            'city': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter city'}),
            'state': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter state'}),
            'country': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter country'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter postal code'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control','placeholder': 'Enter latitude (e.g., 12.9716)'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control','placeholder': 'Enter longitude (e.g., 77.5946)'}),
            
        }



    def clean_latitude(self):
        latitude = self.cleaned_data.get('latitude')
        if latitude is not None:
            if latitude < -90 or latitude > 90:
                raise forms.ValidationError("Latitude must be between -90 and 90 degrees.")
        return latitude

    def clean_longitude(self):
        longitude = self.cleaned_data.get('longitude')
        if longitude is not None:
            if longitude < -180 or longitude > 180:
                raise forms.ValidationError("Longitude must be between -180 and 180 degrees.")
        return longitude

class SellerLoginForm(forms.Form):
    username = forms.CharField(max_length=255, widget=forms.TextInput(attrs={'class': 'form-control'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))


# seller/forms.py
from django import forms

class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(
        label="Email",
        max_length=254,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter your email'})
    )
class ResetPasswordForm(forms.Form):
    new_password = forms.CharField(
        label="New Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        min_length=8
    )
    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        min_length=8
    )

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get("new_password")
        confirm_password = cleaned_data.get("confirm_password")

        if new_password and confirm_password and new_password != confirm_password:
            raise forms.ValidationError("Passwords do not match")
        return cleaned_data


from .models import BankAccount
from django.core.validators import RegexValidator

# seller/forms.py
from django import forms
from .models import BankAccount
class BankAccountForm(forms.ModelForm):
    account_number = forms.CharField(
        max_length=16,  # Limit to 16 characters
        required=True,
        validators=[
            RegexValidator(
                regex=r'^\d+$',
                message="Account number must contain only digits."
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter account number (max 16 digits)'})
    )

    class Meta:
        model = BankAccount
        fields = ['account_holder_name', 'account_number', 'ifsc_code', 'bank_name', 'branch_name', 'is_primary']
        exclude = ['_account_number']  # Exclude the encrypted field
        widgets = {
            'account_holder_name': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter acc-holder name'}),
            'ifsc_code': forms.TextInput(attrs={'class': 'form-control','placeholder': 'e.g., SBIN0001234'}),
            'bank_name': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter bank name'}),
            'branch_name': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter branch name'}),
            'is_primary': forms.CheckboxInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Populate the form field with the decrypted value
        if self.instance and self.instance.pk:
            self.initial['account_number'] = self.instance.account_number

    def clean_account_number(self):
        account_number = self.cleaned_data['account_number']
        if len(account_number) > 16:
            raise forms.ValidationError("Account number cannot exceed 16 digits.")
        return account_number

    def save(self, commit=True):
        instance = super().save(commit=False)
        # Use the setter to encrypt the account number
        instance.account_number = self.cleaned_data['account_number']
        if commit:
            instance.save()
        return instance
        
    

 
class ProductForm(forms.ModelForm):

    sell_date_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        required=True,
    )

    class Meta:
        model = Product
        fields = ['name', 'weight', 'photo', 'description', 'sell_date_time']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter product name'}),
            'weight': forms.TextInput(attrs={'class': 'form-control','placeholder': 'e.g., 100kg'}),
            'description': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter product description'}),
            # 'photo': forms.TextInput(attrs={'class': 'form-control','placeholder': 'add product photo'}),
            
        }


class UpdateProductForm(forms.ModelForm):
    photo = forms.ImageField(
        widget=forms.ClearableFileInput(),
        required=False
    )
    sell_date_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'class':'form-control','type': 'datetime-local','placeholder': 'Enter sell date and time'}),
        required=True,
    )

    class Meta:
        model = Product
        fields = ['name', 'weight', 'description', 'photo', 'sell_date_time']
        




class PriceForm(forms.ModelForm):
    class Meta:
        model = Price
        fields = '__all__'
        widgets = {
            'seller': forms.HiddenInput()
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make all day fields optional and add Bootstrap classes
        for field in self.fields:
            if field.startswith('day'):
                self.fields[field].required = False
                self.fields[field].widget.attrs.update({
                    'class': 'form-control',
                    'placeholder': f'Day {field[3:]} Price'
                })




class OrderItemStatusForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ['item_status']
        widgets = {
            'item_status': forms.Select(attrs={'class': 'form-control'})
        }

class StreamStatusForm(forms.Form):
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
    ]
    status = forms.ChoiceField(choices=STATUS_CHOICES, widget=forms.RadioSelect)
    scheduled_time = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={'class': 'form-control','type': 'datetime-local','placeholder': 'Enter scheduled time'}),
        help_text="Select the scheduled time for the stream (if applicable)"
    )