"""
URL Configuration for Blood Bank Management System
"""
from django.urls import path
from . import views

urlpatterns = [
    # Authentication URLs
    path('', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dashboard URLs
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('donor/dashboard/', views.donor_dashboard, name='donor_dashboard'),
    path('hospital/dashboard/', views.hospital_dashboard, name='hospital_dashboard'),
    path('bloodbank/dashboard/', views.bloodbank_dashboard, name='bloodbank_dashboard'),
    
    # Blood Bank URLs - Inventory Management
    path('bloodbank/inventory/', views.view_inventory, name='view_inventory'),
    path('bloodbank/inventory/add/', views.add_blood_stock, name='add_blood_stock'),
    path('bloodbank/inventory/update/<int:inventory_id>/', views.update_blood_stock, name='update_blood_stock'),
    path('bloodbank/inventory/delete/<int:inventory_id>/', views.delete_blood_stock, name='delete_blood_stock'),
    
    # Blood Bank URLs - Request Management
    path('bloodbank/requests/', views.view_blood_requests, name='view_blood_requests'),
    path('bloodbank/requests/approve/<int:request_id>/', views.approve_blood_request, name='approve_blood_request'),
    path('bloodbank/requests/reject/<int:request_id>/', views.reject_blood_request, name='reject_blood_request'),
    path('bloodbank/requests/delivered/<int:request_id>/', views.mark_request_delivered, name='mark_request_delivered'),
    
    # Blood Bank URLs - Donation Management
    path('bloodbank/donations/record/', views.record_donation, name='record_donation'),
    path('bloodbank/donations/', views.view_donations, name='view_donations'),
    
    # Hospital URLs
    path('hospital/search/', views.search_blood_inventory, name='search_blood_inventory'),
    path('hospital/request/create/<int:blood_bank_id>/', views.create_blood_request, name='create_blood_request'),
    path('hospital/requests/track/', views.track_blood_requests, name='track_blood_requests'),
    path('hospital/requests/detail/<int:request_id>/', views.view_request_detail, name='view_request_detail'),
    path('hospital/requests/cancel/<int:request_id>/', views.cancel_blood_request, name='cancel_blood_request'),
    path('hospital/nearby/', views.nearby_blood_banks, name='nearby_blood_banks'),
]
