from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.hashers import check_password
from django.db.models import Sum
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from datetime import date, timedelta
from django.urls import reverse
from decimal import Decimal
from seller.models import Seller, Product, Price, LiveStream
from customer.models import Order, OrderItem, BulkOrderRequest, BulkOrderSellerResponse  # Consolidated imports
from .forms import SellerRegistrationForm, SellerLoginForm, ProductForm, PriceForm, OrderItemStatusForm, StreamStatusForm, UpdateProductForm,SellerProfileUpdateForm,SellerLocationUpdateForm
import logging

from django.shortcuts import render
from django.http import JsonResponse
from django.template.loader import render_to_string  # Add this import


logger = logging.getLogger('seller')

def home(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('seller:seller_login')
    
    try:
        logger.info(f"Home page loaded for seller_id: {seller_id}")
        seller = Seller.objects.get(id=seller_id)
        return render(request, 'seller/home.html', {
            'seller': seller,
        })
    except Seller.DoesNotExist:
        messages.error(request, "Seller not found")
        return redirect('seller:login')

# View to load orders section
def get_profile(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)

    try:
        seller = Seller.objects.get(id=seller_id)
       
        
        html = render_to_string('seller/sections/profile.html', {
            'seller': seller,
        }, request=request)
        return JsonResponse({'success': True, 'html': html})
    except Seller.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Seller not found'}, status=404)

def get_orders(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)

    try:
        seller = Seller.objects.get(id=seller_id)
        orders = Order.objects.filter(items__seller=seller)
        order_count = orders.count()
        
        html = render_to_string('seller/sections/orders.html', {
            'orders': orders,
            'order_count': order_count,
        }, request=request)
        return JsonResponse({'success': True, 'html': html})
    except Seller.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Seller not found'}, status=404)

# View to load scheduled streams section
def get_scheduled_streams(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)

    try:
        seller = Seller.objects.get(id=seller_id)
        streams = LiveStream.objects.filter(product__seller=seller, status='scheduled')
        
        html = render_to_string('seller/sections/scheduled_streams.html', {
            'scheduled_streams': streams,
        }, request=request)
        return JsonResponse({'success': True, 'html': html})
    except Seller.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Seller not found'}, status=404)

# View to load live streams section
def get_live_streams(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)

    try:
        seller = Seller.objects.get(id=seller_id)
        streams = LiveStream.objects.filter(product__seller=seller, status='live')
        
        html = render_to_string('seller/sections/live_streams.html', {
            'live_streams': streams,
        }, request=request)
        return JsonResponse({'success': True, 'html': html})
    except Seller.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Seller not found'}, status=404)

# View to load ended streams section
def get_ended_streams(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)

    try:
        seller = Seller.objects.get(id=seller_id)
        streams = LiveStream.objects.filter(product__seller=seller, status='ended')
        
        html = render_to_string('seller/sections/ended_streams.html', {
            'ended_streams': streams,
        }, request=request)
        return JsonResponse({'success': True, 'html': html})
    except Seller.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Seller not found'}, status=404)

# View to load products section
def get_products(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)

    try:
        seller = Seller.objects.get(id=seller_id)
        products = Product.objects.filter(seller=seller)
        product_count = products.count()
        
        html = render_to_string('seller/sections/products.html', {
            'products': products,
            'product_count': product_count,
        }, request=request)
        return JsonResponse({'success': True, 'html': html})
    except Seller.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Seller not found'}, status=404)

# def seller_register(request):
#     if request.session.get('seller_id'):
#         return redirect('seller:home')
#     elif request.session.get('customer_id'):
#         return redirect('customer:home')

#     if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
#         form = SellerRegistrationForm(request.POST, request.FILES)
#         if form.is_valid():
#             seller = form.save()
#             return JsonResponse({
#                 'success': True,
#                 'message': f"Welcome, {seller.first_name}! Registration successful.",
#                 'redirect': reverse('seller:home')
#             })
#         else:
#             errors = form.errors.as_json()
#             return JsonResponse({'success': False, 'message': 'Please correct the errors below.', 'errors': errors}, status=400)
    
#     seller_form = SellerRegistrationForm()  # Form for seller registration
#     customer_form = RegisterForm()  # Form for customer registration
#     products = Product.objects.all()
#     return render(request, 'home.html', {'seller_form': seller_form, 'customer_form': customer_form, 'products': products})


def seller_register(request):
    if request.method == 'POST':
        form = SellerRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            seller = form.save()
            messages.success(request, "Registration successful! Please log in.")
            return redirect('seller:seller_login')
        else:
            print("Form errors:", form.errors)  # Debug: Print field-specific errors
            print("Non-field errors:", form.non_field_errors())  # Debug: Print non-field errors
            messages.error(request, "Please correct the errors below.")
    else:
        form = SellerRegistrationForm()
    
    return render(request, 'seller/register.html', {'form': form})

# seller/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from .forms import SellerProfileUpdateForm
import json
# seller/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from .forms import SellerProfileUpdateForm
import json

def profile_section(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)

    seller = get_object_or_404(Seller, id=seller_id)
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        html = render_to_string('seller/sections/profile_section.html', {
            'seller': seller,
        }, request=request)
        return JsonResponse({'success': True, 'html': html})

    return redirect('seller:home')
def update_profile(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)
        messages.error(request, "Please log in as a seller to update your profile.")
        return redirect('seller:seller_login')

    seller = get_object_or_404(Seller, id=seller_id)

    if request.method == 'POST':
        form = SellerProfileUpdateForm(request.POST, request.FILES, instance=seller)
        if form.is_valid():
            form.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Profile updated successfully'})
            messages.success(request, "Profile updated successfully!")
            return redirect('seller:home')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                errors = {field: error for field, error in form.errors.items()}
                return JsonResponse({'success': False, 'errors': errors}, status=400)
            messages.error(request, "Please correct the errors below.")
            return redirect('seller:home')
    else:
        form = SellerProfileUpdateForm(instance=seller)
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            html = render_to_string('seller/sections/update_profile_form.html', {
                'form': form,
            }, request=request)
            return JsonResponse({'success': True, 'html': html})
        return redirect('seller:profile_section')
    
def update_location(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)
        messages.error(request, "Please log in as a seller to update your location.")
        return redirect('seller:seller_login')

    seller = get_object_or_404(Seller, id=seller_id)

    if request.method == 'POST':
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            logger.debug(f"POST data received: {request.POST}")  # Log incoming data
            form = SellerLocationUpdateForm(request.POST, instance=seller)
            if form.is_valid():
                form.save()
                logger.info(f"Location updated successfully for seller {seller_id}")
                return JsonResponse({'success': True, 'message': 'Location updated successfully'})
            else:
                errors = {field: error[0] for field, error in form.errors.items()}
                logger.warning(f"Form validation failed: {errors}")
                return JsonResponse({'success': False, 'errors': errors}, status=400)
        else:
            form = SellerLocationUpdateForm(request.POST, instance=seller)
            if form.is_valid():
                form.save()
                messages.success(request, "Location updated successfully!")
                return redirect('seller:profile_section')
            else:
                messages.error(request, "Please correct the errors below.")
                return redirect('seller:profile_section')
    else:
        form = SellerLocationUpdateForm(instance=seller)
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            html = render_to_string('seller/sections/update_location_form.html', {
                'form': form,
            }, request=request)
            return JsonResponse({'success': True, 'html': html})
        return redirect('seller:profile_section')


def add_product(request):
    seller_id = request.session.get('seller_id')
    
    if not seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'You must be logged in as a seller to add a product.'})
        messages.error(request, "You must be logged in as a seller to add a product.")
        return redirect('seller:seller_login')

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            try:
                product.seller = Seller.objects.get(id=seller_id)
                product.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'success': True})
                messages.success(request, "Product added successfully!")
                return redirect('seller:home')
            except Seller.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'success': False, 'error': 'Invalid seller account.'})
                messages.error(request, "Invalid seller account.")
                return redirect('seller:seller_login')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': 'Invalid form data.'})
    else:
        form = ProductForm()
    return render(request, 'seller/add_product.html', {'form': form})

