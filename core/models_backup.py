from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.text import slugify
from django.core.validators import MinValueValidator, MaxValueValidator
from datetime import datetime, timedelta
from django.utils import timezone  # Add this import

# ==================== USER & AUTH MODELS ====================

class User(AbstractUser):
    USER_TYPE_CHOICES = (
        ('customer', 'Customer'),
        ('employee', 'Employee'),
        ('admin', 'Admin'),
    )
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='customer')
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    profile_picture = models.ImageField(upload_to='profiles/', null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.username
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

class Address(models.Model):
    ADDRESS_TYPES = (
        ('home', 'Home'),
        ('work', 'Work'),
        ('other', 'Other'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    address_type = models.CharField(max_length=20, choices=ADDRESS_TYPES, default='home')
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=15)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.full_name} - {self.address_type}"

# ==================== EMPLOYEE MODELS ====================

class Employee(models.Model):
    EMPLOYEE_TYPE_CHOICES = (
        ('manager', 'Manager'),
        ('staff', 'Staff'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='employee_profile')
    employee_type = models.CharField(max_length=20, choices=EMPLOYEE_TYPE_CHOICES, default='staff')
    employee_id = models.CharField(max_length=20, unique=True, blank=True)
    position = models.CharField(max_length=100)
    department = models.CharField(max_length=100)
    salary = models.DecimalField(max_digits=10, decimal_places=2)
    hire_date = models.DateField()
    emergency_contact = models.CharField(max_length=15)
    emergency_contact_name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Permissions
    can_manage_products = models.BooleanField(default=False)
    can_manage_orders = models.BooleanField(default=False)
    can_manage_employees = models.BooleanField(default=False)
    can_manage_rentals = models.BooleanField(default=False)
    can_manage_forum = models.BooleanField(default=False)
    can_manage_parenting = models.BooleanField(default=False)
    can_view_reports = models.BooleanField(default=False)
    
    def save(self, *args, **kwargs):
        # Set permissions based on employee type
        if self.employee_type == 'manager':
            self.can_manage_products = True
            self.can_manage_orders = True
            self.can_manage_employees = True
            self.can_manage_rentals = True
            self.can_manage_forum = True
            self.can_manage_parenting = True
            self.can_view_reports = True
        elif self.employee_type == 'staff':
            self.can_manage_orders = True
            self.can_manage_rentals = True
        
        # Generate employee ID if not exists
        if not self.employee_id:
            prefix = 'MGR' if self.employee_type == 'manager' else 'STF'
            last_employee = Employee.objects.filter(employee_type=self.employee_type).order_by('-id').first()
            if last_employee and last_employee.employee_id:
                try:
                    last_num = int(last_employee.employee_id[3:])
                    new_num = last_num + 1
                except:
                    new_num = 1
            else:
                new_num = 1
            self.employee_id = f"{prefix}{new_num:04d}"
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.get_employee_type_display()}"

class EmployeeAttendance(models.Model):
    ATTENDANCE_STATUS = (
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('half_day', 'Half Day'),
        ('holiday', 'Holiday'),
    )
    
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='attendance')
    date = models.DateField()
    check_in_time = models.TimeField(null=True, blank=True)
    check_out_time = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=ATTENDANCE_STATUS, default='present')
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['employee', 'date']
    
    def __str__(self):
        return f"{self.employee.user.username} - {self.date}"

class EmployeeLeave(models.Model):
    LEAVE_TYPES = (
        ('sick', 'Sick Leave'),
        ('casual', 'Casual Leave'),
        ('annual', 'Annual Leave'),
        ('emergency', 'Emergency Leave'),
        ('maternity', 'Maternity Leave'),
        ('paternity', 'Paternity Leave'),
    )
    
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='leaves')
    leave_type = models.CharField(max_length=20, choices=LEAVE_TYPES)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    approved_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_leaves')
    approved_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.employee.user.username} - {self.get_leave_type_display()}"

# ==================== PRODUCT MODELS ====================

