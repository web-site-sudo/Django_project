from django.http import HttpResponse
from django.template import loader
from seller.models import Product
from django.utils import timezone
from django.db.models import F, Value, DateField
from django.db.models.functions import Cast
from django.views import View
from django.shortcuts import render, redirect, get_object_or_404

def home(request):
    if request.session.get('customer_id'):
        return redirect('customer:home')
    elif request.session.get('seller_id'):
        return redirect('seller:home')

    today = timezone.now().date()
    products = Product.objects.annotate(
        sell_date=Cast('sell_date_time', output_field=DateField())
    ).select_related('seller').prefetch_related('seller__prices').order_by('sell_date_time')
    
    return render(request, 'home.html', {
        'products': products,
        'today': today,
        'days_range': range(1, 21)
    })

def about(requset):
    return render(requset, 'about.html')

def SellerAbout(request):
    return render(request, 'about_seller.html')
def ourPromises(request):
    return render(request, 'our_promise.html')

# class HomeView(View):
#     def get(self, request):
#         products = Product.objects.annotate(
#             sell_date=Cast('sell_date_time', output_field=DateField())
#         ).order_by('sell_date_time')
        
#         return render(request, 'home.html', {
#             'products': products,
#             'today': timezone.now().date()
#         })
