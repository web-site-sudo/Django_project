from django.shortcuts import render, redirect , get_object_or_404
from django.contrib import messages
from seller.models import Seller, Product, Price,LiveStream
from customer.models import Order
from django.contrib.auth.hashers import check_password
from .forms import SellerRegistrationForm, SellerLoginForm, ProductForm, PriceForm, OrderItemStatusForm, StreamStatusForm, UpdateProductForm
from customer.models import OrderItem
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db.models import Sum
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import date, timedelta
from django.http import JsonResponse
from django.urls import reverse
import json

# @login_required(login_url='/seller/seller_login/')
# def home(request):
#     seller_id = request.session.get('seller_id')
#     try:
#         # Get the logged-in user's seller data
#         seller = Seller.objects.get(id=seller_id)  
#         product_count = Product.objects.filter(seller=seller).count()  
#         products = Product.objects.filter(seller=seller)

#     except Seller.DoesNotExist:

#         seller = None  # Handle case if seller does not exist for the user

#         product_count = 0


#     return render(request, 'seller/home.html', {'seller': seller, 'product_count': product_count, 'products': products})


def home(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('seller:seller_login')
    
    try:
        seller = Seller.objects.get(id=seller_id)
        products = Product.objects.filter(seller=seller)
        product_count = products.count()
        orders = Order.objects.filter(items__seller=seller)
        order_count = orders.count()
        
        streams = LiveStream.objects.filter(product__seller=seller)
        scheduled_streams = streams.filter(status='scheduled')
        live_streams = streams.filter(status='live')
        ended_streams = streams.filter(status='ended')

        return render(request, 'seller/home.html', {
            'seller': seller,
            'products': products,
            'product_count': product_count,
            'orders': orders,
            'order_count': order_count,
            'scheduled_streams': scheduled_streams,
            'live_streams': live_streams,
            'ended_streams': ended_streams
        })
    except Seller.DoesNotExist:
        messages.error(request, "Seller not found")
        return redirect('seller:seller_login')
    

   





def seller_register(request):
    if request.method == "POST":

        form = SellerRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()  # This will save the seller with the hashed password
            messages.success(request, "Registration successful! Please log in.")
            return redirect('home')  # Redirect to login page after registration
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = SellerRegistrationForm()

    return render(request, 'seller/register.html', {'form': form})






# def add_product(request):
#     seller_id = request.session.get('seller_id')
#     if request.method == 'POST':
#         form = ProductForm(request.POST, request.FILES)
#         if form.is_valid():
#             product = form.save(commit=False)
#             product.seller = Seller.objects.get(id=seller_id)
#             product.save()
#             return redirect('seller:home')  # Redirect to seller home page after adding the product
#     else:

#         form = ProductForm()
#     return render(request, 'seller/add_product.html', {'form': form})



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









# def seller_login(request):
#     if request.method == 'POST':
#         form = SellerLoginForm(request.POST)
#         if form.is_valid():
#             username = form.cleaned_data['username']
#             password = form.cleaned_data['password']
            
#             try:
#                 seller = Seller.objects.get(username=username)
#                 if check_password(password, seller.password):  # Use hasher directly
#                     request.session['seller_id'] = seller.id
#                     # messages.success(request, 'Login successful!')
                    
#                     return redirect('seller:home')
#                 else:
#                     messages.error(request, 'Invalid credentials')
#             except Seller.DoesNotExist:
#                 messages.error(request, 'User does not exist')

#     else:
#         form = SellerLoginForm()
    
#     return render(request, 'seller/login.html', {'form': form})

# def logout(request):
#     return render(request, 'home.html')


def seller_login(request):
    if request.method == 'POST':
        form = SellerLoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            
            try:
                seller = Seller.objects.get(username=username)
                if check_password(password, seller.password):
                    request.session['seller_id'] = seller.id
                    request.session.modified = True  # Force session save
                    return redirect('seller:home')
                else:
                    messages.error(request, 'Invalid credentials')
            except Seller.DoesNotExist:
                messages.error(request, 'User does not exist')
        return render(request, 'seller/login.html', {'form': form})
    
    # Clear session when accessing login page
    if 'seller_id' in request.session:
        del request.session['seller_id']
    return render(request, 'seller/login.html', {'form': SellerLoginForm()})

def logout(request):
    if 'seller_id' in request.session:
        del request.session['seller_id']
    return redirect('home')  # Redirect to your main home page



# @login_required
# def delete_product(request, product_id):
#     # Get the product instance
#     product = get_object_or_404(Product, id=product_id)
#     seller_id = request.session.get('seller_id')
#     # Check if the current user is the seller of the product
#     if product.seller.id == seller_id:
#         # Delete the product
#         product.delete()
#         # Redirect back to the home page or product listing
#         return redirect('seller:home')



#     else:
#         # Handle the case where the user is not the seller of the product
#         return redirect('seller:home')  # Or show an error message



def delete_product(request, product_id):
    # Check if seller is logged in
    seller_id = request.session.get('seller_id')
    if not seller_id:
        messages.error(request, "You must be logged in as a seller to delete products.")
        return redirect('seller:seller_login')

    # Get the product instance
    product = get_object_or_404(Product, id=product_id)

    # Check if the logged-in seller owns this product
    if product.seller.id == seller_id:
        product.delete()
        messages.success(request, "Product deleted successfully.")
    else:
        messages.error(request, "You do not have permission to delete this product.")

    return redirect('seller:home')  # Redirect to home after deletion attempt








# @login_required
# def update_product(request, product_id):
#     # Get the product instance
#     product = get_object_or_404(Product, id=product_id)
#     seller_id = request.session.get('seller_id')
#     # Check if the current user is the seller of the product
#     if product.seller.id != seller_id:
#         return redirect('seller:home')  # Or show an error message


#     if request.method == 'POST':
#         form = ProductForm(request.POST, request.FILES, instance=product)
#         if form.is_valid():
#             form.save()  # Save the updated product
#             return redirect('seller:home')  # Redirect to home or product list
#     else:
#         form = ProductForm(instance=product)

#     return render(request, 'seller/update_product.html', {'form': form, 'product': product})


# def process_product(request, product_id):
#     seller_id=request.session.get('seller_id')
#     if not seller_id:
#         messages.error(request, "You must be logged in as a seller to process products.")
#         return redirect('seller:seller_login')

#     product = get_object_or_404(Product, id=product_id)

#     if product.seller.id != seller_id:
#         messages.error(request, "You do not have permission to process this product.")
#         return redirect('seller:home')
#     return render(request, 'seller/process_product.html',{'product': product})
    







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
        return redirect('seller:seller_login')
    
    try:
        seller = Seller.objects.get(id=seller_id)
        price, created = Price.objects.get_or_create(seller=seller)
    except Seller.DoesNotExist:
        messages.error(request, "Seller not found")
        return redirect('seller:seller_login')

    if request.method == 'POST':
        form = PriceForm(request.POST, instance=price)
        if form.is_valid():
            price = form.save(commit=False)
            price.seller = seller
            price.save()
            messages.success(request, "Prices updated successfully!")
            return redirect('seller:home')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PriceForm(instance=price)
        
        # Calculate dates for the next 20 days
        today = date.today()
        dates = [today + timedelta(days=i) for i in range(20)]
        
        # Prepare day_fields with custom labels
        day_fields = []
        for i in range(1, 21):
            field_name = f'day{i}'
            the_date = dates[i-1]
            if i == 1:
                label = "Today"
            elif i == 2:
                label = "Tomorrow"
            else:
                label = the_date.strftime('%d %b %Y')  # e.g., "12 Oct 2023"
            day_fields.append({
                'field': form[field_name],
                'label': label
            })
    
    return render(request, 'seller/manage_prices.html', {
        'form': form,
        'day_fields': day_fields,
        'seller': seller
    })

from decimal import Decimal



def update_item_status(request, item_id):
    item = get_object_or_404(OrderItem, id=item_id)
    
    if request.method == 'POST':
        form = OrderItemStatusForm(request.POST, instance=item)
        if form.is_valid():
            # Check if the order can be modified (not already cancelled)
            if not item.order.can_be_modified():
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'success': False, 'error': 'Order is already cancelled and cannot be modified'})
                messages.error(request, "Cannot update item: Order is already cancelled")
                return redirect('seller:home')

            new_status = form.cleaned_data['item_status']
            
            # If the new status is "Cancelled", handle cancellation logic
            if new_status == 'X':
                # Mark the entire order as cancelled by the seller
                item.order.cancel_by_seller()
                messages.success(request, "Order has been cancelled by seller")
            else:
                # Save the item status if not cancelling
                form.save()
                
                # If confirmed, calculate and store the price
                if new_status == 'C':
                    price_entry = item.seller.prices.first()
                    if price_entry and price_entry.current_price and item.discount_percentage is not None:
                        discount_factor = 1 - (item.discount_percentage / 100)
                        item.price = (price_entry.current_price * discount_factor).quantize(Decimal('0.01'))
                        item.save()
                        # Update order total_price
                        order = item.order
                        order.total_price = sum(
                            i.price * i.quantity for i in order.items.all() if i.price is not None
                        )
                        order.save()
                
                # Update parent order status (if not cancelled)
                if item.order.items.filter(item_status='P').exists():
                    item.order.status = 'P'
                else:
                    item.order.status = 'D'  # All items processed
                item.order.save()

            # Return JSON response for AJAX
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
            
            # Create or update the LiveStream instance
            livestream, created = LiveStream.objects.get_or_create(product=product)
            livestream.status = status
            
            if status == 'scheduled':
                if not scheduled_time:
                    # Handle error: Scheduled time is required for scheduled streams
                    form.add_error('scheduled_time', 'Scheduled time is required for scheduled streams.')
                    return render(request, 'seller/process_product.html', {'form': form, 'product': product})
                livestream.scheduled_start = scheduled_time
                livestream.save()
            elif status == 'live':
                livestream.actual_start = timezone.now()
                livestream.stream_key = livestream.generate_stream_key()  # Generate stream key if not already set
            
            
            
            if status == 'live':
                # Redirect to the live page
                return render(request,'seller/live_page.html',{'livestream': livestream} )
            else:
                # Redirect to a confirmation page or product detail page
                return redirect('seller:home')
    else:
        form = StreamStatusForm()
    
    return render(request, 'seller/process_product.html', {'form': form, 'product': product})