def seller_login(request):
    if request.session.get('customer_id'):
        return redirect('customer:home')
    elif request.session.get('seller_id'):
        return redirect('seller:home')

    if request.method == 'POST':
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            username = request.POST.get('username')
            password = request.POST.get('password')

            try:
                seller = Seller.objects.get(username=username)
                if check_password(password, seller.password):
                    request.session['seller_id'] = seller.id
                    request.session.modified = True
                    return JsonResponse({
                        'success': True,
                        'message': f"Welcome, {seller.username}!",
                        'redirect': reverse('seller:home')
                    })
                    
                else:
                    return JsonResponse({'success': False, 'message': 'Invalid credentials.'}, status=400)
            except Seller.DoesNotExist:
                return JsonResponse({'success': False, 'message': 'User does not exist.'}, status=400)
        else:
            form = SellerLoginForm(request.POST)
            if form.is_valid():
                username = form.cleaned_data['username']
                password = form.cleaned_data['password']
                
                try:
                    seller = Seller.objects.get(username=username)
                    if check_password(password, seller.password):
                        request.session['seller_id'] = seller.id
                        request.session.modified = True
                        return redirect('seller:home')
                    else:
                        messages.error(request, 'Invalid credentials')
                except Seller.DoesNotExist:
                    messages.error(request, 'User does not exist')
            return render(request, 'seller/login.html', {'form': form})

    if 'seller_id' in request.session:
        del request.session['seller_id']
    return render(request, 'home.html', {'form': SellerLoginForm()})

