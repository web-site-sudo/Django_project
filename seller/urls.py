from django.urls import path
from . import views


app_name = 'seller'

urlpatterns = [                     
    path('home/', views.home, name='home'),
    path('add_product/', views.add_product, name='add_product'),
    path('seller-login/', views.seller_login, name='seller_login'),
    path('seller_register/', views.seller_register, name='seller_register'),
    path('profile/update/', views.update_profile, name='update_profile'),
    path('location/update/', views.update_location, name='update_location'),
    path('logout/', views.logout, name='logout'),
    path('forgot-password/', views.seller_forgot_password, name='forgot_password'),
    path('reset-password/<uuid:token>/', views.seller_reset_password, name='reset_password'),

    path('bank-accounts/', views.manage_bank_accounts, name='manage_bank_accounts'),
    path('bank-accounts/add/', views.add_bank_account, name='add_bank_account'),
    path('bank-accounts/update/<int:account_id>/', views.update_bank_account, name='update_bank_account'),
    path('bank-accounts/delete/<int:account_id>/', views.delete_bank_account, name='delete_bank_account'),
    path('bank-accounts/set-primary/<int:account_id>/', views.set_primary_bank_account, name='set_primary_bank_account'),

    path('process_product/<int:product_id>/',views.process_product, name='process_product'),
    path('live-page/<int:livestream_id>/', views.live_page, name='live_page'),
    path('start-live/<int:livestream_id>/', views.start_live, name='start_live'),
    path('stop_live/<int:livestream_id>/', views.stop_live, name='stop_live'),
    path('update_product/<int:product_id>/', views.update_product, name='update_product'),
    path('delete_product/<int:product_id>/', views.delete_product, name='delete_product'),
    path('manage-prices/', views.manage_prices, name='manage_prices'),
    path('update_item_status/<int:item_id>/', views.update_item_status, name='update_item_status'),

    path('bulk-order/list/', views.bulk_order_list, name='seller_bulk_order_list'),
    path('bulk-order/respond/<int:request_id>/', views.respond_to_bulk_order, name='seller_respond_to_bulk_order'),
    
    # home sections
    path('profile_section/', views.profile_section, name='profile_section'),
    path('get_orders/', views.get_orders, name='get_orders'),
    path('get_scheduled_streams/', views.get_scheduled_streams, name='get_scheduled_streams'),
    path('get_live_streams/', views.get_live_streams, name='get_live_streams'),
    path('get_ended_streams/', views.get_ended_streams, name='get_ended_streams'),
    path('get_products/', views.get_products, name='get_products'),

]