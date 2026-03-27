# core/admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django import forms
from django.utils.text import slugify
from .models import *

# ==================== CUSTOM ADMIN FORMS ====================

class AgeGroupAdminForm(forms.ModelForm):
    class Meta:
        model = AgeGroup
        fields = '__all__'

    def clean_slug(self):
        slug = self.cleaned_data.get('slug')
        if not slug:
            name = self.cleaned_data.get('name')
            if name:
                slug = slugify(name)
        return slug

# ==================== USER ADMIN ====================

class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'user_type', 'is_verified', 'is_active')
    list_filter = ('user_type', 'is_verified', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {'fields': ('user_type', 'phone', 'address', 'city', 'state', 'pincode', 
                                        'profile_picture', 'date_of_birth', 'is_verified')}),
    )

# ==================== EMPLOYEE ADMIN ====================

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee_id', 'user', 'employee_type', 'position', 'department', 'is_active')
    list_filter = ('employee_type', 'department', 'is_active')
    search_fields = ('employee_id', 'user__username', 'user__first_name')

# ==================== CATEGORY ADMIN ====================

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
    list_filter = ('is_active',)

# ==================== AGE GROUP ADMIN ====================

@admin.register(AgeGroup)
class AgeGroupAdmin(admin.ModelAdmin):
    form = AgeGroupAdminForm
    list_display = ('name', 'slug', 'order')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('order',)

# ==================== PRODUCT ADMIN ====================

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'display_age_groups')
    list_filter = ('category', 'is_new_arrival', 'is_top_selling', 'is_active')
    search_fields = ('name', 'brand')
    filter_horizontal = ('age_groups',)

    def display_age_groups(self, obj):
        return ', '.join(ag.name for ag in obj.age_groups.all())
    display_age_groups.short_description = 'Age Groups'

# ==================== REVIEW & VOTE ADMIN ====================

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'rating', 'like_count', 'dislike_count', 'is_approved', 'created_at')
    list_filter = ('rating', 'is_approved', 'product')
    search_fields = ('user__username', 'comment')
    raw_id_fields = ('user', 'product')
    actions = ['approve_reviews']

    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)
    approve_reviews.short_description = "Approve selected reviews"

@admin.register(ReviewVote)
class ReviewVoteAdmin(admin.ModelAdmin):
    list_display = ('review', 'user', 'vote_type', 'created_at')
    list_filter = ('vote_type',)
    raw_id_fields = ('review', 'user')

# ==================== ORDER ADMIN ====================

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'user', 'grand_total', 'status', 'payment_status', 'created_at')
    list_filter = ('status', 'payment_status', 'payment_method')
    search_fields = ('order_number', 'user__username', 'shipping_phone')
    readonly_fields = ('order_number',)

# ==================== PAYMENT ADMIN ====================