# seller/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages
from .models import Seller, SellerPasswordResetToken
from .forms import ForgotPasswordForm, ResetPasswordForm  # You'll need to create these forms

def seller_forgot_password(request):
    if request.method == "POST":
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                seller = Seller.objects.get(email=email)
                token = SellerPasswordResetToken.objects.create(seller=seller)
                
                reset_url = request.build_absolute_uri(
                    reverse('seller:reset_password', kwargs={'token': str(token.token)})
                )
                
                subject = "Password Reset Request"
                message = f"""
                Hello {seller.first_name} {seller.last_name},
                
                You requested a password reset for your seller account. Click the link below to reset your password:
                {reset_url}
                
                This link will expire in 24 hours.
                
                If you didn't request this, please ignore this email.
                """
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [seller.email],
                    fail_silently=False,
                )
                
                messages.success(request, "A password reset link has been sent to your email.")
                return render(request, 'seller/forgot_password_success.html')
            except Seller.DoesNotExist:
                form.add_error('email', 'No seller account found with this email')
                messages.error(request, "No seller account found with this email.")
    else:
        form = ForgotPasswordForm()
    
    return render(request, 'seller/forgot_password.html', {'form': form})

def seller_reset_password(request, token):
    try:
        reset_token = get_object_or_404(SellerPasswordResetToken, token=token)
        validlink = reset_token.is_valid()
    except ValueError:
        validlink = False
        reset_token = None

    if request.method == "POST" and validlink:
        form = ResetPasswordForm(request.POST)
        if form.is_valid():
            seller = reset_token.seller
            seller.set_password(form.cleaned_data['new_password'])
            seller.save()
            
            reset_token.is_used = True
            reset_token.save()
            
            messages.success(request, "Your password has been reset successfully. Please log in.")
            return redirect('seller:login')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ResetPasswordForm()

    if not validlink:
        messages.error(request, "The password reset link is invalid or has expired.")

    return render(request, 'seller/reset_password.html', {
        'form': form,
        'validlink': validlink
    })


def logout(request):
    if 'seller_id' in request.session:
        del request.session['seller_id']
    return redirect('home')


def delete_product(request, product_id):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        messages.error(request, "You must be logged in as a seller to delete products.")
        return redirect('seller:seller_login')

    product = get_object_or_404(Product, id=product_id)
    if product.seller.id == seller_id:
        product.delete()
        messages.success(request, "Product deleted successfully.")
    else:
        messages.error(request, "You do not have permission to delete this product.")
    return redirect('seller:home')


