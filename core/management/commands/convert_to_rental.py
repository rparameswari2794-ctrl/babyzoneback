# management/commands/convert_to_rental.py
from django.core.management.base import BaseCommand
from django.db import transaction
from ...models import Product, RentalProduct, Category

class Command(BaseCommand):
    help = 'Convert products in Rental Services category to rental products'

    def handle(self, *args, **options):
        try:
            # Get the Rental Services category
            rental_category = Category.objects.get(name='Rental Services')
            
            # Get all products in this category
            products = Product.objects.filter(category=rental_category, is_active=True)
            
            self.stdout.write(f"Found {products.count()} products in Rental Services category")
            
            converted = 0
            skipped = 0
            
            for product in products:
                # Check if already a rental product
                if hasattr(product, 'rental_info'):
                    self.stdout.write(f"Skipping {product.name} - Already has rental info")
                    skipped += 1
                    continue
                
                # Create rental product with default values
                rental = RentalProduct.objects.create(
                    product=product,
                    rental_price_per_day=product.price * 0.1,  # 10% of price per day
                    rental_price_per_week=product.price * 0.5,  # 50% of price per week
                    rental_price_per_month=product.price * 1.5,  # 150% of price per month
                    security_deposit=product.price * 0.5,  # 50% as security deposit
                    available_quantity=product.stock,
                    min_rental_days=1,
                    max_rental_days=30,
                    terms_conditions="Standard rental terms apply. Please return in good condition."
                )
                
                # Update product
                product.is_rental_available = True
                product.save()
                
                converted += 1
                self.stdout.write(f"Converted: {product.name} - Rental created")
            
            self.stdout.write(self.style.SUCCESS(
                f"\nConversion complete! Converted: {converted}, Skipped: {skipped}"
            ))
            
        except Category.DoesNotExist:
            self.stdout.write(self.style.ERROR("Rental Services category not found!"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error: {str(e)}"))