class Category(models.Model):
    CATEGORY_CHOICES = (
        # Main categories
        ('Baby Girl Fashion', 'girls_fashion'),
        ('Baby Fashion', 'boys_fashion'),
        ('toys', 'Toys'),
        # Footwear & Accessories group
        ('Girls Accessories','girls_accessories' ),
        ('Boys Accessories','boys_accessories'),
        ('Footwear Girls','girls_footwear'),
        ('Footwear Boys','boys_footwear'),
        # Moms & Baby Care group
        ('Moms Care','moms_care'),
        ('Baby Care','baby_care'),
        # Furniture & Bedding group
        ('Furniture','furniture'),
        ('Bedding','bedding'),
        # Other
        ('Rental Services','rental_services'),
        ('Offers','offers'),
    )
    
    name = models.CharField(max_length=100, choices=CATEGORY_CHOICES, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.get_name_display())
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.get_name_display()
    
    @property
    def display_category(self):
        """Returns the main category name for grouping"""
        if self.name in ['girls_accessories', 'boys_accessories', 'girls_footwear', 'boys_footwear']:
            return 'Footwear & Accessories'
        elif self.name in ['moms_care', 'baby_care']:
            return 'Moms & Baby Care'
        elif self.name in ['furniture', 'bedding']:
            return 'Furniture & Bedding'
        else:
            return self.get_name_display()


class AgeGroup(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stock = models.IntegerField(default=0)
    min_stock_level = models.IntegerField(default=5, help_text="Alert when stock falls below this level")
    age_groups = models.ManyToManyField(AgeGroup, related_name='products', blank=True)
    brand = models.CharField(max_length=100, blank=True)
    material = models.CharField(max_length=100, blank=True)
    weight = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Weight in grams")
    dimensions = models.CharField(max_length=100, blank=True, help_text="Length x Width x Height in cm")
    
    # Images
    image = models.ImageField(upload_to='products/')
    image2 = models.ImageField(upload_to='products/', null=True, blank=True)
    image3 = models.ImageField(upload_to='products/', null=True, blank=True)
    image4 = models.ImageField(upload_to='products/', null=True, blank=True)
    image5 = models.ImageField(upload_to='products/', null=True, blank=True)
    
    # Features
    is_new_arrival = models.BooleanField(default=False)
    is_top_selling = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    is_rental_available = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    # Meta
    views = models.IntegerField(default=0)
    created_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='products_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    @property
    def final_price(self):
        return self.discount_price if self.discount_price else self.price
    
    @property
    def discount_percentage(self):
        if self.discount_price:
            return int(((self.price - self.discount_price) / self.price) * 100)
        return 0
    
    @property
    def is_low_stock(self):
        return self.stock <= self.min_stock_level
    
    @property
    def average_rating(self):
        reviews = self.reviews.all()
        if reviews:
            return sum(review.rating for review in reviews) / len(reviews)
        return 0
    
    @property
    def total_reviews(self):
        return self.reviews.count()
    
    def __str__(self):
        return self.name

class StockMovement(models.Model):
    MOVEMENT_TYPES = (
        ('purchase', 'Purchase'),
        ('sale', 'Sale'),
        ('return', 'Return'),
        ('adjustment', 'Adjustment'),
        ('damage', 'Damage'),
        ('transfer', 'Transfer'),
    )
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stock_movements')
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPES)
    quantity = models.IntegerField()
    previous_stock = models.IntegerField()
    new_stock = models.IntegerField()
    reference_number = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='stock_movements')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.product.name} - {self.get_movement_type_display()} - {self.quantity}"

# ==================== REVIEW & VOTE MODELS ====================

class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews', null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)], validators=[MinValueValidator(1), MaxValueValidator(5)])
    title = models.CharField(max_length=200, blank=True)
    comment = models.TextField()
    photo = models.ImageField(upload_to='reviews/', null=True, blank=True)
    like_count = models.PositiveIntegerField(default=0)
    dislike_count = models.PositiveIntegerField(default=0)
    is_verified_purchase = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False)
    helpful_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['product', 'user']

    def __str__(self):
        return f"{self.user.username} - {self.product.name if self.product else 'General'} - {self.rating} stars"

