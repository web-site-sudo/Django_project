from django.urls import path
from . import views


app_name = 'customer'


urlpatterns = [
    path('home/', views.home_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('reset-password/<uuid:token>/', views.reset_password, name='reset_password'),
    path('update-profile/', views.update_profile, name='update_profile'),
    path('change-password/', views.change_password, name='change_password'),
    path('update-address/', views.update_address, name='update_address'),
    path('update-location/', views.update_location, name='update_location'),
    path('logout/', views.logout_view, name='logout'),
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    path('buy/<int:product_id>/', views.buy_now, name='buy_now'),
    path('orders/', views.customer_orders, name='orders'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('order/<int:order_id>/cancel/', views.cancel_order, name='cancel_order'),
    path('watch/<str:stream_key>/', views.watch_stream, name='watch_stream'),

    path('bulk-order/create/', views.create_bulk_order, name='customer_create_bulk_order'),
    path('bulk-order/list/', views.bulk_order_list, name='customer_bulk_order_list'),
    path('contact-us/', views.contact_us, name='contact_us'),
    path('about-us/', views.about_us, name='about_us'),
    path('our-promise/', views.our_promise, name='our_promise'),
    path('about-bulk-order/', views.about_bulk_order, name='about_bulk_order'),


]

