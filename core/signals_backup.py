# core/signals.py

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import Product, RentalProduct, Category

@receiver(post_save, sender=Product)
def create_rental_info_on_product_save(sender, instance, created, **kwargs):
    """
    Create rental info automatically when:
    1. A new product is created in Rental Services category
    2. An existing product's category changes to Rental Services
    """
    # Check if product is in Rental Services category
    if instance.category and instance.category.name == 'Rental Services':
        # Check if rental info already exists
        if not hasattr(instance, 'rental_info'):
            # Calculate default rental prices
            rental_price_per_day = instance.price * 0.1  # 10% of price per day
            rental_price_per_week = instance.price * 0.5  # 50% of price per week
            rental_price_per_month = instance.price * 1.5  # 150% of price per month
            security_deposit = instance.price * 0.5  # 50% as security deposit
            
            # Create rental product
            RentalProduct.objects.create(
                product=instance,
                rental_price_per_day=rental_price_per_day,
                rental_price_per_week=rental_price_per_week,
                rental_price_per_month=rental_price_per_month,
                security_deposit=security_deposit,
                available_quantity=instance.stock,
                min_rental_days=1,
                max_rental_days=30,
                terms_conditions="Standard rental terms apply. Please return in good condition."
            )
            
            # Update product flag
            instance.is_rental_available = True
            instance.save(update_fields=['is_rental_available'])
            
            print(f"✅ Auto-created rental info for: {instance.name}")

@receiver(pre_save, sender=Product)
def update_rental_info_on_category_change(sender, instance, **kwargs):
    """
    When a product's category changes to/from Rental Services,
    update rental availability accordingly
    """
    if instance.pk:
        try:
            old_instance = Product.objects.get(pk=instance.pk)
            old_category = old_instance.category.name if old_instance.category else None
            new_category = instance.category.name if instance.category else None
            
            # Category changed to Rental Services
            if old_category != 'Rental Services' and new_category == 'Rental Services':
                instance.is_rental_available = True
                print(f"🔄 Product {instance.name} added to Rental Services")
            
            # Category changed from Rental Services
            elif old_category == 'Rental Services' and new_category != 'Rental Services':
                instance.is_rental_available = False
                print(f"🔄 Product {instance.name} removed from Rental Services")
                
        except Product.DoesNotExist:
            pass

@receiver(post_save, sender=Product)
def update_rental_quantity_on_stock_change(sender, instance, **kwargs):
    """
    Update rental available quantity when product stock changes
    """
    if hasattr(instance, 'rental_info'):
        # Only update if stock changed
        if instance.pk:
            try:
                old_instance = Product.objects.get(pk=instance.pk)
                if old_instance.stock != instance.stock:
                    instance.rental_info.available_quantity = instance.stock
                    instance.rental_info.save(update_fields=['available_quantity'])
                    print(f"📦 Updated rental quantity for: {instance.name} to {instance.stock}")
            except Product.DoesNotExist:
                pass

@receiver(post_save, sender=RentalProduct)
def update_product_rental_flag(sender, instance, created, **kwargs):
    """
    When rental product is created or updated, update the parent product's flag
    """
    if created:
        instance.product.is_rental_available = True
        instance.product.save(update_fields=['is_rental_available'])
        print(f"✅ Updated product rental flag for: {instance.product.name}")