# seller/views.py
# ... (existing imports remain the same)
from .models import BankAccount  # Add this to your imports
from .forms import BankAccountForm  # Add this to your forms import

# View to list and manage bank accounts
def manage_bank_accounts(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)
        messages.error(request, "Please log in as a seller to manage bank accounts.")
        return redirect('seller:seller_login')

    try:
        seller = Seller.objects.get(id=seller_id)
        bank_accounts = seller.bank_accounts.all()
        
        context = {
            'seller': seller,
            'bank_accounts': bank_accounts,
        }
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            html = render_to_string('seller/sections/bank_accounts.html', context, request=request)
            return JsonResponse({'success': True, 'html': html})
        
        return render(request, 'seller/manage_bank_accounts.html', context)
        
    except Seller.DoesNotExist:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Seller not found'}, status=404)
        messages.error(request, "Seller not found")
        return redirect('seller:seller_login')
# View to add a new bank account 

def add_bank_account(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Please log in as a seller to add a bank account.'})
        messages.error(request, "Please log in as a seller to add a bank account.")
        return redirect('seller:seller_login')

    try:
        seller = Seller.objects.get(id=seller_id)
    except Seller.DoesNotExist:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Seller not found'})
        messages.error(request, "Seller not found")
        return redirect('seller:seller_login')

    if request.method == 'POST':
        form = BankAccountForm(request.POST)
        if form.is_valid():
            bank_account = form.save(commit=False)
            bank_account.seller = seller
            bank_account.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'redirect_url': reverse('seller:manage_bank_accounts')})
            messages.success(request, "Bank account added successfully!")
            return redirect('seller:manage_bank_accounts')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': 'Invalid form data'})
    else:
        form = BankAccountForm()

    return render(request, 'seller/add_bank_account.html', {'form': form, 'seller': seller})

# View to update an existing bank account
def update_bank_account(request, account_id):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Please log in as a seller to update bank accounts.'})
        messages.error(request, "Please log in as a seller to update bank accounts.")
        return redirect('seller:seller_login')

    bank_account = get_object_or_404(BankAccount, id=account_id)
    if bank_account.seller.id != seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'You do not have permission to update this bank account.'})
        messages.error(request, "You do not have permission to update this bank account.")
        return redirect('seller:manage_bank_accounts')

    if request.method == 'POST':
        form = BankAccountForm(request.POST, instance=bank_account)
        if form.is_valid():
            form.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'redirect_url': reverse('seller:manage_bank_accounts')})
            messages.success(request, "Bank account updated successfully!")
            return redirect('seller:manage_bank_accounts')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': 'Invalid form data'})
    else:
        form = BankAccountForm(instance=bank_account)

    return render(request, 'seller/update_bank_account.html', {
        'form': form,
        'bank_account': bank_account,
    })

# View to delete a bank account
def delete_bank_account(request, account_id):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        messages.error(request, "Please log in as a seller to delete bank accounts.")
        return redirect('seller:seller_login')

    bank_account = get_object_or_404(BankAccount, id=account_id)
    if bank_account.seller.id != seller_id:
        messages.error(request, "You do not have permission to delete this bank account.")
        return redirect('seller:manage_bank_accounts')

    if request.method == 'POST':
        bank_account.delete()
        messages.success(request, "Bank account deleted successfully!")
        return redirect('seller:manage_bank_accounts')

    return render(request, 'seller/delete_bank_account.html', {'bank_account': bank_account})

# View to set a bank account as primary
def set_primary_bank_account(request, account_id):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Please log in as a seller to set primary account.'})
        messages.error(request, "Please log in as a seller to set primary account.")
        return redirect('seller:seller_login')

    bank_account = get_object_or_404(BankAccount, id=account_id)
    if bank_account.seller.id != seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'You do not have permission to modify this bank account.'})
        messages.error(request, "You do not have permission to modify this bank account.")
        return redirect('seller:manage_bank_accounts')

    if request.method == 'POST':
        bank_account.is_primary = True
        bank_account.save()  # This will automatically unset other primary accounts due to model logic
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'redirect_url': reverse('seller:manage_bank_accounts')})
        messages.success(request, "Bank account set as primary successfully!")
        return redirect('seller:manage_bank_accounts')

    return render(request, 'seller/set_primary_bank_account.html', {'bank_account': bank_account})

