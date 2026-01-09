from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator, FileExtensionValidator
from django.utils import timezone
from datetime import timedelta


class User(AbstractUser):
    """
    Custom User Model - Inherits from AbstractUser
    Handles three roles: Donor, Hospital, BloodBank
    """
    ROLE_CHOICES = [
        ('Donor', 'Donor'),
        ('Hospital', 'Hospital'),
        ('BloodBank', 'Blood Bank'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
    )
    phone_number = models.CharField(validators=[phone_regex], max_length=17, blank=True)
    address = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.username} ({self.role})"
    
    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"


class BloodBank(models.Model):
    """
    Blood Bank Model - Links to User
    Stores blood bank information with location tracking for map features
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='blood_bank_profile')
    blood_bank_name = models.CharField(max_length=200, verbose_name="Blood Bank Name")
    address = models.TextField()
    latitude = models.FloatField(help_text="Latitude for map location tracking")
    longitude = models.FloatField(help_text="Longitude for map location tracking")
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
    )
    phone_number = models.CharField(validators=[phone_regex], max_length=17)
    email = models.EmailField()
    website = models.URLField(blank=True, null=True, help_text="Blood bank website URL")
    license_number = models.CharField(max_length=100, unique=True)
    established_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Blood Bank"
        verbose_name_plural = "Blood Banks"
    
    def __str__(self):
        return self.blood_bank_name


class Donor(models.Model):
    """
    Donor Model - Links to User
    Stores donor-specific information including medical eligibility
    """
    BLOOD_GROUP_CHOICES = [
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='donor_profile')
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUP_CHOICES)
    address = models.TextField()
    last_donation_date = models.DateField(null=True, blank=True, help_text="Date of last blood donation")
    medical_report = models.FileField(
        upload_to='medical_reports/',
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'jpg', 'jpeg', 'png'])],
        help_text="Upload medical report for eligibility check (PDF, JPG, PNG)"
    )
    weight = models.FloatField(null=True, blank=True, help_text="Weight in kg")
    age = models.IntegerField(null=True, blank=True)
    is_eligible = models.BooleanField(default=True, help_text="Eligibility status for donation")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Donor"
        verbose_name_plural = "Donors"
    
    def __str__(self):
        return f"{self.user.username} - {self.blood_group}"
    
    def can_donate(self):
        """Check if donor is eligible to donate (56 days since last donation)"""
        if not self.last_donation_date:
            return True
        days_since_last = (timezone.now().date() - self.last_donation_date).days
        return days_since_last >= 56


class Hospital(models.Model):
    """
    Hospital Model - Links to User
    Stores hospital information with location for calculating distance to blood banks
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='hospital_profile')
    hospital_name = models.CharField(max_length=200, verbose_name="Hospital Name")
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
    )
    phone_number = models.CharField(validators=[phone_regex], max_length=17)
    email = models.EmailField()
    address = models.TextField()
    latitude = models.FloatField(help_text="Latitude for calculating distance to blood banks")
    longitude = models.FloatField(help_text="Longitude for calculating distance to blood banks")
    registration_number = models.CharField(max_length=100, unique=True)
    bed_capacity = models.IntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Hospital"
        verbose_name_plural = "Hospitals"
    
    def __str__(self):
        return self.hospital_name


