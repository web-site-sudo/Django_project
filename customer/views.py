from django.shortcuts import render, redirect, get_object_or_404
from datetime import date

from .forms import RegisterForm, LoginForm, OrderForm
from django.contrib.auth.hashers import check_password, make_password
from .models import Customer, Order, OrderItem
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import  DateField
from django.db.models.functions import Cast
from seller.models import Product, Price, Seller,LiveStream
from django.http import HttpResponseServerError
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse
import json






# Create your views here.
# def register_view(request):
#     if request.session.get('seller_id'):
#         return redirect('seller:home')
#     elif request.session.get('customer_id'):
#         return redirect('customer:home')

#     if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
#         form = RegisterForm(request.POST)
#         if form.is_valid():
#             user = form.save()
#             return JsonResponse({
#                 'success': True,
#                 'message': f"Welcome, {user.name}! Registration successful.",
#                 'redirect': reverse('customer:home')
#             })
#         else:
#             # Collect form errors
#             errors = form.errors.as_json()
#             return JsonResponse({'success': False, 'message': 'Please correct the errors below.', 'errors': errors}, status=400)
    
#     form = RegisterForm()
#     products = Product.objects.all()  # Pass products for homepage
#     return render(request, 'home.html', {'form': form, 'products': products})


def register_view(request):
    form = RegisterForm()
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('customer:login')
    return render(request, 'customer/register.html', {'form': form})


from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.hashers import check_password
from django.urls import reverse
from .forms import LoginForm
from .models import Customer
from django.views.decorators.csrf import csrf_protect

@csrf_protect
def login_view(request):
    if request.session.get('seller_id'):
        return redirect('seller:home')
    elif request.session.get('customer_id'):
        return redirect('customer:home')

    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        phone = request.POST.get('phone')
        password = request.POST.get('password')

        try:
            user = Customer.objects.get(phone=phone)
            if check_password(password, user.password):
                request.session['customer_id'] = user.phone
                request.session['customer_name'] = user.name
                return JsonResponse({
                    'success': True,
                    'message': f"Welcome, {user.name}!",
                    'redirect': reverse('customer:home')
                })
            else:
                return JsonResponse({'success': False, 'message': 'Invalid password.'}, status=400)
        except Customer.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Invalid phone number or password.'}, status=400)

    from .forms import LoginForm
    form = LoginForm()
    products = Product.objects.all()  # Ensure products are passed to the template
    return render(request, 'home.html', {'form': form, 'products': products})


    
# customer/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages  # Add this import
from .models import Customer, PasswordResetToken
from .forms import ForgotPasswordForm, ResetPasswordForm

def forgot_password(request):
    if request.method == "POST":
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                customer = Customer.objects.get(email=email)
                token = PasswordResetToken.objects.create(customer=customer)
                
                reset_url = request.build_absolute_uri(
                    reverse('customer:reset_password', kwargs={'token': str(token.token)})
                )
                
                subject = "Password Reset Request"
                message = f"""
                Hello {customer.name},
                
                You requested a password reset. Click the link below to reset your password:
                {reset_url}
                
                This link will expire in 24 hours.
                
                If you didn't request this, please ignore this email.
                """
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [customer.email],
                    fail_silently=False,
                )
                
                messages.success(request, "A password reset link has been sent to your email.")
                return render(request, 'customer/forgot_password_success.html')
            except Customer.DoesNotExist:
                form.add_error('email', 'No account found with this email')
                messages.error(request, "No account found with this email.")
    else:
        form = ForgotPasswordForm()
    
    return render(request, 'customer/forgot_password.html', {'form': form})

def reset_password(request, token):
    try:
        reset_token = get_object_or_404(PasswordResetToken, token=token)
        validlink = reset_token.is_valid()
    except ValueError:
        validlink = False
        reset_token = None

    if request.method == "POST" and validlink:
        form = ResetPasswordForm(request.POST)
        if form.is_valid():
            customer = reset_token.customer
            customer.set_password(form.cleaned_data['new_password'])
            customer.save()
            
            reset_token.is_used = True
            reset_token.save()
            
            messages.success(request, "Your password has been reset successfully. Please log in.")
            return redirect('customer:login')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ResetPasswordForm()

    if not validlink:
        messages.error(request, "The password reset link is invalid or has expired.")

    return render(request, 'customer/reset_password.html', {
        'form': form,
        'validlink': validlink
    })


