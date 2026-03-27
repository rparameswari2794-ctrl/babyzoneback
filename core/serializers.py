from rest_framework import serializers
from .models import (
    User, Address, Employee, Category, Product, Review,ReviewVote,
    Cart, CartItem, Wishlist, WishlistItem, Order, OrderItem,
    RentalProduct, RentalOrder, ForumGroup, ForumPost, ForumComment,
    ParentingClass, ClassEnrollment, Offer, Coupon,
    ContactMessage, FAQ, Notification,ForumChat,Workshop,WorkshopEnrollment,Payment,RentalCart,RentalCartItem
)

class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'full_name', 
                  'user_type', 'phone', 'address', 'city', 'state', 'pincode',
                  'profile_picture', 'date_of_birth', 'is_verified', 'created_at']
        read_only_fields = ['id', 'is_verified', 'created_at']

class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = '__all__'
        read_only_fields = ['user']

class EmployeeSerializer(serializers.ModelSerializer):
    user_details = UserSerializer(source='user', read_only=True)
    employee_type_display = serializers.CharField(source='get_employee_type_display', read_only=True)
    
    class Meta:
        model = Employee
        fields = '__all__'
        read_only_fields = ['employee_id']

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'

from rest_framework import serializers
from .models import Product

class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_display = serializers.CharField(source='category.get_name_display', read_only=True)
    final_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)
    # Maintains your business logic: quantity < 20 is low stock
    is_low_stock = serializers.BooleanField(read_only=True)
    average_rating = serializers.FloatField(read_only=True)
    total_reviews = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Product
        fields = '__all__'

# serializers.py