# ... (rest of your existing views remain unchanged)


def update_product(request, product_id):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'You must be logged in as a seller to update products.'})
        messages.error(request, "You must be logged in as a seller to update products.")
        return redirect('seller:seller_login')

    product = get_object_or_404(Product, id=product_id)
    if product.seller.id != seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'You do not have permission to update this product.'})
        messages.error(request, "You do not have permission to update this product.")
        return redirect('seller:home')

    if request.method == 'POST':
        form = UpdateProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True})
            messages.success(request, "Product updated successfully.")
            return redirect('seller:home')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': 'Invalid form data.'})
    else:
        form = ProductForm(instance=product)
    return render(request, 'seller/update_product.html', {'form': form, 'product': product})


def manage_prices(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)
        messages.error(request, "Please log in as a seller to manage prices.")
        return redirect('seller:seller_login')
    
    try:
        seller = Seller.objects.get(id=seller_id)
        price, created = Price.objects.get_or_create(seller=seller)
    except Seller.DoesNotExist:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Seller not found'}, status=404)
        messages.error(request, "Seller not found")
        return redirect('seller:seller_login')

    if request.method == 'POST':
        form = PriceForm(request.POST, instance=price)
        if form.is_valid():
            price = form.save(commit=False)
            price.seller = seller
            price.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Prices updated successfully!'})
            messages.success(request, "Prices updated successfully!")
            return redirect('seller:home')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                context = {
                    'form': form,
                    'day_fields': [],  # Will be populated below
                    'seller': seller
                }
                today = date.today()
                dates = [today + timedelta(days=i) for i in range(20)]
                for i in range(1, 21):
                    field_name = f'day{i}'
                    the_date = dates[i-1]
                    label = "Today" if i == 1 else "Tomorrow" if i == 2 else the_date.strftime('%d %b %Y')
                    context['day_fields'].append({
                        'field': form[field_name],
                        'label': label
                    })
                html = render_to_string('seller/manage_prices.html', context, request=request)
                return JsonResponse({
                    'success': False,
                    'html': html,
                    'errors': form.errors
                })
            messages.error(request, "Please correct the errors below.")
    else:
        form = PriceForm(instance=price)
        today = date.today()
        dates = [today + timedelta(days=i) for i in range(20)]
        day_fields = []
        for i in range(1, 21):
            field_name = f'day{i}'
            the_date = dates[i-1]
            label = "Today" if i == 1 else "Tomorrow" if i == 2 else the_date.strftime('%d %b %Y')
            day_fields.append({
                'field': form[field_name],
                'label': label
            })

    context = {
        'form': form,
        'day_fields': day_fields,
        'seller': seller
    }

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        html = render_to_string('seller/sections/price.html', context, request=request)
        return JsonResponse({'success': True, 'html': html})

    return render(request, 'seller/manage_prices.html', context)

def update_item_status(request, item_id):
    item = get_object_or_404(OrderItem, id=item_id)
    
    if request.method == 'POST':
        form = OrderItemStatusForm(request.POST, instance=item)
        if form.is_valid():
            if not item.order.can_be_modified():
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'success': False, 'error': 'Order is already cancelled and cannot be modified'})
                messages.error(request, "Cannot update item: Order is already cancelled")
                return redirect('seller:home')

            new_status = form.cleaned_data['item_status']
            if new_status == 'X':
                item.order.cancel_by_seller()
                messages.success(request, "Order has been cancelled by seller")
            else:
                form.save()
                if new_status == 'C':
                    price_entry = item.seller.prices.first()
                    if price_entry and price_entry.current_price and item.discount_percentage is not None:
                        discount_factor = 1 - (item.discount_percentage / 100)
                        item.price = (price_entry.current_price * discount_factor).quantize(Decimal('0.01'))
                        item.save()
                        order = item.order
                        order.total_price = sum(
                            i.price * i.quantity for i in order.items.all() if i.price is not None
                        )
                        order.save()
                if item.order.items.filter(item_status='P').exists():
                    item.order.status = 'P'
                else:
                    item.order.status = 'D'
                item.order.save()

            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'new_status': item.get_item_status_display(),
                })
            return redirect('seller:home')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': 'Invalid form data'})
    else:
        form = OrderItemStatusForm(initial={'item_status': item.item_status})
    return render(request, 'seller/update_status.html', {'form': form, 'item': item})