@require_POST
def update_location(request):
    if not request.session.get('customer_id'):
        return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=403)
    
    try:
        data = json.loads(request.body)
        latitude = data.get('latitude')
        longitude = data.get('longitude')

        if not latitude or not longitude:
            return JsonResponse({'success': False, 'error': 'Latitude and longitude are required'}, status=400)

        user = Customer.objects.get(phone=request.session.get('customer_id'))
        user.latitude = float(latitude)
        user.longitude = float(longitude)
        user.save()

        return JsonResponse({'success': True, 'message': 'Location updated successfully'})
    except Customer.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Customer not found'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


def update_profile(request):
    if not request.session.get('customer_id'):
        return redirect('customer:login')
        
    user = Customer.objects.get(phone=request.session.get('customer_id'))
    
    if request.method == 'POST':
        try:
            
            name = request.POST.get('name')
            email = request.POST.get('email')
            
            
            user.name = name
            user.email = email
           
            
            user.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect(request.META.get('HTTP_REFERER', 'customer:home'))
            
        except Exception as e:
            print(e)
            messages.error(request, f'Error updating profile: {str(e)}')
            return redirect(request.META.get('HTTP_REFERER', 'customer:home'))
            
    return render(request, 'customer/home.html', {'user': user})
    from django.contrib.auth.hashers import check_password, make_password
from django.shortcuts import render, redirect
from django.contrib import messages

def change_password(request):
    if not request.session.get('customer_id'):
        return redirect('customer:login')
        
    user = Customer.objects.get(phone=request.session.get('customer_id'))
    
    if request.method == 'POST':
        try:
            current_password = request.POST.get('current_password')
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')
            
            if not user.check_password(current_password):
                messages.error(request, 'Current password is incorrect')
                return redirect(request.META.get('HTTP_REFERER', 'customer:home'))
                
            if new_password != confirm_password:
                messages.error(request, 'New passwords do not match')
                return redirect(request.META.get('HTTP_REFERER', 'customer:home'))
                
            user.set_password(new_password)
            user.save()
            messages.success(request, 'Password changed successfully!')
            return redirect('customer:home')
            
        except Exception as e:
            messages.error(request, f'Error changing password: {str(e)}')
            return redirect(request.META.get('HTTP_REFERER', 'customer:home'))
            
    return render(request, 'customer/home.html', {'user': user})


def contact_us(request):
        return render(request, 'customer/contact_us.html'); 
def about_us(request):
        return render(request, 'customer/about_us.html'); 
def our_promise(request):
        return render(request, 'customer/our_promise.html'); 
def about_bulk_order(request):
        return render(request, 'customer/about_bulk_order.html');
 
def logout_view(request):
    if 'customer_id' in request.session:
        del request.session['customer_id']
    return redirect('customer:login')



from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import DateField, Q
from django.db.models.functions import Cast
from .models import Customer, Order
from seller.models import Product, LiveStream
from django.shortcuts import render
from decouple import config

def home_view(request):
    today = timezone.now().date().isoformat()
    products = Product.objects.filter(is_bulk=False).annotate(
        sell_date=Cast('sell_date_time', output_field=DateField())
    ).order_by('sell_date_time')
    
    if request.session.get('customer_id'):
        user = Customer.objects.get(phone=request.session.get('customer_id'))
        
        product_data = []
        for product in products:
            product.update_available_weight()  # Ensure latest data
            price = product.seller.prices.first() if product.seller else None
            days_until_sale = product.get_days_diff() + 1
            discounted_price = price.get_discounted_price(days_until_sale) if price else None
            discount_percentage = price.get_discount_percentage(days_until_sale) if price else 0
            product_data.append({
                'product': product,
                'price': price,
                'days_until_sale': days_until_sale,
                'discounted_price': discounted_price,
                'discount_percentage': discount_percentage,
                'booking_percentage': product.get_booking_percentage(),
                'is_fully_booked': product.is_fully_booked(),
                'available_weight': product.available_weight,
            })
        
        live_streams = LiveStream.objects.filter(status='live').filter(
            Q(product__is_bulk=False) |
            Q(product__is_bulk=True, product__orderitem__order__customer=user)
        ).distinct()
        api_key = config('GOOGLE_MAPS_API_KEY')
        
        return render(request, 'customer/home.html', {
            'products': product_data,
            'today': today,
            'user': user,
            'live_streams': live_streams,
            'google_maps_api_key': api_key,
        })
    else:
        return redirect('customer:login')

