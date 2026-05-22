from django.db import models
from django.utils import timezone
import secrets
from django.contrib.auth.hashers import make_password, check_password
from django.db.transaction import atomic
from decimal import Decimal


class Seller(models.Model): 
    username = models.CharField(max_length=255, unique=True)
    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    business_name = models.CharField(max_length=255)
    email = models.EmailField(max_length=255, unique=True, blank=True, null=True)
    phone_number = models.CharField(max_length=15, unique=True)
    aadhar_number = models.CharField(max_length=12, unique=True)
    profile_photo = models.ImageField(upload_to='profile_photos/', blank=True, null=True)
    address = models.TextField()
    is_verified = models.BooleanField(default=False)
    password = models.CharField(max_length=128)

    def __str__(self):
        return self.username
    
    def set_password(self, raw_password):
        self.password = make_password(raw_password)
    
    def check_password(self, raw_password):
        return check_password(raw_password, self.password)




class Product(models.Model):

    seller = models.ForeignKey(Seller, on_delete=models.CASCADE, null=True, related_name='products')
    name = models.CharField(max_length=255)
    weight = models.DecimalField(max_digits=10, decimal_places=2)
    photo = models.ImageField(upload_to='product_photos/', blank=True, null=True)
    description = models.TextField()
    sell_date_time = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.name
    
    def get_days_diff(self):
        delta = self.sell_date_time.date() - timezone.now().date()
        return max(delta.days, 0)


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