def live_page(request, livestream_id):
    if request.method == 'POST':
        livestream = get_object_or_404(LiveStream, id=livestream_id)
        return render(request, 'seller/live_page.html', {'livestream': livestream})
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
        # Return JSON response with redirect URL
        return JsonResponse({'redirect_url': reverse('seller:home')})
    return JsonResponse({'error': 'Invalid request'}, status=400)




# def start_live(request, livestream_id):
#     if request.method == 'POST':
#         livestream = get_object_or_404(LiveStream, id=livestream_id)
#         livestream.status = 'live'
#         livestream.actual_start = timezone.now()
#         livestream.save()
#         return render(request, 'seller/live_page.html', {'livestream': livestream})
#     return redirect('seller:home')
# def stop_live(request, livestream_id):
#     if request.method == 'POST':
#         livestream = get_object_or_404(LiveStream, id=livestream_id)
        
#         # Update the LiveStream instance
#         livestream.status = 'ended'
#         livestream.actual_end = timezone.now()
#         livestream.save()
        
#         # Redirect to a confirmation page or home page
#         return redirect('seller:home')
    
#     # If not a POST request, redirect to home
#     return redirect('seller:home')



#nulk order

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from customer.models import BulkOrderRequest, BulkOrderSellerResponse
from .models import Seller
from django.utils import timezone
from decimal import Decimal


