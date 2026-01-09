from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Sum, Q
from django.db import transaction
from django.http import JsonResponse
from django.core.exceptions import ValidationError
from functools import wraps
from datetime import timedelta
import json
from .models import User, BloodInventory, BloodRequest, BloodBank, Hospital, Donation, Donor
from .forms import (
    BloodInventoryForm, 
    BloodInventoryUpdateForm, 
    BloodRequestActionForm,
    DonationForm,
    HospitalBloodRequestForm
)


# ==================== CUSTOM ROLE DECORATORS ====================

def is_bloodbank(view_func):
    """
    Decorator to ensure only BloodBank users can access the view
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'You must be logged in to access this page.')
            return redirect('login')
        if request.user.role != 'BloodBank':
            messages.error(request, 'Access denied. This page is for Blood Banks only.')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def is_hospital(view_func):
    """
    Decorator to ensure only Hospital users can access the view
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'You must be logged in to access this page.')
            return redirect('login')
        if request.user.role != 'Hospital':
            messages.error(request, 'Access denied. This page is for Hospitals only.')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def is_donor(view_func):
    """
    Decorator to ensure only Donor users can access the view
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'You must be logged in to access this page.')
            return redirect('login')
        if request.user.role != 'Donor':
            messages.error(request, 'Access denied. This page is for Donors only.')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


@require_http_methods(["GET", "POST"])
def register_view(request):
    """
    User registration view with role selection
    """
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        # Get form data
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        role = request.POST.get('role')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        phone_number = request.POST.get('phone_number', '')
        address = request.POST.get('address', '')
        
        # Validation
        if not all([username, email, password, password_confirm, role]):
            messages.error(request, 'All required fields must be filled.')
            return render(request, 'inventory/register.html')
        
        if password != password_confirm:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'inventory/register.html')
        
        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
            return render(request, 'inventory/register.html')
        
        if role not in ['Donor', 'Hospital', 'BloodBank']:
            messages.error(request, 'Invalid role selected.')
            return render(request, 'inventory/register.html')
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'inventory/register.html')
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'inventory/register.html')
        
        try:
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                role=role,
                first_name=first_name,
                last_name=last_name,
                phone_number=phone_number,
                address=address
            )
            
            messages.success(request, 'Registration successful! Please login.')
            return redirect('login')
        
        except Exception as e:
            messages.error(request, f'Registration failed: {str(e)}')
            return render(request, 'inventory/register.html')
    
    return render(request, 'inventory/register.html')


@require_http_methods(["GET", "POST"])
def login_view(request):
    """
    User login view with role-based redirection
    """
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not username or not password:
            messages.error(request, 'Please provide both username and password.')
            return render(request, 'inventory/login.html')
        
        # Authenticate user
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            
            # Role-based redirection
            if user.role == 'Donor':
                return redirect('donor_dashboard')
            elif user.role == 'Hospital':
                return redirect('hospital_dashboard')
            elif user.role == 'BloodBank':
                return redirect('bloodbank_dashboard')
            else:
                return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
            return render(request, 'inventory/login.html')
    
    return render(request, 'inventory/login.html')


@login_required
def logout_view(request):
    """
    User logout view
    """
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


@login_required
def dashboard_view(request):
    """
    Generic dashboard - redirects to role-specific dashboard
    """
    if request.user.role == 'Donor':
        return redirect('donor_dashboard')
    elif request.user.role == 'Hospital':
        return redirect('hospital_dashboard')
    elif request.user.role == 'BloodBank':
        return redirect('bloodbank_dashboard')
    else:
        return render(request, 'inventory/dashboard/generic.html')


@login_required
@is_donor
def donor_dashboard(request):
    """
    Donor dashboard view with map integration
    """
    
    # Get donor's donation history
    donations = request.user.donations.all()[:5]  # Last 5 donations
    
    # Get all active blood banks for map display
    all_blood_banks = BloodBank.objects.filter(is_active=True).prefetch_related('inventory')
    
    context = {
        'user': request.user,
        'donations': donations,
        'total_donations': request.user.donations.count(),
        'all_blood_banks': all_blood_banks,
    }
    
    return render(request, 'inventory/dashboard/donor_dashboard.html', context)


@login_required
@is_hospital
def hospital_dashboard(request):
    """
    Hospital dashboard view
    """
    
    try:
        hospital = request.user.hospital_profile
        
        # Get recent blood requests
        recent_requests = hospital.blood_requests.all()[:10]
        pending_requests = hospital.blood_requests.filter(status='Pending').count()
        approved_requests = hospital.blood_requests.filter(status='Approved').count()
        
        context = {
            'user': request.user,
            'hospital': hospital,
            'recent_requests': recent_requests,
            'pending_requests': pending_requests,
            'approved_requests': approved_requests,
        }
        
        return render(request, 'inventory/dashboard/hospital_dashboard.html', context)
    
    except Exception as e:
        messages.error(request, 'Hospital profile not found. Please complete your profile.')
        return render(request, 'inventory/dashboard/generic.html')


@login_required
@is_bloodbank
def bloodbank_dashboard(request):
    """
    Blood Bank dashboard view
    """
    
    try:
        blood_bank = request.user.blood_bank_profile
        
        # Get inventory statistics
        inventory_items = blood_bank.inventory.all()
        total_units = sum(item.total_units for item in inventory_items)
        low_stock_items = blood_bank.inventory.filter(status='Low Stock').count()
        expired_items = blood_bank.inventory.filter(status='Expired').count()
        
        # Get recent requests
        pending_requests = blood_bank.received_requests.filter(status='Pending')
        recent_donations = blood_bank.donations.all()[:5]
        
        context = {
            'user': request.user,
            'blood_bank': blood_bank,
            'inventory_items': inventory_items,
            'total_units': total_units,
            'low_stock_items': low_stock_items,
            'expired_items': expired_items,
            'pending_requests': pending_requests,
            'recent_donations': recent_donations,
        }
        
        return render(request, 'inventory/dashboard/bloodbank_dashboard.html', context)
    
    except Exception as e:
        messages.error(request, 'Blood Bank profile not found. Please complete your profile.')
        return render(request, 'inventory/dashboard/generic.html')


# ==================== BLOOD BANK INVENTORY VIEWS ====================

@login_required
@is_bloodbank
def add_blood_stock(request):
    """
    Blood Bank: Add new blood stock to inventory
    """
    
    try:
        blood_bank = request.user.blood_bank_profile
    except:
        messages.error(request, 'Blood Bank profile not found.')
        return render(request, 'inventory/dashboard/generic.html')
    
    if request.method == 'POST':
        form = BloodInventoryForm(request.POST)
        if form.is_valid():
            inventory = form.save(commit=False)
            inventory.blood_bank = blood_bank
            inventory.save()
            messages.success(request, f'Successfully added {inventory.total_units} units of {inventory.blood_group} to inventory.')
            return redirect('bloodbank_dashboard')
    else:
        form = BloodInventoryForm()
    
    context = {
        'form': form,
        'blood_bank': blood_bank,
    }
    return render(request, 'inventory/bloodbank/add_stock.html', context)


@login_required
@is_bloodbank
def view_inventory(request):
    """
    Blood Bank: View all inventory items
    """
    
    try:
        blood_bank = request.user.blood_bank_profile
        inventory_items = blood_bank.inventory.all().order_by('expiry_date')
        
        # Calculate statistics by blood group
        blood_group_stats = {}
        for item in inventory_items:
            if item.blood_group not in blood_group_stats:
                blood_group_stats[item.blood_group] = {'total': 0, 'available': 0, 'expired': 0}
            blood_group_stats[item.blood_group]['total'] += item.total_units
            if item.status == 'Available':
                blood_group_stats[item.blood_group]['available'] += item.total_units
            elif item.status == 'Expired':
                blood_group_stats[item.blood_group]['expired'] += item.total_units
        
        context = {
            'blood_bank': blood_bank,
            'inventory_items': inventory_items,
            'blood_group_stats': blood_group_stats,
        }
        return render(request, 'inventory/bloodbank/view_inventory.html', context)
    
    except Exception as e:
        messages.error(request, 'Blood Bank profile not found.')
        return render(request, 'inventory/dashboard/generic.html')



@login_required
@is_bloodbank
@require_http_methods(["POST"])
def approve_donation(request, donation_id):
    """
    Blood Bank: Approve a pending donation and convert it into inventory
    """
    try:
        blood_bank = request.user.blood_bank_profile
    except Exception:
        messages.error(request, 'Blood Bank profile not found.')
        return redirect('view_donations')

    donation = get_object_or_404(Donation, id=donation_id, blood_bank=blood_bank)

    if donation.status == 'Approved':
        messages.info(request, 'Donation already approved.')
        return redirect('view_donations')

    try:
        with transaction.atomic():
            # create a BloodInventory entry representing the donated units
            inv = BloodInventory.objects.create(
                blood_bank=blood_bank,
                blood_group=donation.blood_group,
                total_units=donation.units_donated,
                expiry_date=(donation.date_donated.date() + timedelta(days=35)),
                collected_date=donation.date_donated.date(),
                batch_number=f"DON-{donation.id}",
                unit_price=0.00,
            )

            donation.status = 'Approved'
            donation.save()

        messages.success(request, f'Donation #{donation.id} approved and added to inventory ({inv.total_units} units).')
        return redirect('view_donations')

    except Exception as e:
        messages.error(request, f'Error approving donation: {str(e)}')
        return redirect('view_donations')


@login_required
@is_bloodbank
def update_blood_stock(request, inventory_id):
    """
    Blood Bank: Update existing blood stock quantity
    """
    
    try:
        blood_bank = request.user.blood_bank_profile
        inventory = get_object_or_404(BloodInventory, id=inventory_id, blood_bank=blood_bank)
        
        if request.method == 'POST':
            form = BloodInventoryUpdateForm(request.POST, instance=inventory)
            if form.is_valid():
                form.save()
                messages.success(request, f'Successfully updated {inventory.blood_group} stock.')
                return redirect('view_inventory')
        else:
            form = BloodInventoryUpdateForm(instance=inventory)
        
        context = {
            'form': form,
            'inventory': inventory,
            'blood_bank': blood_bank,
        }
        return render(request, 'inventory/bloodbank/update_stock.html', context)
    
    except Exception as e:
        messages.error(request, 'Error updating inventory.')
        return redirect('view_inventory')


@login_required
@is_bloodbank
def delete_blood_stock(request, inventory_id):
    """
    Blood Bank: Delete blood stock entry
    """
    
    try:
        blood_bank = request.user.blood_bank_profile
        inventory = get_object_or_404(BloodInventory, id=inventory_id, blood_bank=blood_bank)
        
        blood_group = inventory.blood_group
        inventory.delete()
        messages.success(request, f'Successfully deleted {blood_group} inventory entry.')
    except Exception as e:
        messages.error(request, 'Error deleting inventory.')
    
    return redirect('view_inventory')


# ==================== BLOOD REQUEST VIEWS ====================

@login_required
@is_bloodbank
def view_blood_requests(request):
    """
    Blood Bank: View all incoming blood requests from hospitals
    """
    
    try:
        blood_bank = request.user.blood_bank_profile
        
        # Filter requests by status
        status_filter = request.GET.get('status', 'all')
        if status_filter == 'all':
            requests = blood_bank.received_requests.all()
        else:
            requests = blood_bank.received_requests.filter(status=status_filter.capitalize())
        
        # Order by emergency and date
        requests = requests.order_by('-is_emergency', '-requested_date')
        
        # Count by status
        pending_count = blood_bank.received_requests.filter(status='Pending').count()
        approved_count = blood_bank.received_requests.filter(status='Approved').count()
        delivered_count = blood_bank.received_requests.filter(status='Delivered').count()
        rejected_count = blood_bank.received_requests.filter(status='Rejected').count()
        
        context = {
            'blood_bank': blood_bank,
            'requests': requests,
            'status_filter': status_filter,
            'pending_count': pending_count,
            'approved_count': approved_count,
            'delivered_count': delivered_count,
            'rejected_count': rejected_count,
        }
        return render(request, 'inventory/bloodbank/view_requests.html', context)
    
    except Exception as e:
        messages.error(request, 'Blood Bank profile not found.')
        return render(request, 'inventory/dashboard/generic.html')


@login_required
@is_bloodbank
def approve_blood_request(request, request_id):
    """
    Blood Bank: Approve a blood request with atomic transaction and inventory validation
    """
    try:
        blood_bank = request.user.blood_bank_profile
        blood_request = get_object_or_404(BloodRequest, id=request_id, blood_bank=blood_bank)
        
        if blood_request.status != 'Pending':
            messages.warning(request, 'This request has already been processed.')
            return redirect('view_blood_requests')
        
        # Check available stock (do NOT decrement here; decrement happens at delivery)
        inventory_items = blood_bank.inventory.filter(
            blood_group=blood_request.blood_group,
            status='Available'
        ).order_by('expiry_date')

        available_stock = inventory_items.aggregate(total=Sum('total_units'))['total'] or 0

        if available_stock < blood_request.units_needed:
            messages.error(request,
                f'Insufficient Stock. Available: {available_stock} units, Needed: {blood_request.units_needed} units.')
            return redirect('view_blood_requests')

        # Mark request as Approved (inventory will be decremented upon delivery confirmation)
        blood_request.status = 'Approved'
        blood_request.approved_date = timezone.now()

        # Add remarks if provided
        if request.method == 'POST':
            remarks = request.POST.get('remarks', '')
            if remarks:
                blood_request.remarks = remarks

        blood_request.save()

        success_msg = f'Request from {blood_request.hospital.hospital_name} has been approved.'
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'success', 'message': success_msg, 'request_id': blood_request.id, 'new_status': blood_request.status})
        messages.success(request, success_msg)
        return redirect('view_blood_requests')
    
    except Exception as e:
        messages.error(request, f'Error approving request: {str(e)}')
        return redirect('view_blood_requests')


@login_required
@is_bloodbank
@require_http_methods(["POST"])
def set_request_on_route(request, request_id):
    """
    Blood Bank: Mark an approved request as On Route (dispatch)
    """
    try:
        blood_bank = request.user.blood_bank_profile
        blood_request = get_object_or_404(BloodRequest, id=request_id, blood_bank=blood_bank)

        if blood_request.status != 'Approved':
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'status': 'error', 'message': 'Only approved requests can be dispatched.'}, status=400)
            messages.warning(request, 'Only approved requests can be dispatched.')
            return redirect('view_blood_requests')

        blood_request.status = 'On_Route'
        blood_request.save()

        success_msg = f'Request #{blood_request.id} is now On Route.'
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'success', 'message': success_msg, 'request_id': blood_request.id, 'new_status': blood_request.status})
        messages.success(request, success_msg)
        return redirect('view_blood_requests')

    except Exception as e:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
        messages.error(request, f'Error dispatching request: {str(e)}')
        return redirect('view_blood_requests')


@login_required
@is_hospital
@require_http_methods(["POST"])
def confirm_delivery(request, request_id):
    """
    Hospital: Confirm delivery of a request. This will decrement inventory atomically.
    """
    try:
        hospital = request.user.hospital_profile
        blood_request = get_object_or_404(BloodRequest, id=request_id, hospital=hospital)

        if blood_request.status != 'On_Route':
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'status': 'error', 'message': 'Only On Route requests can be confirmed as delivered.'}, status=400)
            messages.warning(request, 'Only On Route requests can be confirmed as delivered.')
            return redirect('track_blood_requests')

        blood_bank = blood_request.blood_bank

        # Decrement inventory atomically at delivery confirmation
        with transaction.atomic():
            inventory_items = blood_bank.inventory.filter(
                blood_group=blood_request.blood_group,
                status='Available'
            ).select_for_update().order_by('expiry_date')

            available_stock = sum(item.total_units for item in inventory_items)
            if available_stock < blood_request.units_needed:
                # Cannot fulfill at delivery time
                blood_request.status = 'Rejected'
                blood_request.remarks = 'Insufficient stock at delivery time.'
                blood_request.save()
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({'status': 'error', 'message': 'Insufficient stock at delivery confirmation.', 'request_id': blood_request.id, 'new_status': blood_request.status}, status=400)
                messages.error(request, 'Insufficient stock at delivery confirmation. Request rejected.')
                return redirect('track_blood_requests')

            remaining_units = blood_request.units_needed
            for item in inventory_items:
                if remaining_units <= 0:
                    break
                if item.total_units >= remaining_units:
                    item.total_units -= remaining_units
                    remaining_units = 0
                else:
                    remaining_units -= item.total_units
                    item.total_units = 0
                item.save()

            # Mark delivered
            blood_request.status = 'Delivered'
            blood_request.delivered_date = timezone.now()
            blood_request.save()

        success_msg = f'Request #{blood_request.id} marked as Delivered.'
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'success', 'message': success_msg, 'request_id': blood_request.id, 'new_status': blood_request.status})
        messages.success(request, success_msg)
        return redirect('track_blood_requests')

    except Exception as e:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
        messages.error(request, f'Error confirming delivery: {str(e)}')
        return redirect('track_blood_requests')


@login_required
@is_bloodbank
def reject_blood_request(request, request_id):
    """
    Blood Bank: Reject a blood request
    """
    
    try:
        blood_bank = request.user.blood_bank_profile
        blood_request = get_object_or_404(BloodRequest, id=request_id, blood_bank=blood_bank)
        
        if blood_request.status != 'Pending':
            messages.warning(request, 'This request has already been processed.')
            return redirect('view_blood_requests')
        
        # Reject request
        blood_request.status = 'Rejected'
        
        # Add remarks if provided
        if request.method == 'POST':
            remarks = request.POST.get('remarks', '')
            if remarks:
                blood_request.remarks = remarks
        
        blood_request.save()
        
        messages.success(request, f'Request from {blood_request.hospital.hospital_name} has been rejected.')
        return redirect('view_blood_requests')
    
    except Exception as e:
        messages.error(request, f'Error rejecting request: {str(e)}')
        return redirect('view_blood_requests')


@login_required
@is_bloodbank
def mark_request_delivered(request, request_id):
    """
    Blood Bank: Mark a blood request as delivered
    """
    
    try:
        blood_bank = request.user.blood_bank_profile
        blood_request = get_object_or_404(BloodRequest, id=request_id, blood_bank=blood_bank)
        
        if blood_request.status != 'Approved':
            messages.warning(request, 'Only approved requests can be marked as delivered.')
            return redirect('view_blood_requests')
        
        blood_request.status = 'Delivered'
        blood_request.delivered_date = timezone.now()
        blood_request.save()
        
        messages.success(request, f'Request to {blood_request.hospital.hospital_name} has been marked as delivered.')
        return redirect('view_blood_requests')
    
    except Exception as e:
        messages.error(request, f'Error marking request as delivered: {str(e)}')
        return redirect('view_blood_requests')


# ==================== DONATION VIEWS ====================


@login_required
@is_donor
def donor_make_donation(request):
    """
    Donor: Create a donation offer to a Blood Bank (status Pending Approval).
    Accepts POST (bank_id, blood_group, units). Returns JSON for AJAX or redirects.
    """
    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('donor_dashboard')

    bank_id = request.POST.get('bank_id') or request.POST.get('blood_bank')
    blood_group = request.POST.get('blood_group')
    units = int(request.POST.get('units') or 1)

    try:
        blood_bank = BloodBank.objects.get(id=bank_id)
    except BloodBank.DoesNotExist:
        if request.is_ajax() or request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Selected blood bank not found.'}, status=404)
        messages.error(request, 'Selected blood bank not found.')
        return redirect('donor_dashboard')

    # Check donor profile and eligibility (90 days)
    try:
        donor_profile = request.user.donor_profile
    except Exception:
        if request.is_ajax() or request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Donor profile not found.'}, status=400)
        messages.error(request, 'Donor profile not found.')
        return redirect('donor_dashboard')

    if donor_profile.last_donation_date:
        days_since_last = (timezone.now().date() - donor_profile.last_donation_date).days
        if days_since_last < 90:
            days_remaining = 90 - days_since_last
            msg = f'You must wait 3 months between donations. Please wait {days_remaining} more days.'
            if request.is_ajax() or request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'message': msg}, status=400)
            messages.error(request, msg)
            return redirect('donor_dashboard')

    # Create Donation (pending approval)
    donation = Donation.objects.create(
        donor=request.user,
        blood_bank=blood_bank,
        blood_group=blood_group,
        units_donated=units,
        date_donated=timezone.now(),
        status='Pending Approval',
        next_eligible_date=(timezone.now().date() + timedelta(days=90))
    )

    # Update donor profile last_donation_date to today
    donor_profile.last_donation_date = donation.date_donated.date()
    donor_profile.save()

    success_msg = 'Donation created and is pending approval by the blood bank.'
    if request.is_ajax() or request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': success_msg})

    messages.success(request, success_msg)
    return redirect('donor_dashboard')


@login_required
@is_bloodbank
def view_donations(request):
    """
    Blood Bank: View all donations
    """
    # Ensure the logged-in user has a BloodBank profile; create a default one if missing
    blood_bank = getattr(request.user, 'blood_bank_profile', None)
    if not blood_bank:
        try:
            blood_bank = BloodBank.objects.create(
                user=request.user,
                blood_bank_name=f"{request.user.username}'s Blood Bank",
                address=request.user.address or 'Address not provided',
                latitude=0.0,
                longitude=0.0,
                phone_number=request.user.phone_number or '+0000000000',
                email=request.user.email or f"{request.user.username}@example.com",
                license_number=f"REG-BB-{request.user.id}",
            )
            messages.info(request, 'Blood Bank profile was missing; a default profile has been created. Please update your profile details.')
        except Exception as e:
            messages.error(request, 'Blood Bank profile not found and could not be created.')
            return redirect('dashboard')

    donations = blood_bank.donations.all().order_by('-date_donated')

    # Statistics
    total_donations = donations.count()
    total_units = donations.aggregate(total=Sum('units_donated'))['total'] or 0

    context = {
        'blood_bank': blood_bank,
        'donations': donations,
        # Expand per-unit records for detailed per-unit listing
        'unit_records': [
            {
                'donation': donation,
                'donor_name': donation.donor.get_full_name() or donation.donor.username,
                'donor_phone': getattr(donation.donor, 'phone_number', ''),
                'donor_email': getattr(donation.donor, 'email', ''),
                'blood_group': donation.blood_group,
                'donation_date': donation.date_donated,
                'status': donation.status,
                'hemoglobin': donation.hemoglobin_level,
                'blood_pressure': donation.blood_pressure,
                'weight': donation.weight,
                'notes': donation.notes,
                'unit_number': i + 1,
            }
            for donation in donations for i in range(max(1, donation.units_donated))
        ],
        'total_donations': total_donations,
        'total_units': total_units,
    }
    return render(request, 'inventory/bloodbank/view_donations.html', context)


# ==================== HOSPITAL VIEWS ====================

@login_required
@is_hospital
def search_blood_inventory(request):
    """
    Hospital: Search for blood inventory by blood group
    """
    
    try:
        hospital = request.user.hospital_profile
    except:
        messages.error(request, 'Hospital profile not found.')
        return render(request, 'inventory/dashboard/generic.html')
    
    blood_group = request.GET.get('blood_group', '')
    results = []
    search_performed = False
    
    if blood_group:
        search_performed = True
        # Get all blood banks with available inventory for the requested blood group
        blood_banks_with_stock = BloodBank.objects.filter(
            inventory__blood_group=blood_group,
            inventory__status='Available',
            inventory__total_units__gt=0,
            is_active=True
        ).distinct()
        
        for blood_bank in blood_banks_with_stock:
            # Calculate total available units for this blood group
            total_units = blood_bank.inventory.filter(
                blood_group=blood_group,
                status='Available'
            ).aggregate(total=Sum('total_units'))['total'] or 0
            
            # Calculate distance (simplified - using lat/long difference)
            # In production, use proper distance calculation (Haversine formula)
            lat_diff = abs(float(hospital.latitude) - float(blood_bank.latitude))
            long_diff = abs(float(hospital.longitude) - float(blood_bank.longitude))
            distance = round((lat_diff + long_diff) * 111, 2)  # Rough km approximation
            
            results.append({
                'blood_bank': blood_bank,
                'available_units': total_units,
                'distance': distance,
            })
        
        # Sort by distance (nearest first)
        results = sorted(results, key=lambda x: x['distance'])
    
    context = {
        'hospital': hospital,
        'blood_group': blood_group,
        'results': results,
        'search_performed': search_performed,
        'blood_groups': BloodInventory.BLOOD_GROUP_CHOICES,
    }
    return render(request, 'inventory/hospital/search_blood.html', context)


@login_required
@is_hospital
def create_blood_request(request, blood_bank_id):
    """
    Hospital: Create a blood request to a specific blood bank
    """
    
    try:
        hospital = request.user.hospital_profile
        blood_bank = get_object_or_404(BloodBank, id=blood_bank_id)
        
        if request.method == 'POST':
            blood_group = request.POST.get('blood_group')
            units_needed = request.POST.get('units_needed')
            is_emergency = request.POST.get('is_emergency') == 'on'
            reason = request.POST.get('reason', '')
            
            # Validation
            if not blood_group or not units_needed:
                messages.error(request, 'Blood group and units needed are required.')
                return redirect('search_blood_inventory')
            
            try:
                units_needed = int(units_needed)
                if units_needed <= 0:
                    messages.error(request, 'Units needed must be greater than 0.')
                    return redirect('search_blood_inventory')
            except ValueError:
                messages.error(request, 'Invalid units value.')
                return redirect('search_blood_inventory')
            
            # Check if blood bank has sufficient stock
            available_stock = blood_bank.inventory.filter(
                blood_group=blood_group,
                status='Available'
            ).aggregate(total=Sum('total_units'))['total'] or 0
            
            if available_stock < units_needed:
                messages.warning(request, 
                    f'Blood bank has only {available_stock} units available. Your request will be pending approval.')
            
            # Create the blood request
            blood_request = BloodRequest.objects.create(
                hospital=hospital,
                blood_bank=blood_bank,
                blood_group=blood_group,
                units_needed=units_needed,
                is_emergency=is_emergency,
                reason=reason,
                status='Pending'
            )
            
            emergency_note = " [EMERGENCY]" if is_emergency else ""
            messages.success(request, 
                f'Blood request created successfully{emergency_note}. Request ID: {blood_request.id}')
            return redirect('track_blood_requests')
        
        # GET request - show form
        blood_group = request.GET.get('blood_group', '')
        
        context = {
            'hospital': hospital,
            'blood_bank': blood_bank,
            'blood_group': blood_group,
            'blood_groups': BloodRequest.BLOOD_GROUP_CHOICES,
        }
        return render(request, 'inventory/hospital/create_request.html', context)
    
    except Exception as e:
        messages.error(request, f'Error creating request: {str(e)}')
        return redirect('search_blood_inventory')



@login_required
@is_hospital
@require_http_methods(["POST"])
def quick_create_blood_request(request, blood_bank_id):
    """
    Hospital: Quickly create a blood request from search results (POST)
    """
    try:
        hospital = request.user.hospital_profile
        blood_bank = get_object_or_404(BloodBank, id=blood_bank_id)

        blood_group = request.POST.get('blood_group')
        units_needed = request.POST.get('units_needed') or request.POST.get('units') or 1
        is_emergency = request.POST.get('is_emergency') == 'on'
        reason = request.POST.get('reason', '')

        if not blood_group:
            messages.error(request, 'Blood group is required to create a request.')
            return redirect('search_blood_inventory')

        try:
            units_needed = int(units_needed)
            if units_needed <= 0:
                messages.error(request, 'Units needed must be greater than 0.')
                return redirect('search_blood_inventory')
        except ValueError:
            messages.error(request, 'Invalid units value.')
            return redirect('search_blood_inventory')

        # Check available stock (informational)
        available_stock = blood_bank.inventory.filter(
            blood_group=blood_group,
            status='Available'
        ).aggregate(total=Sum('total_units'))['total'] or 0

        if available_stock < units_needed:
            messages.warning(request,
                f'Blood bank has only {available_stock} units available. Your request will be pending approval.')

        blood_request = BloodRequest.objects.create(
            hospital=hospital,
            blood_bank=blood_bank,
            blood_group=blood_group,
            units_needed=units_needed,
            is_emergency=is_emergency,
            reason=reason,
            status='Pending'
        )

        messages.success(request, f'Blood request created successfully. Request ID: {blood_request.id}')
        return redirect('track_blood_requests')

    except Exception as e:
        messages.error(request, f'Error creating request: {str(e)}')
        return redirect('search_blood_inventory')


@login_required
@is_hospital
def track_blood_requests(request):
    """
    Hospital: Track status of all blood requests
    """
    
    try:
        hospital = request.user.hospital_profile
        
        # Filter by status if provided
        status_filter = request.GET.get('status', 'all')
        if status_filter == 'all':
            requests = hospital.blood_requests.all()
        else:
            requests = hospital.blood_requests.filter(status=status_filter.capitalize())
        
        # Order by emergency and date
        requests = requests.order_by('-is_emergency', '-requested_date')
        
        # Count by status
        pending_count = hospital.blood_requests.filter(status='Pending').count()
        approved_count = hospital.blood_requests.filter(status='Approved').count()
        delivered_count = hospital.blood_requests.filter(status='Delivered').count()
        rejected_count = hospital.blood_requests.filter(status='Rejected').count()
        
        # Calculate statistics
        total_requests = hospital.blood_requests.count()
        total_units_requested = hospital.blood_requests.aggregate(
            total=Sum('units_needed'))['total'] or 0
        total_units_approved = hospital.blood_requests.filter(
            status__in=['Approved', 'Delivered']
        ).aggregate(total=Sum('units_needed'))['total'] or 0
        
        context = {
            'hospital': hospital,
            'requests': requests,
            'status_filter': status_filter,
            'pending_count': pending_count,
            'approved_count': approved_count,
            'delivered_count': delivered_count,
            'rejected_count': rejected_count,
            'total_requests': total_requests,
            'total_units_requested': total_units_requested,
            'total_units_approved': total_units_approved,
        }
        return render(request, 'inventory/hospital/track_requests.html', context)
    
    except Exception as e:
        messages.error(request, 'Hospital profile not found.')
        return render(request, 'inventory/dashboard/generic.html')


@login_required
@is_hospital
def view_request_detail(request, request_id):
    """
    Hospital: View detailed information about a specific blood request
    """
    
    try:
        hospital = request.user.hospital_profile
        blood_request = get_object_or_404(BloodRequest, id=request_id, hospital=hospital)
        
        # Calculate time elapsed
        time_elapsed = timezone.now() - blood_request.requested_date
        
        context = {
            'hospital': hospital,
            'blood_request': blood_request,
            'time_elapsed': time_elapsed,
        }
        return render(request, 'inventory/hospital/request_detail.html', context)
    
    except Exception as e:
        messages.error(request, 'Request not found.')
        return redirect('track_blood_requests')


@login_required
@is_hospital
def cancel_blood_request(request, request_id):
    """
    Hospital: Cancel a pending blood request
    """
    
    try:
        hospital = request.user.hospital_profile
        blood_request = get_object_or_404(BloodRequest, id=request_id, hospital=hospital)
        
        if blood_request.status != 'Pending':
            messages.warning(request, 'Only pending requests can be cancelled.')
            return redirect('track_blood_requests')
        
        blood_request.status = 'Cancelled'
        blood_request.remarks = 'Cancelled by hospital'
        blood_request.save()
        
        messages.success(request, 'Blood request cancelled successfully.')
        return redirect('track_blood_requests')
    
    except Exception as e:
        messages.error(request, 'Error cancelling request.')
        return redirect('track_blood_requests')


@login_required
@is_hospital
def nearby_blood_banks(request):
    """
    Hospital: View all nearby blood banks on a map/list
    """
    # Ensure hospital profile exists for the logged-in user
    hospital = getattr(request.user, 'hospital_profile', None)
    if not hospital:
        # Create a default hospital profile if missing (handles older accounts)
        try:
            hospital = Hospital.objects.create(
                user=request.user,
                hospital_name=f"{request.user.username}'s Hospital",
                latitude=0.0,
                longitude=0.0,
                phone_number=request.user.phone_number if request.user.phone_number else '+0000000000',
                email=request.user.email if request.user.email else f"{request.user.username}@example.com",
                address=request.user.address if request.user.address else 'Address not provided',
                registration_number=f"REG-{request.user.id}-{request.user.username[:5].upper()}"
            )
            messages.info(request, 'Hospital profile was missing; a default profile has been created. Please update your profile details.')
        except Exception as e:
            messages.error(request, 'Hospital profile not found and could not be created.')
            return render(request, 'inventory/dashboard/generic.html')

    # Get all active blood banks
    blood_banks = BloodBank.objects.filter(is_active=True)

    blood_banks_with_distance = []
    for blood_bank in blood_banks:
        # Calculate distance
        lat_diff = abs(float(hospital.latitude) - float(blood_bank.latitude))
        long_diff = abs(float(hospital.longitude) - float(blood_bank.longitude))
        distance = round((lat_diff + long_diff) * 111, 2)  # Rough km approximation

        # Get inventory summary and full inventory items
        inventory_qs = blood_bank.inventory.all().order_by('blood_group', 'expiry_date')
        inventory_summary = {}
        for item in inventory_qs.filter(status='Available'):
            if item.blood_group not in inventory_summary:
                inventory_summary[item.blood_group] = 0
            inventory_summary[item.blood_group] += item.total_units

        blood_banks_with_distance.append({
            'blood_bank': blood_bank,
            'distance': distance,
            'inventory_summary': inventory_summary,
            'inventory_items': inventory_qs,  # full queryset for template details
        })

    # Sort by distance
    blood_banks_with_distance = sorted(blood_banks_with_distance, key=lambda x: x['distance'])

    context = {
        'hospital': hospital,
        'blood_banks': blood_banks_with_distance,
    }
    return render(request, 'inventory/hospital/nearby_banks.html', context)


# ==================== DONOR VIEWS ====================

@login_required
@is_donor
def find_blood_banks_map(request):
    """
    Donor: Find blood banks on an interactive map using Leaflet.js
    """
    try:
        # Get all active blood banks with their location data
        blood_banks = BloodBank.objects.filter(is_active=True).select_related('user')
        
        # Prepare data for JavaScript map
        blood_banks_data = []
        for bank in blood_banks:
            # Get inventory items for this blood bank (include pricing)
            inventory_items_qs = bank.inventory.filter(status='Available').order_by('blood_group', 'expiry_date')
            total_units = sum(item.total_units for item in inventory_items_qs)

            inventory_items = []
            for item in inventory_items_qs:
                inventory_items.append({
                    'blood_group': item.blood_group,
                    'units': item.total_units,
                    'unit_price': float(item.unit_price) if item.unit_price is not None else 0.0,
                    'expiry_date': item.expiry_date.strftime('%Y-%m-%d'),
                    'status': item.status,
                    'batch_number': item.batch_number or '',
                })

            blood_banks_data.append({
                'id': bank.id,
                'name': bank.blood_bank_name,
                'latitude': float(bank.latitude),
                'longitude': float(bank.longitude),
                'address': bank.address,
                'phone': bank.phone_number,
                'email': bank.email,
                'website': bank.website or '',
                'total_units': total_units,
                'inventory_items': inventory_items,
                'established': bank.established_date.strftime('%Y-%m-%d') if bank.established_date else 'N/A',
            })
        
        context = {
            'blood_banks': blood_banks,
            'blood_banks_json': json.dumps(blood_banks_data),  # Convert to JSON string
        }
        
        return render(request, 'inventory/donor/find_blood_bank.html', context)
    
    except Exception as e:
        messages.error(request, f'Error loading map: {str(e)}')
        return redirect('donor_dashboard')