def process_product(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        form = StreamStatusForm(request.POST)
        if form.is_valid():
            status = form.cleaned_data['status']
            scheduled_time = form.cleaned_data['scheduled_time']
            
            livestream, created = LiveStream.objects.get_or_create(product=product)
            livestream.status = status
            
            if status == 'scheduled':
                if not scheduled_time:
                    form.add_error('scheduled_time', 'Scheduled time is required for scheduled streams.')
                    return render(request, 'seller/process_product.html', {'form': form, 'product': product})
                livestream.scheduled_start = scheduled_time
                livestream.save()
            elif status == 'live':
                livestream.actual_start = timezone.now()
                livestream.stream_key = livestream.generate_stream_key()
            
            if status == 'live':
                return render(request, 'seller/live_page.html', {'livestream': livestream})
            else:
                return redirect('seller:home')
    else:
        form = StreamStatusForm()
    return render(request, 'seller/process_product.html', {'form': form, 'product': product})




def live_page(request, livestream_id):
    if request.method == 'POST':
        livestream = get_object_or_404(LiveStream, id=livestream_id)
        # Fetch orders for the product associated with the livestream
        orders = Order.objects.filter(
            items__product=livestream.product,
            items__seller=livestream.product.seller
        ).distinct()
        return render(request, 'seller/live_page.html', {
            'livestream': livestream,
            'orders': orders,
            'order_count': orders.count()
        })
    return redirect('seller:home')


def start_live(request, livestream_id):
    if request.method == 'POST':
        livestream = get_object_or_404(LiveStream, id=livestream_id)
        livestream.status = 'live'
        livestream.actual_start = timezone.now()
        livestream.save()
        data = {
            "status": livestream.status,
            "actual_start": livestream.actual_start.strftime("%Y-%m-%d %H:%M:%S"),
        }
        return JsonResponse(data)
    return JsonResponse({"error": "Invalid request"}, status=400)


def stop_live(request, livestream_id):
    if request.method == 'POST':
        livestream = get_object_or_404(LiveStream, id=livestream_id)
        livestream.status = 'ended'
        livestream.actual_end = timezone.now()
        livestream.save()
        return JsonResponse({'redirect_url': reverse('seller:home')})
    return JsonResponse({'error': 'Invalid request'}, status=400)


# Bulk order views (corrected and consolidated imports)
def bulk_order_list(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        messages.error(request, "Please log in as a seller to view bulk orders.")
        return redirect('seller:seller_login')

    seller = get_object_or_404(Seller, id=seller_id)
    bulk_requests = BulkOrderRequest.objects.filter(
        status='P', order_confirmation_date__gt=timezone.now()
    ).exclude(seller_responses__seller=seller)
    
    return render(request, 'seller/bulk_order_list.html', {'bulk_requests': bulk_requests})


def respond_to_bulk_order(request, request_id):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        messages.error(request, "Please log in as a seller to respond to bulk orders.")
        return redirect('seller:seller_login')

    bulk_request = get_object_or_404(BulkOrderRequest, id=request_id, status='P')
    seller = get_object_or_404(Seller, id=seller_id)

    if request.method == 'POST':
        proposed_price = request.POST.get('proposed_price')

        try:
            BulkOrderSellerResponse.objects.create(
                bulk_request=bulk_request,
                seller=seller,
                proposed_price=Decimal(proposed_price),
                can_fulfill=True  # Hardcode to True since response implies ability to fulfill
            )
            messages.success(request, "Response submitted successfully!")
            return redirect('seller:seller_bulk_order_list')
        except Exception as e:
            messages.error(request, f"Error submitting response: {str(e)}")

    return render(request, 'seller/bulk_order_respond.html', {'bulk_request': bulk_request})