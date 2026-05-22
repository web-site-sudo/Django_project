from django.contrib import admin
from .models import Seller, Product, Price

class SellerAdmin(admin.ModelAdmin):
    list_display = ('username', 'first_name', 'last_name', 'business_name', 'phone_number', 'is_verified')
    list_filter = ('is_verified',)
    search_fields = ('username', 'first_name', 'last_name', 'phone_number')
    fields = ('username', 'first_name', 'last_name', 'business_name', 'phone_number', 'aadhar_number', 'address', 'profile_photo', 'is_verified', 'password')
    ordering = ('username',)
    list_filter = ('is_verified', 'business_name')
    list_editable = ('is_verified',)

admin.site.register(Seller, SellerAdmin)


class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'weight', 'sell_date_time')
    list_filter = ('sell_date_time',)
    search_fields = ('name', 'description')
    ordering = ('sell_date_time',)

admin.site.register(Product, ProductAdmin)

class PriceAdmin(admin.ModelAdmin):
    list_display = ('seller','current_price', 'day1', 'day2', 'day3', 'day4', 'day5', 'day6', 'day7', 'day8', 'day9', 'day10', 'day11', 'day12', 'day13', 'day14', 'day15', 'day16', 'day17', 'day18', 'day19', 'day20')
    search_fields = ('seller__username',)

  

admin.site.register(Price, PriceAdmin)