class PaymentMethodFilter(admin.SimpleListFilter):
    title = 'Payment Method'
    parameter_name = 'payment_method'
    
    def lookups(self, request, model_admin):
        return [
            ('cod', 'Cash on Delivery'),
            ('razorpay', 'Razorpay'),
            ('card', 'Card'),
            ('upi', 'UPI'),
            ('netbanking', 'NetBanking'),
            ('wallet', 'Wallet'),
        ]
    
    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(payment_method=self.value())
        return queryset

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'amount', 'payment_method', 'payment_status', 'payment_initiated_at')
    list_filter = (PaymentMethodFilter, 'payment_status', 'payment_initiated_at')
    search_fields = ('order__order_number', 'razorpay_order_id', 'razorpay_payment_id', 'transaction_id')
    readonly_fields = ('payment_initiated_at', 'updated_at', 'response_data')
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order', 'customer_name', 'customer_email', 'customer_phone')
        }),
        ('Payment Details', {
            'fields': ('amount', 'payment_method', 'payment_status', 'payment_initiated_at', 'payment_completed_at')
        }),
        ('Razorpay Details', {
            'fields': ('razorpay_order_id', 'razorpay_payment_id', 'razorpay_signature'),
            'classes': ('collapse',)
        }),
        ('Transaction Details', {
            'fields': ('transaction_id', 'bank_name', 'wallet_name', 'card_last_four', 'card_type', 'vpa'),
            'classes': ('collapse',)
        }),
        ('Additional Data', {
            'fields': ('notes', 'response_data'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.select_related('order')

    actions = ['mark_as_success', 'mark_as_failed', 'refund_payment']
    
    def mark_as_success(self, request, queryset):
        updated = queryset.update(payment_status='success')
        self.message_user(request, f'{updated} payments marked as success.')
    mark_as_success.short_description = "Mark selected payments as Success"
    
    def mark_as_failed(self, request, queryset):
        updated = queryset.update(payment_status='failed')
        self.message_user(request, f'{updated} payments marked as failed.')
    mark_as_failed.short_description = "Mark selected payments as Failed"
    
    def refund_payment(self, request, queryset):
        updated = queryset.update(payment_status='refunded')
        self.message_user(request, f'{updated} payments marked as refunded.')
    refund_payment.short_description = "Mark selected payments as Refunded"

# ==================== RENTAL ORDER ADMIN ====================

@admin.register(RentalOrder)
class RentalOrderAdmin(admin.ModelAdmin):
    list_display = ('user', 'rental_product', 'start_date', 'end_date', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('user__username', 'rental_product__product__name')

# ==================== FORUM POST ADMIN ====================

@admin.register(ForumPost)
class ForumPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'group', 'created_at', 'is_pinned')
    list_filter = ('group', 'is_pinned', 'is_locked')
    search_fields = ('title', 'content')

# ==================== FORUM COMMENT ADMIN ====================

@admin.register(ForumComment)
class ForumCommentAdmin(admin.ModelAdmin):
    list_display = ('post', 'user', 'created_at', 'is_approved')
    list_filter = ('is_approved', 'created_at')
    search_fields = ('user__username', 'content')

# ==================== FORUM CHAT ADMIN ====================

@admin.register(ForumChat)
class ForumChatAdmin(admin.ModelAdmin):
    list_display = ('group', 'user', 'message_preview', 'created_at')
    list_filter = ('group', 'created_at')
    search_fields = ('user__username', 'message')
    
    def message_preview(self, obj):
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message
    message_preview.short_description = 'Message'

# ==================== PARENTING CLASS ADMIN ====================

@admin.register(ParentingClass)
class ParentingClassAdmin(admin.ModelAdmin):
    list_display = ('title', 'class_type', 'instructor', 'schedule_date', 'max_participants', 'is_active')
    list_filter = ('class_type', 'is_active')
    search_fields = ('title', 'instructor')

# ==================== CLASS ENROLLMENT ADMIN ====================

@admin.register(ClassEnrollment)
class ClassEnrollmentAdmin(admin.ModelAdmin):
    list_display = ('parent', 'parenting_class', 'enrolled_at', 'is_attended', 'payment_status')
    list_filter = ('is_attended', 'payment_status')
    search_fields = ('parent__username', 'parenting_class__title')

# ==================== WORKSHOP ADMIN ====================

@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ('title', 'doctor', 'designation', 'date', 'max_participants', 'is_active')
    list_filter = ('is_active', 'date')
    search_fields = ('title', 'doctor')

# ==================== WORKSHOP ENROLLMENT ADMIN ====================

@admin.register(WorkshopEnrollment)
class WorkshopEnrollmentAdmin(admin.ModelAdmin):
    list_display = ('parent', 'workshop', 'enrolled_at', 'is_attended', 'payment_status')
    list_filter = ('is_attended', 'payment_status')
    search_fields = ('parent__username', 'workshop__title')


# ==================== OFFER & COUPON ADMIN ====================

@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ('title', 'offer_type', 'discount_value', 'valid_from', 'valid_to', 'is_active')
    list_filter = ('offer_type', 'is_active')
    search_fields = ('title',)

@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_type', 'discount_value', 'usage_limit', 'used_count', 'valid_to', 'is_active')
    list_filter = ('discount_type', 'is_active')
    search_fields = ('code',)

# ==================== CONTACT & FAQ ADMIN ====================

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'is_resolved', 'created_at')
    list_filter = ('is_resolved', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')

@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ('question', 'category', 'order', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('question', 'answer')
    list_editable = ('order', 'is_active')

# ==================== NOTIFICATION ADMIN ====================

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'type', 'title', 'is_read', 'created_at')
    list_filter = ('type', 'is_read', 'created_at')
    search_fields = ('user__username', 'title', 'message')

# ==================== REGISTER REMAINING MODELS ====================

admin.site.register(User, CustomUserAdmin)
admin.site.register(Address)
admin.site.register(EmployeeAttendance)
admin.site.register(EmployeeLeave)
admin.site.register(StockMovement)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(Wishlist)
admin.site.register(WishlistItem)
admin.site.register(OrderItem)
admin.site.register(OrderStatusHistory)
admin.site.register(RentalProduct)
admin.site.register(ForumGroup)