from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date
from .models import BloodInventory, BloodRequest, Donation, Hospital


class BloodInventoryForm(forms.ModelForm):
    """
    Form for adding new blood stock to inventory
    """
    class Meta:
        model = BloodInventory
        fields = ['blood_group', 'total_units', 'unit_price', 'expiry_date', 'batch_number', 'collected_date']
        widgets = {
            'expiry_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'collected_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'blood_group': forms.Select(attrs={'class': 'form-control'}),
            'total_units': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'batch_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., BATCH-2026-001'}),
        }
        labels = {
            'blood_group': 'Blood Group',
            'total_units': 'Total Units',
            'unit_price': 'Unit Price (₹)',
            'expiry_date': 'Expiry Date',
            'batch_number': 'Batch Number',
            'collected_date': 'Collection Date',
        }
    
    def clean_expiry_date(self):
        """Validate that expiry date is in the future"""
        expiry_date = self.cleaned_data.get('expiry_date')
        if expiry_date and expiry_date <= date.today():
            raise ValidationError('Expiry date must be in the future.')
        return expiry_date
    
    def clean_collected_date(self):
        """Validate that collected date is not in the future"""
        collected_date = self.cleaned_data.get('collected_date')
        if collected_date and collected_date > date.today():
            raise ValidationError('Collection date cannot be in the future.')
        return collected_date
    
    def clean_total_units(self):
        """Validate that total_units is positive"""
        total_units = self.cleaned_data.get('total_units')
        if total_units and total_units <= 0:
            raise ValidationError('Total units must be greater than 0.')
        return total_units


class BloodInventoryUpdateForm(forms.ModelForm):
    """
    Form for updating existing blood stock quantities
    """
    class Meta:
        model = BloodInventory
        fields = ['total_units', 'unit_price', 'status', 'expiry_date']
        widgets = {
            'total_units': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'expiry_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }
        labels = {
            'total_units': 'Total Units',
            'unit_price': 'Unit Price (₹)',
            'status': 'Status',
            'expiry_date': 'Expiry Date',
        }
    
    def clean_total_units(self):
        """Validate that total_units is not negative"""
        total_units = self.cleaned_data.get('total_units')
        if total_units is not None and total_units < 0:
            raise ValidationError('Total units cannot be negative.')
        return total_units


class BloodRequestActionForm(forms.Form):
    """
    Form for approving or rejecting blood requests
    """
    ACTION_CHOICES = [
        ('approve', 'Approve'),
        ('reject', 'Reject'),
    ]
    
    action = forms.ChoiceField(
        choices=ACTION_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label='Action'
    )
    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Add remarks (optional)'
        }),
        label='Remarks'
    )


class DonationForm(forms.ModelForm):
    """
    Form for recording new blood donations
    """
    class Meta:
        model = Donation
        fields = ['donor', 'blood_group', 'units_donated', 'date_donated', 
                  'hemoglobin_level', 'blood_pressure', 'weight', 'is_eligible', 'notes']
        widgets = {
            'donor': forms.Select(attrs={'class': 'form-control'}),
            'blood_group': forms.Select(attrs={'class': 'form-control'}),
            'units_donated': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'value': '1'}),
            'date_donated': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'hemoglobin_level': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'e.g., 13.5'}),
            'blood_pressure': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 120/80'}),
            'weight': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Weight in kg'}),
            'is_eligible': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Additional notes'}),
        }
        labels = {
            'donor': 'Donor',
            'blood_group': 'Blood Group',
            'units_donated': 'Units Donated',
            'date_donated': 'Donation Date & Time',
            'hemoglobin_level': 'Hemoglobin Level (g/dL)',
            'blood_pressure': 'Blood Pressure',
            'weight': 'Weight (kg)',
            'is_eligible': 'Eligible to Donate',
            'notes': 'Notes',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter donor choices to only show users with Donor role
        self.fields['donor'].queryset = self.fields['donor'].queryset.filter(role='Donor')
    
    def clean_hemoglobin_level(self):
        """Validate hemoglobin level"""
        hemoglobin = self.cleaned_data.get('hemoglobin_level')
        if hemoglobin and (hemoglobin < 8.0 or hemoglobin > 20.0):
            raise ValidationError('Hemoglobin level should be between 8.0 and 20.0 g/dL.')
        return hemoglobin
    
    def clean_weight(self):
        """Validate weight"""
        weight = self.cleaned_data.get('weight')
        if weight and weight < 45.0:
            raise ValidationError('Donor must weigh at least 45 kg to donate.')
        return weight


class HospitalBloodRequestForm(forms.ModelForm):
    """
    Form for hospitals to request blood from blood banks
    """
    class Meta:
        model = BloodRequest
        fields = ['blood_bank', 'blood_group', 'units_needed', 'is_emergency', 'reason']
        widgets = {
            'blood_bank': forms.Select(attrs={'class': 'form-control'}),
            'blood_group': forms.Select(attrs={'class': 'form-control'}),
            'units_needed': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'is_emergency': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Describe the reason for blood request'}),
        }
        labels = {
            'blood_bank': 'Blood Bank',
            'blood_group': 'Blood Group Required',
            'units_needed': 'Units Needed',
            'is_emergency': 'Emergency Request',
            'reason': 'Reason for Request',
        }
    
    def clean_units_needed(self):
        """Validate units needed"""
        units = self.cleaned_data.get('units_needed')
        if units and units <= 0:
            raise ValidationError('Units needed must be greater than 0.')
        if units and units > 100:
            raise ValidationError('Cannot request more than 100 units at once.')
        return units
