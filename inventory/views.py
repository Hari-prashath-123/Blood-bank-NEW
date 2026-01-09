from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Sum, Q
from .models import User, BloodInventory, BloodRequest, BloodBank, Hospital, Donation
from .forms import (
    BloodInventoryForm, 
    BloodInventoryUpdateForm, 
    BloodRequestActionForm,
    DonationForm,
    HospitalBloodRequestForm
)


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
def donor_dashboard(request):
    """
    Donor dashboard view with map integration
    """
    if request.user.role != 'Donor':
        messages.error(request, 'Access denied. This page is for donors only.')
        return redirect('dashboard')
    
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
def hospital_dashboard(request):
    """
    Hospital dashboard view
    """
    if request.user.role != 'Hospital':
        messages.error(request, 'Access denied. This page is for hospitals only.')
        return redirect('dashboard')
    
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
def bloodbank_dashboard(request):
    """
    Blood Bank dashboard view
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied. This page is for blood banks only.')
        return redirect('dashboard')
    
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
def add_blood_stock(request):
    """
    Blood Bank: Add new blood stock to inventory
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied. Only blood banks can add stock.')
        return redirect('dashboard')
    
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
def view_inventory(request):
    """
    Blood Bank: View all inventory items
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied. Only blood banks can view inventory.')
        return redirect('dashboard')
    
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
def update_blood_stock(request, inventory_id):
    """
    Blood Bank: Update existing blood stock quantity
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied. Only blood banks can update stock.')
        return redirect('dashboard')
    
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
def delete_blood_stock(request, inventory_id):
    """
    Blood Bank: Delete blood stock entry
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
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
def view_blood_requests(request):
    """
    Blood Bank: View all incoming blood requests from hospitals
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied. Only blood banks can view requests.')
        return redirect('dashboard')
    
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
def approve_blood_request(request, request_id):
    """
    Blood Bank: Approve a blood request
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    try:
        blood_bank = request.user.blood_bank_profile
        blood_request = get_object_or_404(BloodRequest, id=request_id, blood_bank=blood_bank)
        
        if blood_request.status != 'Pending':
            messages.warning(request, 'This request has already been processed.')
            return redirect('view_blood_requests')
        
        # Check if blood bank has sufficient stock
        available_stock = blood_bank.inventory.filter(
            blood_group=blood_request.blood_group,
            status='Available'
        ).aggregate(total=Sum('total_units'))['total'] or 0
        
        if available_stock < blood_request.units_needed:
            messages.error(request, f'Insufficient stock. Available: {available_stock} units, Needed: {blood_request.units_needed} units.')
            return redirect('view_blood_requests')
        
        # Approve request
        blood_request.status = 'Approved'
        blood_request.approved_date = timezone.now()
        
        # Add remarks if provided
        if request.method == 'POST':
            remarks = request.POST.get('remarks', '')
            if remarks:
                blood_request.remarks = remarks
        
        blood_request.save()
        
        # Deduct from inventory
        remaining_units = blood_request.units_needed
        inventory_items = blood_bank.inventory.filter(
            blood_group=blood_request.blood_group,
            status='Available'
        ).order_by('expiry_date')
        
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
        
        messages.success(request, f'Request from {blood_request.hospital.hospital_name} has been approved.')
        return redirect('view_blood_requests')
    
    except Exception as e:
        messages.error(request, f'Error approving request: {str(e)}')
        return redirect('view_blood_requests')


@login_required
def reject_blood_request(request, request_id):
    """
    Blood Bank: Reject a blood request
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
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
def mark_request_delivered(request, request_id):
    """
    Blood Bank: Mark a blood request as delivered
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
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
def record_donation(request):
    """
    Blood Bank: Record a new blood donation
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied. Only blood banks can record donations.')
        return redirect('dashboard')
    
    try:
        blood_bank = request.user.blood_bank_profile
    except:
        messages.error(request, 'Blood Bank profile not found.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = DonationForm(request.POST)
        if form.is_valid():
            donation = form.save(commit=False)
            donation.blood_bank = blood_bank
            donation.save()
            
            # Automatically add to inventory
            BloodInventory.objects.create(
                blood_bank=blood_bank,
                blood_group=donation.blood_group,
                total_units=donation.units_donated,
                expiry_date=timezone.now().date() + timezone.timedelta(days=35),  # Blood shelf life ~35 days
                collected_date=donation.date_donated.date(),
                batch_number=f"DON-{donation.id}"
            )
            
            messages.success(request, f'Donation from {donation.donor.username} recorded successfully and added to inventory.')
            return redirect('bloodbank_dashboard')
    else:
        form = DonationForm()
    
    context = {
        'form': form,
        'blood_bank': blood_bank,
    }
    return render(request, 'inventory/bloodbank/record_donation.html', context)


@login_required
def view_donations(request):
    """
    Blood Bank: View all donations
    """
    if request.user.role != 'BloodBank':
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    try:
        blood_bank = request.user.blood_bank_profile
        donations = blood_bank.donations.all().order_by('-donation_date')
        
        # Statistics
        total_donations = donations.count()
        total_units = donations.aggregate(total=Sum('units_donated'))['total'] or 0
        
        context = {
            'blood_bank': blood_bank,
            'donations': donations,
            'total_donations': total_donations,
            'total_units': total_units,
        }
        return render(request, 'inventory/bloodbank/view_donations.html', context)
    
    except Exception as e:
        messages.error(request, 'Blood Bank profile not found.')
        return redirect('dashboard')


# ==================== HOSPITAL VIEWS ====================

@login_required
def search_blood_inventory(request):
    """
    Hospital: Search for blood inventory by blood group
    """
    if request.user.role != 'Hospital':
        messages.error(request, 'Access denied. Only hospitals can search blood inventory.')
        return redirect('dashboard')
    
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
def create_blood_request(request, blood_bank_id):
    """
    Hospital: Create a blood request to a specific blood bank
    """
    if request.user.role != 'Hospital':
        messages.error(request, 'Access denied. Only hospitals can request blood.')
        return redirect('dashboard')
    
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
def track_blood_requests(request):
    """
    Hospital: Track status of all blood requests
    """
    if request.user.role != 'Hospital':
        messages.error(request, 'Access denied. Only hospitals can track requests.')
        return redirect('dashboard')
    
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
def view_request_detail(request, request_id):
    """
    Hospital: View detailed information about a specific blood request
    """
    if request.user.role != 'Hospital':
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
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
def cancel_blood_request(request, request_id):
    """
    Hospital: Cancel a pending blood request
    """
    if request.user.role != 'Hospital':
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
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
def nearby_blood_banks(request):
    """
    Hospital: View all nearby blood banks on a map/list
    """
    if request.user.role != 'Hospital':
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    try:
        hospital = request.user.hospital_profile
        
        # Get all active blood banks
        blood_banks = BloodBank.objects.filter(is_active=True)
        
        blood_banks_with_distance = []
        for blood_bank in blood_banks:
            # Calculate distance
            lat_diff = abs(float(hospital.latitude) - float(blood_bank.latitude))
            long_diff = abs(float(hospital.longitude) - float(blood_bank.longitude))
            distance = round((lat_diff + long_diff) * 111, 2)  # Rough km approximation
            
            # Get inventory summary
            inventory_summary = {}
            for item in blood_bank.inventory.filter(status='Available'):
                if item.blood_group not in inventory_summary:
                    inventory_summary[item.blood_group] = 0
                inventory_summary[item.blood_group] += item.total_units
            
            blood_banks_with_distance.append({
                'blood_bank': blood_bank,
                'distance': distance,
                'inventory_summary': inventory_summary,
            })
        
        # Sort by distance
        blood_banks_with_distance = sorted(blood_banks_with_distance, key=lambda x: x['distance'])
        
        context = {
            'hospital': hospital,
            'blood_banks': blood_banks_with_distance,
        }
        return render(request, 'inventory/hospital/nearby_banks.html', context)
    
    except Exception as e:
        messages.error(request, 'Hospital profile not found.')
        return render(request, 'inventory/dashboard/generic.html')


