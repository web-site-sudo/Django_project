# customer/models.py
from django.db import models
from decimal import Decimal
from django.contrib.auth.hashers import make_password, check_password
import uuid
from datetime import timedelta
from django.utils import timezone
from django.conf import settings
import os


class Customer(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True, max_length=200)
    password = models.CharField(max_length=200)
    phone = models.CharField(primary_key=True, max_length=200)
    
    street_address = models.CharField(max_length=255,blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default="India", blank=True)
    postal_code = models.CharField(max_length=20, blank=True)

    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    def __str__(self):
        return self.name
    
    def set_password(self, raw_password):
        self.password = make_password(raw_password)
    
    def check_password(self, raw_password):
        return check_password(raw_password, self.password)


class PasswordResetToken(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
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


class BulkOrderRequest(models.Model):
    STATUS_CHOICES = [
        ('P', 'Pending'),
        ('S', 'Seller Selected'),
        ('C', 'Confirmed'),
        ('X', 'Cancelled'),
    ]

    PRODUCT_CHOICES = [
        ('M', 'Mutton'),
    ]

    customer = models.ForeignKey('Customer', on_delete=models.CASCADE, related_name='bulk_requests')
    quantity = models.DecimalField(max_digits=10, decimal_places=3)
    delivery_date = models.DateTimeField()
    order_confirmation_date = models.DateTimeField()
    description = models.TextField()
    product = models.CharField(max_length=1, choices=PRODUCT_CHOICES, default='M')
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default='P')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Bulk Order #{self.id} by {self.customer.name} - {self.get_product_display()} - {self.get_status_display()}"

    def is_open_for_responses(self):
        return self.status == 'P' and self.order_confirmation_date > timezone.now()

    def cancel(self):
        if self.status not in ['C', 'X']:
            self.status = 'X'
            self.save()


class BulkOrderSellerResponse(models.Model):
    bulk_request = models.ForeignKey(BulkOrderRequest, on_delete=models.CASCADE, related_name='seller_responses')
    seller = models.ForeignKey('seller.Seller', on_delete=models.CASCADE, related_name='bulk_responses')
    proposed_price = models.DecimalField(max_digits=10, decimal_places=2)
    can_fulfill = models.BooleanField(default=True)
    response_date = models.DateTimeField(auto_now_add=True)
    is_selected = models.BooleanField(default=False)

    class Meta:
        unique_together = ('bulk_request', 'seller')

    def __str__(self):
        return f"Response by {self.seller.business_name} to Bulk Order #{self.bulk_request.id}"

    def save(self, *args, **kwargs):
        if not self.bulk_request.is_open_for_responses():
            raise ValueError("Cannot respond to a closed or cancelled bulk order request.")
        super().save(*args, **kwargs)


class Order(models.Model):
    STATUS_CHOICES = [
        ('P', 'Pending'),
        ('C', 'Confirmed'),
        ('S', 'Shipped'),
        ('D', 'Delivered'),
        ('X', 'Cancelled'),
    ]
    
    CANCELLED_BY_CHOICES = [
        ('S', 'Seller'),
        ('C', 'Customer'),
        ('N', 'None'),
    ]

    customer = models.ForeignKey('Customer', on_delete=models.SET_NULL, null=True, related_name='orders')
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default='P')
    cancelled_by = models.CharField(max_length=1, choices=CANCELLED_BY_CHOICES, default='N')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    shipping_address = models.TextField()
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    bulk_request = models.ForeignKey(BulkOrderRequest, on_delete=models.SET_NULL, null=True, blank=True, related_name='resulting_order')
    is_bulk_order = models.BooleanField(default=False)  # New field to mark bulk orders

    def __str__(self):
        return f"Order #{self.id} - {self.get_status_display()}"

    def can_be_modified(self):
        return self.status != 'X' and self.cancelled_by == 'N'

    def cancel_by_seller(self):
        self.status = 'X'
        self.cancelled_by = 'S'
        self.save()
        self.items.all().update(item_status='X')

    def cancel_by_customer(self):
        self.status = 'X'
        self.cancelled_by = 'C'
        self.save()
        self.items.all().update(item_status='X')

    @classmethod
    def create_from_bulk_request(cls, bulk_request, seller_response):
        if not seller_response.is_selected or bulk_request.status != 'S':
            raise ValueError("Cannot create order: Seller not selected or request not in 'Seller Selected' state.")
        
        order = cls(
            customer=bulk_request.customer,
            total_price=seller_response.proposed_price * bulk_request.quantity,
            status='C',
            cancelled_by='N',
            shipping_address=f"{bulk_request.customer.street_address}, {bulk_request.customer.city}, {bulk_request.customer.state} - {bulk_request.customer.postal_code}",
            latitude=bulk_request.customer.latitude,
            longitude=bulk_request.customer.longitude,
            created_at=bulk_request.created_at,
            updated_at=bulk_request.created_at,
            bulk_request=bulk_request,
            is_bulk_order=True  # Set to True for bulk orders
        )
        order.save()

        product_name_map = {'M': 'Mutton'}
        product_image_map = {'M': 'bulk_img.jpg'}
        product_name = product_name_map.get(bulk_request.product)
        product_image = product_image_map.get(bulk_request.product)

        product = seller_response.seller.products.create(
            name=product_name,
            weight=bulk_request.quantity,
            photo=os.path.join('product_photos', product_image),
            description=f"Created for bulk order #{bulk_request.id}",
            sell_date_time=bulk_request.delivery_date,
            is_bulk=True  # Previously updated
        )

        OrderItem.objects.create(
            order=order,
            seller=seller_response.seller,
            product=product,
            quantity=bulk_request.quantity,
            price=seller_response.proposed_price,
            item_status='C'
        )

        bulk_request.status = 'C'
        bulk_request.save()

        return order


# customer/models.py

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('seller.Product', on_delete=models.SET_NULL, null=True)
    seller = models.ForeignKey('seller.Seller', on_delete=models.SET_NULL, null=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=3, default=1.000)
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    item_status = models.CharField(max_length=1, choices=Order.STATUS_CHOICES, default='P')

    def __str__(self):
        return f"{self.quantity} kg x {self.product.name if self.product else 'Deleted Product'}"

    def save(self, *args, **kwargs):
        if self.product:
            if self.pk:  # Updating existing item
                old_item = OrderItem.objects.get(pk=self.pk)
                if old_item.item_status != self.item_status or old_item.quantity != self.quantity:
                    self.product.update_available_weight()
            else:  # Creating new item
                if self.item_status in ['P', 'C', 'S', 'D']:
                    self.product.available_weight -= self.quantity
                    self.product.save()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.product and self.item_status in ['P', 'C', 'S', 'D']:
            self.product.update_available_weight()  # Recalculate on deletion
        super().delete(*args, **kwargs)

    def get_estimated_price(self):
        if self.price is not None:
            return self.price
        price_entry = self.seller.prices.first()
        if price_entry and price_entry.current_price and self.discount_percentage is not None:
            discount_factor = 1 - (self.discount_percentage / 100)
            return (price_entry.current_price * discount_factor).quantize(Decimal('0.01'))
        return None