# Seller view to list pending bulk order requests
def bulk_order_list(request):
    seller_phone = request.session.get('seller_id')
    if not seller_phone:
        messages.error(request, "Please log in as a seller to view bulk orders.")
        return redirect('seller:login')

    seller = get_object_or_404(Seller, phone_number=seller_phone)
    bulk_requests = BulkOrderRequest.objects.filter(
        status='P', order_confirmation_date__gt=timezone.now()
    ).exclude(seller_responses__seller=seller)
    
    return render(request, 'seller/bulk_order_list.html', {'bulk_requests': bulk_requests})


# Seller view to respond to a bulk order request
def respond_to_bulk_order(request, request_id):
    seller_phone = request.session.get('seller_id')
    if not seller_phone:
        messages.error(request, "Please log in as a seller to respond to bulk orders.")
        return redirect('seller:login')

    bulk_request = get_object_or_404(BulkOrderRequest, id=request_id, status='P')
    seller = get_object_or_404(Seller, phone_number=seller_phone)

    if request.method == 'POST':
        proposed_price = request.POST.get('proposed_price')
        can_fulfill = request.POST.get('can_fulfill', 'on') == 'on'

        try:
            BulkOrderSellerResponse.objects.create(
                bulk_request=bulk_request,
                seller=seller,
                proposed_price=Decimal(proposed_price),
                can_fulfill=can_fulfill
            )
            messages.success(request, "Response submitted successfully!")
            return redirect('seller:seller_bulk_order_list')
        except Exception as e:
            messages.error(request, f"Error submitting response: {str(e)}")

    return render(request, 'seller/bulk_order_respond.html', {'bulk_request': bulk_request})