class ReviewVote(models.Model):
    VOTE_CHOICES = (
        ('like', 'Like'),
        ('dislike', 'Dislike'),
    )
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name='votes')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    vote_type = models.CharField(max_length=7, choices=VOTE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('review', 'user')

# ==================== CART & WISHLIST MODELS ====================

class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # Add this field
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())
    
    @property
    def total_discount(self):
        return sum(item.discount_amount for item in self.items.all())
    
    def update_total(self):
        self.total_amount = sum(item.subtotal for item in self.items.all())
        self.save()
        return self.total_amount
    
    def __str__(self):
        return f"Cart - {self.user.username}"

# models.py - CartItem model

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1, validators=[MinValueValidator(1)])
    is_rental = models.BooleanField(default=False)
    rental_days = models.IntegerField(default=0)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    rental_price_per_day = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    security_deposit = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    @property
    def subtotal(self):
        if self.is_rental:
            return self.quantity * self.rental_price_per_day * self.rental_days
        return self.quantity * self.product.final_price
    
    @property
    def total_price(self):
        if self.is_rental:
            return self.quantity * self.rental_price_per_day * self.rental_days
        return self.quantity * self.product.final_price
    
    def __str__(self):
        if self.is_rental:
            return f"{self.product.name} x {self.quantity} (Rental: {self.rental_days} days)"
        return f"{self.product.name} x {self.quantity}"

