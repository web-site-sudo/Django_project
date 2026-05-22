from django.db import models
from django.utils import timezone
import secrets
from django.contrib.auth.hashers import make_password, check_password
from django.core.exceptions import ValidationError
from django.db.transaction import atomic
from decimal import Decimal
import uuid
from datetime import timedelta
from django.utils import timezone
from django.conf import settings
import os

from cryptography.fernet import Fernet
from django.conf import settings

# Generate or load encryption key (should be stored securely in settings)
ENCRYPTION_KEY = settings.BANK_ENCRYPTION_KEY
cipher = Fernet(ENCRYPTION_KEY)
class Seller(models.Model): 
    username = models.CharField(max_length=255, unique=True)
    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    business_name = models.CharField(max_length=255)
    email = models.EmailField(max_length=255, unique=True, blank=True, null=True)
    phone_number = models.CharField(max_length=15, unique=True)
    aadhar_number = models.CharField(max_length=12, unique=True)
    profile_photo = models.ImageField(upload_to='profile_photos/', blank=True, null=True)
    
    street_address = models.CharField(max_length=255, blank=True)  # New field
    city = models.CharField(max_length=100, blank=True)  # New field
    state = models.CharField(max_length=100, blank=True)  # New field
    country = models.CharField(max_length=100, default="India", blank=True)  # New field
    postal_code = models.CharField(max_length=20, blank=True)  # New field
    latitude = models.FloatField(null=True, blank=True)  # New field
    longitude = models.FloatField(null=True, blank=True)  # New field
    
    is_verified = models.BooleanField(default=False)
    password = models.CharField(max_length=128)

    def __str__(self):
        return self.username
    
    def set_password(self, raw_password):
        self.password = make_password(raw_password)
    
    def check_password(self, raw_password):
        return check_password(raw_password, self.password)


class SellerPasswordResetToken(models.Model):
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE)
    token = models.UUIDField(default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

    def is_valid(self):
        return not self.is_used and self.expires_at > timezone.now()


class BankAccount(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
    ]

    seller = models.ForeignKey(Seller, on_delete=models.CASCADE, related_name='bank_accounts')
    account_holder_name = models.CharField(max_length=255)
    _account_number = models.CharField(max_length=100)  # Encrypted field
    ifsc_code = models.CharField(max_length=11)
    bank_name = models.CharField(max_length=255)
    branch_name = models.CharField(max_length=255)
    is_primary = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    class Meta:
        unique_together = ('seller', '_account_number')

    def __str__(self):
        return f"{self.bank_name} - {self.mask_account_number()} ({self.seller.username})"

    # Account number encryption/decryption properties
    @property
    def account_number(self):
        try:
            decrypted = cipher.decrypt(self._account_number.encode())
            return decrypted.decode()
        except Exception:
            return None

    @account_number.setter
    def account_number(self, value):
        """Encrypt and store the account number with validation."""
        # Convert to string and validate
        value_str = str(value).strip()
        if not value_str.isdigit():
            raise ValidationError("Account number must contain only digits.")
        if len(value_str) > 16:
            raise ValidationError("Account number cannot exceed 16 digits.")
        encrypted = cipher.encrypt(value_str.encode()).decode()
        self._account_number = encrypted

    def mask_account_number(self):
        acc_num = self.account_number
        if not acc_num:
            return "N/A"
        return f"XXXX-XXXX-{acc_num[-4:]}"

    def save(self, *args, **kwargs):
        # Check if _account_number is unencrypted (simple heuristic: length or format)
        try:
            cipher.decrypt(self._account_number.encode())  # If this succeeds, it's already encrypted
        except Exception:
            # If decryption fails, assume it's plain text and encrypt it
            if self._account_number:
                self._account_number = cipher.encrypt(self._account_number.encode()).decode()
        
        if self.is_primary:
            BankAccount.objects.filter(
                seller=self.seller, 
                is_primary=True
            ).exclude(id=self.id).update(is_primary=False)
        
        super().save(*args, **kwargs)

    def activate(self):
        """Activate the bank account."""
        self.status = 'active'
        self.save()

    def deactivate(self):
        """Deactivate the bank account."""
        self.status = 'inactive'
        if self.is_primary:
            self.is_primary = False
        self.save()


class Product(models.Model):
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE, null=True, related_name='products')
    name = models.CharField(max_length=255)
    weight = models.DecimalField(max_digits=10, decimal_places=2)  # Total available weight
    available_weight = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # Remaining weight
    photo = models.ImageField(upload_to='product_photos/', blank=True, null=True)
    description = models.TextField()
    sell_date_time = models.DateTimeField(default=timezone.now)
    is_bulk = models.BooleanField(default=False)

    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.pk and self.available_weight is None:  # On initial creation
            self.available_weight = self.weight
        super().save(*args, **kwargs)
    
    def get_days_diff(self):
        delta = self.sell_date_time.date() - timezone.now().date()
        return max(delta.days, 0)
    
    def get_booked_weight(self):
        from customer.models import OrderItem
        booked = OrderItem.objects.filter(
            product=self,
            item_status__in=['P', 'C', 'S', 'D']  # Count only active statuses
        ).aggregate(total=models.Sum('quantity'))['total'] or Decimal('0.000')
        return booked
    
    def update_available_weight(self):
        booked = self.get_booked_weight()
        self.available_weight = max(self.weight - booked, Decimal('0.000'))
        self.save()
    
    def is_fully_booked(self):
        return self.available_weight <= Decimal('0.000')
    
    def get_booking_percentage(self):
        if self.weight > 0:
            booked = self.get_booked_weight()
            return float((booked / self.weight) * 100)
        return 0.0