class ReviewSerializer(serializers.ModelSerializer):
    user_vote = serializers.SerializerMethodField()
    user_name = serializers.SerializerMethodField()
    user_photo = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            'id', 'product', 'user', 'user_name', 'user_photo', 'rating',
            'title', 'comment', 'photo', 'like_count', 'dislike_count',
            'is_verified_purchase', 'created_at', 'user_vote'
        ]
        read_only_fields = ['like_count', 'dislike_count', 'created_at']

    def get_user_vote(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                vote = ReviewVote.objects.get(review=obj, user=request.user)
                return vote.vote_type
            except ReviewVote.DoesNotExist:
                return None
        return None

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.username

    def get_user_photo(self, obj):
        if obj.user.profile_picture:
            return obj.user.profile_picture.url
        return None


# serializers.py - Update CartItemSerializer

class CartItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_price = serializers.DecimalField(source='product.final_price', read_only=True, max_digits=10, decimal_places=2)
    product_image = serializers.CharField(source='product.image.url', read_only=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    security_deposit = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    rental_price_per_day = serializers.SerializerMethodField()
    
    class Meta:
        model = CartItem
        fields = ['id', 'product', 'product_name', 'product_price', 'product_image', 
                  'quantity', 'subtotal', 'is_rental', 'rental_days', 'start_date', 
                  'end_date', 'rental_price_per_day', 'security_deposit', 'total_price']
    
    def get_rental_price_per_day(self, obj):
        if obj.is_rental and hasattr(obj.product, 'rental_info'):
            return obj.product.rental_info.rental_price_per_day
        return None

class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    total_discount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = Cart
        fields = ['id', 'items', 'total_amount', 'total_items', 'total_discount', 'created_at', 'updated_at']

    def get_total_amount(self, obj):
        return obj.total_amount  # This calls the property

class WishlistItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_price = serializers.DecimalField(source='product.final_price', read_only=True, max_digits=10, decimal_places=2)
    product_image = serializers.CharField(source='product.image.url', read_only=True)
    
    class Meta:
        model = WishlistItem
        fields = ['id', 'product', 'product_name', 'product_price', 'product_image', 'added_at']

class WishlistSerializer(serializers.ModelSerializer):
    items = WishlistItemSerializer(many=True, read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Wishlist
        fields = ['id', 'items', 'total_items', 'created_at', 'updated_at']

# In serializers.py
# serializers.py - Update OrderItemSerializer

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_image = serializers.SerializerMethodField()
    
    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'product_image', 'product_price', 
                  'quantity', 'subtotal', 'is_rental', 'rental_days', 'start_date', 
                  'end_date', 'rental_price_per_day', 'security_deposit', 'notes']
    
    def get_product_image(self, obj):
        if obj.product and obj.product.image:
            return obj.product.image.url
        return None

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ['order_number', 'user']

# serializers.py

class PaymentSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source='order.order_number', read_only=True, allow_null=True)
    
    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['payment_initiated_at', 'updated_at']

class RentalProductSerializer(serializers.ModelSerializer):
    product_details = ProductSerializer(source='product', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    
    class Meta:
        model = RentalProduct
        fields = '__all__'

class RentalOrderSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    product_name = serializers.CharField(source='rental_product.product.name', read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = RentalOrder
        fields = '__all__'
        read_only_fields = ['user']

# Add these to serializers.py

class RentalCartItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='rental_product.product.name', read_only=True)
    product_image = serializers.SerializerMethodField()
    rental_price_per_day = serializers.DecimalField(source='rental_product.rental_price_per_day', max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = RentalCartItem
        fields = ['id', 'rental_product', 'product_name', 'product_image', 'quantity', 
                  'rental_days', 'start_date', 'end_date', 'total_price', 'security_deposit',
                  'rental_price_per_day']
    
    def get_product_image(self, obj):
        if obj.rental_product and obj.rental_product.product and obj.rental_product.product.image:
            return obj.rental_product.product.image.url
        return None

class RentalCartSerializer(serializers.ModelSerializer):
    items = RentalCartItemSerializer(many=True, read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    total_rental_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_security_deposit = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    grand_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = RentalCart
        fields = ['id', 'items', 'total_items', 'total_rental_amount', 
                  'total_security_deposit', 'grand_total', 'created_at', 'updated_at']

class ForumGroupSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(source='members.count', read_only=True)
    post_count = serializers.IntegerField(read_only=True)
    type_display = serializers.CharField(source='get_name_display', read_only=True)
    
    class Meta:
        model = ForumGroup
        fields = '__all__'

class ForumPostSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    comment_count = serializers.IntegerField(source='comments.count', read_only=True)
    
    class Meta:
        model = ForumPost
        fields = '__all__'
        read_only_fields = ['user', 'views']

class ForumCommentSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ForumComment
        fields = '__all__'
        read_only_fields = ['user']

class ForumChatSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ForumChat
        fields = '__all__'
        read_only_fields = ['user']

class ParentingClassSerializer(serializers.ModelSerializer):
    class_type_display = serializers.CharField(source='get_class_type_display', read_only=True)
    enrolled_count = serializers.IntegerField(read_only=True)
    is_full = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = ParentingClass
        fields = '__all__'


class ClassEnrollmentSerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source='parent.username', read_only=True)
    class_title = serializers.CharField(source='parenting_class.title', read_only=True)
    class_date = serializers.DateTimeField(source='parenting_class.schedule_date', read_only=True)
    
    class Meta:
        model = ClassEnrollment
        fields = '__all__'
        read_only_fields = ['parent']

class WorkshopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Workshop
        fields = '__all__'

class WorkshopEnrollmentSerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source='parent.username', read_only=True)
    workshop_title = serializers.CharField(source='workshop.title', read_only=True)
    workshop_date = serializers.DateField(source='workshop.date', read_only=True)

    class Meta:
        model = WorkshopEnrollment
        fields = '__all__'
        read_only_fields = ['parent']

class OfferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offer
        fields = '__all__'

class CouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = '__all__'

class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = '__all__'
        read_only_fields = ['is_resolved', 'resolved_by']

class FAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQ
        fields = '__all__'

class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = ['user', 'is_read']