class Wishlist(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wishlist')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    @property
    def total_items(self):
        return self.items.count()
    
    def __str__(self):
        return f"Wishlist - {self.user.username}"

class WishlistItem(models.Model):
    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['wishlist', 'product']
    
    def __str__(self):
        return f"{self.product.name} in {self.wishlist.user.username}'s wishlist"

# ==================== ORDER MODELS ====================

class Order(models.Model):
    ORDER_STATUS = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('confirmed', 'Confirmed'),
        ('shipped', 'Shipped'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('returned', 'Returned'),
    )
    
    PAYMENT_STATUS = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )
    
    PAYMENT_METHOD = (
        ('cod', 'Cash on Delivery'),
        ('card', 'Credit/Debit Card'),
        ('upi', 'UPI'),
        ('netbanking', 'Net Banking'),
        ('wallet', 'Wallet'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    order_number = models.CharField(max_length=20, unique=True, blank=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    shipping_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=10, decimal_places=2)
    
    status = models.CharField(max_length=20, choices=ORDER_STATUS, default='pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD, default='cod')
    payment_id = models.CharField(max_length=100, blank=True)
    
    # Shipping details
    shipping_address = models.TextField()
    shipping_name = models.CharField(max_length=200)
    shipping_phone = models.CharField(max_length=15)
    shipping_email = models.EmailField()
    
    # Tracking
    tracking_number = models.CharField(max_length=100, blank=True)
    tracking_url = models.URLField(blank=True)
    estimated_delivery = models.DateField(null=True, blank=True)
    delivered_date = models.DateField(null=True, blank=True)
    
    # Notes
    notes = models.TextField(blank=True)
    admin_notes = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        """Override save to automatically create status history"""
        is_new = self.pk is None
        old_status = None
        
        # Check if we have custom notes to add
        custom_notes = kwargs.pop('custom_notes', None)
        
        if not is_new:
            try:
                old_instance = Order.objects.get(pk=self.pk)
                old_status = old_instance.status
            except Order.DoesNotExist:
                pass
        
        # Save the order
        super().save(*args, **kwargs)
        
        # Create history entry for new orders
        if is_new:
            notes = f"Order placed with status: {self.get_status_display()}"
            if custom_notes:
                notes = f"{notes}. {custom_notes}"
            
            # Check if we already have a history entry for this status (prevent duplicates)
            existing_history = OrderStatusHistory.objects.filter(
                order=self,
                status=self.status
            ).order_by('-created_at').first()
            
            if not existing_history or existing_history.created_at < timezone.now() - timedelta(seconds=2):
                OrderStatusHistory.objects.create(
                    order=self,
                    status=self.status,
                    notes=notes
                )
                print(f"✅ History created for new order {self.order_number}: {self.status}")
        
        # Create history entry if status changed
        elif old_status and old_status != self.status:
            notes = f"Status changed from {old_status} to {self.status}"
            if custom_notes:
                notes = f"{notes}. {custom_notes}"
            
            # Check if we already have a history entry for this status change in the last 5 seconds
            from django.utils import timezone
            from datetime import timedelta
            
            recent_history = OrderStatusHistory.objects.filter(
                order=self,
                status=self.status,
                created_at__gte=timezone.now() - timedelta(seconds=5)
            ).exists()
            
            if not recent_history:
                OrderStatusHistory.objects.create(
                    order=self,
                    status=self.status,
                    notes=notes
                )
                print(f"✅ History created for order {self.order_number}: {old_status} → {self.status}")
            else:
                # Update the most recent history entry instead of creating a new one
                latest_history = OrderStatusHistory.objects.filter(
                    order=self,
                    status=self.status
                ).order_by('-created_at').first()
                
                if latest_history:
                    # Append to existing notes instead of replacing
                    latest_history.notes = f"{latest_history.notes}\n{notes}"
                    latest_history.save()
                    print(f"✅ Updated existing history for order {self.order_number}: {old_status} → {self.status}")
            
# models.py - Update OrderItem to store rental details

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    product_name = models.CharField(max_length=200)
    product_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.IntegerField()
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True)  # Add this field to store rental details
    is_rental = models.BooleanField(default=False)  # Add this field
    rental_days = models.IntegerField(default=0)  # Add this field
    start_date = models.DateField(null=True, blank=True)  # Add this field
    end_date = models.DateField(null=True, blank=True)  # Add this field
    rental_price_per_day = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # Add this field
    security_deposit = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # Add this field
    notes = models.TextField(blank=True)
    
    def __str__(self):
        if self.is_rental:
            return f"{self.product_name} x {self.quantity} (Rental: {self.rental_days} days)"
        return f"{self.product_name} x {self.quantity}"

class OrderStatusHistory(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='status_history')
    status = models.CharField(max_length=20, choices=Order.ORDER_STATUS)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.order.order_number} - {self.status} at {self.created_at}"

# models.py - Add this after Order model

class Payment(models.Model):
    PAYMENT_METHODS = (
        ('cod', 'Cash on Delivery'),
        ('razorpay', 'Razorpay'),
        ('card', 'Credit/Debit Card'),
        ('upi', 'UPI'),
        ('netbanking', 'NetBanking'),
        ('wallet', 'Wallet'),
    )
    
    PAYMENT_STATUS = (
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('cancelled', 'Cancelled'),
    )
    
    # Order relation
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='payment', null=True, blank=True)
    
    # Razorpay payment details
    razorpay_payment_id = models.CharField(max_length=100, blank=True)
    razorpay_order_id = models.CharField(max_length=100, blank=True)
    razorpay_signature = models.CharField(max_length=200, blank=True)
    
    # Payment details
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    
    # Transaction details
    transaction_id = models.CharField(max_length=100, blank=True)
    bank_name = models.CharField(max_length=100, blank=True)
    wallet_name = models.CharField(max_length=100, blank=True)
    card_last_four = models.CharField(max_length=4, blank=True)
    card_type = models.CharField(max_length=20, blank=True)  # credit, debit
    vpa = models.CharField(max_length=100, blank=True)  # For UPI payments
    
    # Customer details at time of payment
    customer_name = models.CharField(max_length=200, blank=True)
    customer_email = models.EmailField(blank=True)
    customer_phone = models.CharField(max_length=15, blank=True)
    
    # Payment timestamps
    payment_initiated_at = models.DateTimeField(auto_now_add=True)
    payment_completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Additional data
    notes = models.TextField(blank=True)
    response_data = models.JSONField(default=dict, blank=True)  # Store raw payment response
    
    class Meta:
        ordering = ['-payment_initiated_at']
        indexes = [
            models.Index(fields=['razorpay_order_id']),
            models.Index(fields=['razorpay_payment_id']),
            models.Index(fields=['payment_status']),
        ]
    
    def __str__(self):
        return f"Payment {self.id} - Order {self.order.order_number if self.order else 'Pending'} - {self.payment_status}"

