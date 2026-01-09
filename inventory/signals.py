from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, BloodBank, Hospital


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Automatically create profile (BloodBank or Hospital) when a new User is registered
    based on their role
    """
    if created:
        if instance.role == 'BloodBank':
            # Create BloodBank profile with default values
            BloodBank.objects.create(
                user=instance,
                blood_bank_name=f"{instance.username}'s Blood Bank",
                latitude=0.0,  # Default, should be updated later
                longitude=0.0,  # Default, should be updated later
                phone_number=instance.phone_number if instance.phone_number else '+0000000000',
                email=instance.email if instance.email else f"{instance.username}@example.com",
                address=instance.address if instance.address else 'Address not provided',
                license_number=f"LIC-{instance.id}-{instance.username[:5].upper()}"
            )
        
        elif instance.role == 'Hospital':
            # Create Hospital profile with default values
            Hospital.objects.create(
                user=instance,
                hospital_name=f"{instance.username}'s Hospital",
                latitude=0.0,  # Default, should be updated later
                longitude=0.0,  # Default, should be updated later
                phone_number=instance.phone_number if instance.phone_number else '+0000000000',
                email=instance.email if instance.email else f"{instance.username}@example.com",
                address=instance.address if instance.address else 'Address not provided',
                registration_number=f"REG-{instance.id}-{instance.username[:5].upper()}"
            )
        
        # For Donor role, no separate profile is needed
        # The User model itself contains the donor information


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """
    Save the profile when the User is saved
    """
    try:
        if instance.role == 'BloodBank' and hasattr(instance, 'blood_bank_profile'):
            instance.blood_bank_profile.save()
        elif instance.role == 'Hospital' and hasattr(instance, 'hospital_profile'):
            instance.hospital_profile.save()
    except Exception as e:
        # Profile doesn't exist yet or error occurred
        pass
