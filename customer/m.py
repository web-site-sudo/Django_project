from django.db import models
from decimal import Decimal
from django.contrib.auth.hashers import make_password, check_password
import uuid
from datetime import timedelta
from django.utils import timezone
from django.conf import settings  # For accessing STATICFILES_DIRS
import os


class Customer(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True, max_length=200)
    password = models.CharField(max_length=200)
    phone = models.CharField(primary_key=True, max_length=200)
    address = models.TextField()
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
        ('P', 'Pending'),  # Waiting for seller responses
        ('S', 'Seller Selected'),  # Customer has selected a seller
        ('C', 'Confirmed'),  # Order created
        ('X', 'Cancelled'),  # Customer cancelled the request
    ]

    PRODUCT_CHOICES = [
        ('M', 'Mutton'),  # Add more choices in the future
    ]

    customer = models.ForeignKey('Customer', on_delete=models.CASCADE, related_name='bulk_requests')
    quantity = models.DecimalField(max_digits=10, decimal_places=3)  # In kilograms
    delivery_date = models.DateTimeField()
    order_confirmation_date = models.DateTimeField()  # Deadline for seller responses
    description = models.TextField()  # Additional details about the order
    product = models.CharField(max_length=1, choices=PRODUCT_CHOICES, default='M')  # Product choice
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default='P')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Bulk Order #{self.id} by {self.customer.name} - {self.get_product_display()} - {self.get_status_display()}"

    def is_open_for_responses(self):
        """Check if sellers can still respond to this request."""
        return self.status == 'P' and self.order_confirmation_date > timezone.now()

    def cancel(self):
        """Cancel the bulk order request."""
        if self.status not in ['C', 'X']:
            self.status = 'X'
            self.save()


class BulkOrderSellerResponse(models.Model):
    bulk_request = models.ForeignKey(BulkOrderRequest, on_delete=models.CASCADE, related_name='seller_responses')
    seller = models.ForeignKey('seller.Seller', on_delete=models.CASCADE, related_name='bulk_responses')
    proposed_price = models.DecimalField(max_digits=10, decimal_places=2)  # Price per kg
    can_fulfill = models.BooleanField(default=True)  # Seller confirms they can fulfill the order
    response_date = models.DateTimeField(auto_now_add=True)
    is_selected = models.BooleanField(default=False)  # Whether customer selected this seller

    class Meta:
        unique_together = ('bulk_request', 'seller')  # Each seller can respond only once per request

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
        ('N', 'None'),  # Initial state when not cancelled
    ]

    customer = models.ForeignKey('Customer', on_delete=models.SET_NULL, null=True, related_name='orders')
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default='P')
    cancelled_by = models.CharField(max_length=1, choices=CANCELLED_BY_CHOICES, default='N')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    shipping_address = models.TextField()
    bulk_request = models.ForeignKey(BulkOrderRequest, on_delete=models.SET_NULL, null=True, blank=True, related_name='resulting_order')

    def __str__(self):
        return f"Order #{self.id} - {self.get_status_display()}"

    def can_be_modified(self):
        """Check if the order can be modified (not cancelled or not cancelled by seller)."""
        return self.status != 'X' and self.cancelled_by == 'N'

    def cancel_by_seller(self):
        """Mark the order as cancelled by the seller and update all items."""
        self.status = 'X'
        self.cancelled_by = 'S'
        self.save()
        self.items.all().update(item_status='X')

    def cancel_by_customer(self):
        """Mark the order as cancelled by the customer and update all items."""
        self.status = 'X'
        self.cancelled_by = 'C'
        self.save()
        self.items.all().update(item_status='X')

    @classmethod
    def create_from_bulk_request(cls, bulk_request, seller_response):
        """Create an Order from a selected BulkOrderSellerResponse with Confirmed status."""
        if not seller_response.is_selected or bulk_request.status != 'S':
            raise ValueError("Cannot create order: Seller not selected or request not in 'Seller Selected' state.")

        order = cls(
            customer=bulk_request.customer,
            total_price=seller_response.proposed_price * bulk_request.quantity,
            status='C',  # Set to Confirmed
            cancelled_by='N',
            shipping_address=bulk_request.customer.address,
            bulk_request=bulk_request
        )
        order.save()

        # Map product choice to name and image
        product_name_map = {'M': 'Mutton'}
        product_image_map = {'M': 'mutton.jpg'}  # Static image file name
        product_name = product_name_map.get(bulk_request.product)
        product_image = product_image_map.get(bulk_request.product)

        # Create a new Product for the seller
        product = seller_response.seller.products.create(
            name=product_name,
            weight=bulk_request.quantity,  # Use requested quantity as weight
            photo=os.path.join('product_photos', product_image),  # Path relative to media root after upload
            description=f"Created for bulk order #{bulk_request.id}",
            sell_date_time=bulk_request.delivery_date  # Set sell date to delivery date
        )

        # Create an OrderItem for this order with the newly created product
        OrderItem.objects.create(
            order=order,
            seller=seller_response.seller,
            product=product,  # Pass the newly created product
            quantity=bulk_request.quantity,
            price=seller_response.proposed_price,
            item_status='C'  # Set item status to Confirmed
        )

        # Update bulk request status to Confirmed
        bulk_request.status = 'C'
        bulk_request.save()

        return order


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('seller.Product', on_delete=models.SET_NULL, null=True)
    seller = models.ForeignKey('seller.Seller', on_delete=models.SET_NULL, null=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=3, default=1.000)  # Store in kg
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    item_status = models.CharField(max_length=1, choices=Order.STATUS_CHOICES, default='P')

    def __str__(self):
        return f"{self.quantity} kg x {self.product.name if self.product else 'Deleted Product'}"

    def get_estimated_price(self):
        """Calculate estimated price based on current_price and discount_percentage."""
        if self.price is not None:
            return self.price
        price_entry = self.seller.prices.first()
        if price_entry and price_entry.current_price and self.discount_percentage is not None:
            discount_factor = 1 - (self.discount_percentage / 100)
            return (price_entry.current_price * discount_factor).quantize(Decimal('0.01'))
        return None