# ==================== RENTAL MODELS ====================

class RentalProduct(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='rental_info')
    rental_price_per_day = models.DecimalField(max_digits=10, decimal_places=2)
    rental_price_per_week = models.DecimalField(max_digits=10, decimal_places=2)
    rental_price_per_month = models.DecimalField(max_digits=10, decimal_places=2)
    security_deposit = models.DecimalField(max_digits=10, decimal_places=2)
    available_quantity = models.IntegerField(default=0)
    min_rental_days = models.IntegerField(default=1)
    max_rental_days = models.IntegerField(default=30)
    terms_conditions = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Rental: {self.product.name}"

class RentalOrder(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('active', 'Active'),
        ('overdue', 'Overdue'),
        ('returned', 'Returned'),
        ('cancelled', 'Cancelled'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rental_orders')
    rental_product = models.ForeignKey(RentalProduct, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    security_deposit_paid = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    return_date = models.DateField(null=True, blank=True)
    damage_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    @property
    def is_overdue(self):
        return self.status == 'active' and self.end_date < datetime.now().date()
    
    def __str__(self):
        return f"{self.user.username} - {self.rental_product.product.name}"

# Add these models to your models.py after the existing rental models

# ==================== RENTAL CART MODELS ====================

class RentalCart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='rental_cart')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    @property
    def total_items(self):
        return self.items.count()
    
    @property
    def total_rental_amount(self):
        return sum(item.total_price for item in self.items.all())
    
    @property
    def total_security_deposit(self):
        return sum(item.security_deposit for item in self.items.all())
    
    @property
    def grand_total(self):
        return self.total_rental_amount + self.total_security_deposit
    
    def __str__(self):
        return f"Rental Cart - {self.user.username}"

class RentalCartItem(models.Model):
    rental_cart = models.ForeignKey(RentalCart, on_delete=models.CASCADE, related_name='items')
    rental_product = models.ForeignKey(RentalProduct, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    rental_days = models.IntegerField(default=1)
    start_date = models.DateField()
    end_date = models.DateField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    security_deposit = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def save(self, *args, **kwargs):
        # Calculate total price
        self.total_price = self.rental_product.rental_price_per_day * self.rental_days * self.quantity
        self.security_deposit = self.rental_product.security_deposit * self.quantity
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.rental_product.product.name} - {self.rental_days} days"

# ==================== FORUM MODELS ====================

class ForumGroup(models.Model):
    GROUP_TYPES = (
        ('pregnancy', 'Pregnancy'),
        ('parenting', 'Parenting'),
        ('childcare', 'Childcare'),
        ('product_reviews', 'Product Reviews'),
        ('new_parents', 'New Parents'),
        ('toddlers', 'Toddlers'),
        ('school_age', 'School Age'),
    )
    
    name = models.CharField(max_length=100, choices=GROUP_TYPES, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()
    icon = models.CharField(max_length=50, blank=True)
    members = models.ManyToManyField(User, related_name='forum_groups', blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.get_name_display())
        super().save(*args, **kwargs)
    
    @property
    def member_count(self):
        return self.members.count()
    
    @property
    def post_count(self):
        return self.posts.count()
    
    def __str__(self):
        return self.get_name_display()

class ForumPost(models.Model):
    group = models.ForeignKey(ForumGroup, on_delete=models.CASCADE, related_name='posts')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_posts')
    title = models.CharField(max_length=200)
    content = models.TextField()
    is_pinned = models.BooleanField(default=False)
    is_locked = models.BooleanField(default=False)
    views = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    @property
    def comment_count(self):
        return self.comments.count()
    
    def __str__(self):
        return self.title

class ForumComment(models.Model):
    post = models.ForeignKey(ForumPost, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_comments')
    content = models.TextField()
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Comment by {self.user.username} on {self.post.title}"

class ForumChat(models.Model):
    group = models.ForeignKey(ForumGroup, on_delete=models.CASCADE, related_name='chats')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_chats')
    message = models.TextField()
    is_edited = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.user.username}: {self.message[:50]}"

# ==================== PARENTING MODELS ====================

class ParentingClass(models.Model):
    CLASS_TYPES = (
        ('child_development', 'Child Development'),
        ('discipline', 'Discipline'),
        ('parenting_techniques', 'Parenting Techniques'),
        ('parenting_tips', 'Parenting Tips'),
        ('nutrition', 'Child Nutrition'),
        ('first_aid', 'Baby First Aid'),
        ('sleep_training', 'Sleep Training'),
        ('behavior_management', 'Behavior Management'),
    )
    
    title = models.CharField(max_length=200)
    class_type = models.CharField(max_length=50, choices=CLASS_TYPES)
    description = models.TextField()
    instructor = models.CharField(max_length=100)
    instructor_bio = models.TextField(blank=True)
    schedule_date = models.DateTimeField()
    duration = models.IntegerField(help_text="Duration in minutes")
    max_participants = models.IntegerField(default=20)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    location = models.CharField(max_length=200, blank=True)
    meeting_link = models.URLField(blank=True, help_text="For online classes")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    @property
    def enrolled_count(self):
        return self.enrollments.count()
    
    @property
    def is_full(self):
        return self.enrolled_count >= self.max_participants
    
    def __str__(self):
        return self.title


class ClassEnrollment(models.Model):
    parent = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrolled_classes')
    parenting_class = models.ForeignKey(ParentingClass, on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    is_attended = models.BooleanField(default=False)
    payment_status = models.BooleanField(default=False)
    payment_id = models.CharField(max_length=100, blank=True)
    
    class Meta:
        unique_together = ['parent', 'parenting_class']
    
    def __str__(self):
        return f"{self.parent.username} - {self.parenting_class.title}"

class Workshop(models.Model):
    """Model for workshops (e.g., Child care, First step with baby)"""
    title = models.CharField(max_length=200)
    doctor = models.CharField(max_length=100)
    designation = models.CharField(max_length=100)
    date = models.DateField()
    time = models.CharField(max_length=50)  # e.g., "10.00 Am - 1.00Pm"
    max_participants = models.IntegerField(default=20)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='workshops/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

class WorkshopEnrollment(models.Model):
    """Enrollment for a workshop"""
    parent = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrolled_workshops')
    workshop = models.ForeignKey(Workshop, on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    is_attended = models.BooleanField(default=False)
    payment_status = models.BooleanField(default=False)
    payment_id = models.CharField(max_length=100, blank=True)

    class Meta:
        unique_together = ['parent', 'workshop']

    def __str__(self):
        return f"{self.parent.username} - {self.workshop.title}"

# ==================== OFFER & COUPON MODELS ====================

class Offer(models.Model):
    OFFER_TYPES = (
        ('percentage', 'Percentage Discount'),
        ('fixed', 'Fixed Amount'),
        ('buy_x_get_y', 'Buy X Get Y'),
        ('free_shipping', 'Free Shipping'),
    )
    
    title = models.CharField(max_length=200)
    offer_type = models.CharField(max_length=20, choices=OFFER_TYPES)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    min_purchase = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    applicable_products = models.ManyToManyField(Product, blank=True, related_name='offers')
    applicable_categories = models.ManyToManyField(Category, blank=True, related_name='offers')
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title

class Coupon(models.Model):
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    discount_type = models.CharField(max_length=20, choices=Offer.OFFER_TYPES)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    min_purchase = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    usage_limit = models.IntegerField(default=1)
    used_count = models.IntegerField(default=0)
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.code

# ==================== CONTACT & FAQ MODELS ====================

class ContactMessage(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=15, blank=True)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} - {self.subject}"

class FAQ(models.Model):
    question = models.CharField(max_length=500)
    answer = models.TextField()
    category = models.CharField(max_length=100, default='general')
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return self.question

# ==================== NOTIFICATION MODELS ====================

class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('order', 'Order Update'),
        ('payment', 'Payment'),
        ('forum', 'Forum'),
        ('parenting', 'Parenting Class'),
        ('rental', 'Rental'),
        ('promotion', 'Promotion'),
        ('system', 'System'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    link = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"