def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    today = timezone.now().date()
    is_today = product.sell_date_time.date() == today
    # Check if the product is live
    live_stream = LiveStream.objects.filter(product=product, status='live').first()
    booking_percentage= product.get_booking_percentage(),
    price = product.seller.prices.first() if product.seller else None
    days_until_sale = product.get_days_diff() + 1
    discounted_price = price.get_discounted_price(days_until_sale) if price else None
    discount_percentage = price.get_discount_percentage(days_until_sale) if price else 0
    
    context = {
        'product': product,
        'is_today': is_today,
        'live_stream': live_stream,
        'booking_percentage': product.get_booking_percentage(),
        'price': price,
        'days_until_sale': days_until_sale,
        'discounted_price': discounted_price,
        'discount_percentage': discount_percentage,
        
    }
    return render(request, 'customer/product_detail.html', context)

# def seller_orders(request):
#     # Get orders containing products from this seller
#     order_items = OrderItem.objects.filter(
#         seller__user=request.user  # Assuming you have seller-user linking
#     ).select_related('order', 'product')
#     return render(request, 'seller/orders.html', {'order_items': order_items})
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from datetime import date


def buy_now(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    customer = get_object_or_404(Customer, phone=request.session.get('customer_id'))
    user = customer
    if not all([customer.street_address, customer.city, customer.state, customer.postal_code]):
        messages.error(request, "Please update your shipping address before placing an order.")
        return redirect('customer:update_address')
    
    product.update_available_weight()
    if product.is_fully_booked():
        messages.error(request, "This product is fully booked!")
        return redirect('customer:home')
    
    today = date.today()
    days_until_sale = (product.sell_date_time.date() - today).days + 1
    price_entry = product.seller.prices.first()
    
    current_price = price_entry.get_discounted_price(days_until_sale) if price_entry else None
    discount_percentage = price_entry.get_discount_percentage(days_until_sale) if price_entry else 0

    if request.method == 'POST':
        form = OrderForm(request.POST, product=product, customer=customer)
        if form.is_valid():
            quantity_in_kg = form.cleaned_data['quantity_in_kg']
            if quantity_in_kg > product.available_weight:
                messages.error(request, f"Only {product.available_weight} kg available!")
                return render(request, 'customer/checkout.html', {
                    'form': form,
                    'product': product,
                    'current_price': current_price,
                    'customer': customer,
                    'available_weight': product.available_weight,
                })
            
            estimated_total = current_price * quantity_in_kg if current_price else 0
            shipping_address = f"{customer.street_address}, {customer.city}, {customer.state} - {customer.postal_code}"
            order = Order.objects.create(
                customer=customer,
                total_price=estimated_total,
                shipping_address=shipping_address,
                status='P',
                is_bulk_order=False,
                latitude=customer.latitude,
                longitude=customer.longitude
            )
            
            OrderItem.objects.create(
                order=order,
                product=product,
                seller=product.seller,
                quantity=quantity_in_kg,
                discount_percentage=discount_percentage,
                price=current_price,
                item_status='P'
            )
            
            messages.success(request, "Order placed successfully!")
            return redirect('customer:orders')
        else:
            print(f"Form errors: {form.errors}")
    else:
        form = OrderForm(product=product, customer=customer)

    return render(request, 'customer/checkout.html', {
        'form': form,
        'product': product,
        'current_price': current_price,
        'customer': customer,
        'available_weight': product.available_weight,
        'user': user,
    })

def update_address(request):
    if not request.session.get('customer_id'):
        return redirect('customer:login')
        
    user = Customer.objects.get(phone=request.session.get('customer_id'))
    
    if request.method == 'POST':
        try:
            street_address = request.POST.get('street_address')
            city = request.POST.get('city')
            state = request.POST.get('state')
            postal_code = request.POST.get('postal_code')
            latitude = request.POST.get('latitude')
            longitude = request.POST.get('longitude')
            
            user.street_address = street_address
            user.city = city
            user.state = state
            user.postal_code = postal_code
            user.latitude = float(latitude) if latitude else None
            user.longitude = float(longitude) if longitude else None
            user.save()
            
            messages.success(request, 'Address updated successfully!')
            return redirect(request.META.get('HTTP_REFERER', 'customer:home'))
            
        except Exception as e:
            messages.error(request, f'Error updating address: {str(e)}')
            return redirect(request.META.get('HTTP_REFERER', 'customer:home'))
            
    return render(request, 'customer/home.html', {'user': user})

    
def customer_orders(request):
    if not request.session.get('customer_id'):
        return redirect('customer:login')
    customer_id = request.session.get('customer_id')
    user = Customer.objects.get(phone=request.session.get('customer_id'))
    # Reverse order: newest first (down to up)
    orders = Order.objects.filter(customer__phone=customer_id).order_by('-created_at')
    return render(request, 'customer/orders.html', {'orders': orders,'user': user,})





def order_list(request):
    orders = Order.objects.all()  # Adjust filtering if needed
    return render(request, 'customer/orders.html', {'orders': orders})

def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'customer/order_detail.html', {'order': order})