class Price(models.Model):
    seller = models.ForeignKey('Seller', on_delete=models.CASCADE, related_name='prices')
    current_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    day1 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day2 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day3 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day4 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day5 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)      
    day6 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day7 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day8 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day9 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day10 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day11 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day12 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day13 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day14 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day15 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day16 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day17 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day18 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day19 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    day20 = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.seller.business_name}'s Prices"

    def get_discounted_price(self, days_in_advance):
        """
        Calculate the discounted price based on the current price and discount percentage.
        days_in_advance: Integer (1 to 20) representing the day field (day1 to day20).
        Returns: Decimal value of the discounted price or None if data is missing.
        """
        if not self.current_price or days_in_advance < 1 or days_in_advance > 20:
            return None
        
        day_field = f'day{days_in_advance}'
        discount_percentage = getattr(self, day_field, None)
        
        if discount_percentage is None:
            return self.current_price  # No discount if the field is empty
        
        discount_factor = 1 - (discount_percentage / 100)
        discounted_price = self.current_price * discount_factor
        return discounted_price.quantize(Decimal('0.01'))  # Use decimal.Decimal

    def get_discount_percentage(self, days_in_advance):
        """
        Retrieve the discount percentage for a given day.
        """
        if days_in_advance < 1 or days_in_advance > 20:
            return 0
        day_field = f'day{days_in_advance}'
        discount = getattr(self, day_field, None)
        return discount if discount is not None else 0
   



    
class LiveStream(models.Model):
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
        ('ended', 'Ended'),
    ]
    
    product = models.OneToOneField(Product,on_delete=models.CASCADE,related_name='livestream')
    scheduled_start = models.DateTimeField()
    actual_start = models.DateTimeField(null=True,blank=True)
    actual_end = models.DateTimeField(null=True,blank=True)
    status = models.CharField(max_length=20,choices=STATUS_CHOICES,default='scheduled')
    stream_key = models.CharField( max_length=255, blank=True, unique=True)
    viewers = models.PositiveIntegerField(default=0)

    def increment_viewers(self):
        self.viewers += 1
        self.save(update_fields=['viewers'])

    def decrement_viewers(self):
        if self.viewers > 0:
            self.viewers -= 1
            self.save(update_fields=['viewers'])

    def __str__(self):
        return f"Livestream: {self.product.name} ({self.status})"

    def save(self, *args, **kwargs):
        if not self.scheduled_start:
            self.scheduled_start = self.product.sell_date_time
        if not self.stream_key:
            self.stream_key = self.generate_stream_key()        
        super().save(*args, **kwargs)

    def generate_stream_key(self):
        token = secrets.token_urlsafe(16)  
        return f"{self.product.id}_{token}"