class BloodInventory(models.Model):
    """
    Blood Inventory Model - Owned by a specific Blood Bank
    Tracks total units of blood available by blood group
    """
    BLOOD_GROUP_CHOICES = [
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
    ]
    
    STATUS_CHOICES = [
        ('Available', 'Available'),
        ('Reserved', 'Reserved'),
        ('Expired', 'Expired'),
        ('Low Stock', 'Low Stock'),
    ]
    
    blood_bank = models.ForeignKey(BloodBank, on_delete=models.CASCADE, related_name='inventory')
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUP_CHOICES)
    total_units = models.IntegerField(default=0, verbose_name="Total Units", help_text="Total units of blood available")
    unit_price = models.DecimalField(max_digits=8, decimal_places=2, default='0.00', help_text="Price per unit (in INR) set by the blood bank for this batch")
    expiry_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Available')
    batch_number = models.CharField(max_length=100, blank=True)
    collected_date = models.DateField(null=True, blank=True)
    last_updated = models.DateTimeField(auto_now=True, help_text="Last update timestamp")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Blood Inventory"
        verbose_name_plural = "Blood Inventories"
        ordering = ['expiry_date']
    
    def __str__(self):
        return f"{self.blood_bank.blood_bank_name} - {self.blood_group} ({self.total_units} units)"
    
    def is_expired(self):
        """Check if the blood inventory has expired"""
        return timezone.now().date() > self.expiry_date
    
    def save(self, *args, **kwargs):
        """Auto-update status based on expiry date and quantity"""
        if self.is_expired():
            self.status = 'Expired'
        elif self.total_units <= 5:
            self.status = 'Low Stock'
        elif self.total_units > 5:
            self.status = 'Available'
        super().save(*args, **kwargs)


class BloodRequest(models.Model):
    """
    Blood Request Model - Tracks requests from Hospitals to Blood Banks
    Includes GPRS real-time tracking with updated_at field
    """
    BLOOD_GROUP_CHOICES = [
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
    ]
    
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('On_Route', 'On Route'),
        ('Delivered', 'Delivered'),
        ('Rejected', 'Rejected'),
        ('Cancelled', 'Cancelled'),
    ]
    
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name='blood_requests')
    blood_bank = models.ForeignKey(BloodBank, on_delete=models.CASCADE, related_name='received_requests')
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUP_CHOICES)
    units_needed = models.IntegerField(help_text="Number of blood units needed")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    is_emergency = models.BooleanField(default=False, help_text="Emergency request flag")
    reason = models.TextField(blank=True, help_text="Reason for blood request")
    requested_date = models.DateTimeField(auto_now_add=True)
    approved_date = models.DateTimeField(null=True, blank=True)
    delivered_date = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, help_text="Crucial for GPRS real-time tracking")
    remarks = models.TextField(blank=True)
    
    class Meta:
        verbose_name = "Blood Request"
        verbose_name_plural = "Blood Requests"
        ordering = ['-is_emergency', '-requested_date']
    
    def __str__(self):
        emergency_tag = " [EMERGENCY]" if self.is_emergency else ""
        return f"{self.hospital.hospital_name} -> {self.blood_bank.blood_bank_name} - {self.blood_group} ({self.units_needed} units){emergency_tag}"


class Donation(models.Model):
    """
    Donation Model - Tracks individual donations by Donors to a Blood Bank
    Includes status for approval workflow
    """
    BLOOD_GROUP_CHOICES = [
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
    ]
    
    STATUS_CHOICES = [
        ('Pending Approval', 'Pending Approval'),
        ('Approved', 'Approved'),
    ]
    
    donor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='donations', limit_choices_to={'role': 'Donor'})
    blood_bank = models.ForeignKey(BloodBank, on_delete=models.CASCADE, related_name='donations')
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUP_CHOICES)
    units_donated = models.IntegerField(default=1, help_text="Number of blood units donated")
    date_donated = models.DateTimeField(default=timezone.now, verbose_name="Donation Date")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending Approval')
    next_eligible_date = models.DateField(null=True, blank=True, help_text="Next eligible donation date (typically 56 days)")
    hemoglobin_level = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True, help_text="Hemoglobin level in g/dL")
    blood_pressure = models.CharField(max_length=20, blank=True, help_text="Blood pressure reading")
    weight = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text="Weight in kg")
    is_eligible = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Donation"
        verbose_name_plural = "Donations"
        ordering = ['-date_donated']
    
    def __str__(self):
        return f"{self.donor.username} donated {self.blood_group} at {self.blood_bank.blood_bank_name} on {self.date_donated.strftime('%Y-%m-%d')} - {self.status}"
    
    def save(self, *args, **kwargs):
        """Auto-calculate next eligible donation date (56 days after donation)"""
        if not self.next_eligible_date:
            self.next_eligible_date = (self.date_donated + timedelta(days=56)).date()
        super().save(*args, **kwargs)