def cancel_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    if request.method == 'POST':
        if not order.can_be_modified():
            messages.error(request, "This order cannot be cancelled.")
            return redirect('customer:orders')
        try:
            order.cancel_by_customer()
            messages.success(request, "Your order has been cancelled successfully.")
        except Exception as e:
            messages.error(request, "An error occurred while cancelling the order.")
            return redirect('customer:orders')
        return redirect('customer:orders')
    return redirect('customer:orders')




def watch_stream(request, stream_key):
    try:
        stream = get_object_or_404(LiveStream, stream_key=stream_key)
        stream.increment_viewers()
        status = stream.status
        return render(request, 'customer/watch.html', {
            'stream': stream,
            'stream_key': stream_key,
            'status':status
        })
    except Exception as e:
        print(f"Error: {str(e)}")
        return HttpResponseServerError("An error occurred. Please try again later.")



from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import BulkOrderRequest, BulkOrderSellerResponse, Order, Customer
from seller.models import Seller
from .forms import BulkOrderRequestForm  # Import the new form




def create_bulk_order(request):
    customer_id = request.session.get('customer_id')
    if not customer_id:
        messages.error(request, "Please log in as a customer to create a bulk order.")
        return redirect('customer:login')

    customer = get_object_or_404(Customer, phone=customer_id)
    if request.method == 'POST':
        form = BulkOrderRequestForm(request.POST)
        if form.is_valid():
            bulk_request = form.save(commit=False)
            bulk_request.customer = customer
            bulk_request.save()
            messages.success(request, "Bulk order request created successfully!")
            return redirect('customer:customer_bulk_order_list')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = BulkOrderRequestForm()

    return render(request, 'customer/bulk_order_create.html', {'form': form})



from django.db import transaction

def bulk_order_list(request):
    customer_id = request.session.get('customer_id')
    if not customer_id:
        messages.error(request, "Please log in as a customer to view your bulk orders.")
        return redirect('customer:login')

    customer = get_object_or_404(Customer, phone=customer_id)
    bulk_requests = BulkOrderRequest.objects.filter(customer=customer)

    if request.method == 'POST':
        request_id = request.POST.get('request_id')
        action = request.POST.get('action')
        bulk_request = get_object_or_404(BulkOrderRequest, id=request_id, customer=customer)

        if action == 'cancel':
            if bulk_request.status in ['P', 'S']:
                bulk_request.cancel()
                messages.success(request, f"Bulk order request #{request_id} cancelled successfully!")
            else:
                messages.error(request, "Cannot cancel this request as it is already confirmed or cancelled.")
        elif action == 'confirm':  # Explicitly name the action for clarity
            if bulk_request.status != 'P':
                messages.error(request, "This bulk order request is no longer open for selection.")
            else:
                response_id = request.POST.get('response_id')
                if not response_id:
                    messages.error(request, "Please select a seller response to confirm.")
                else:
                    with transaction.atomic():
                        response = get_object_or_404(BulkOrderSellerResponse, id=response_id, bulk_request=bulk_request)
                        response.is_selected = True
                        response.save()
                        bulk_request.status = 'S'
                        bulk_request.save()
                        order = Order.create_from_bulk_request(bulk_request, response)
                        messages.success(request, f"Order #{order.id} confirmed with {response.seller.business_name}!")
        else:
            messages.error(request, "Invalid action specified.")

        return redirect('customer:customer_bulk_order_list')

    return render(request, 'customer/bulk_order_list.html', {'bulk_requests': bulk_requests})