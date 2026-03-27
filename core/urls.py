# core/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Create router
router = DefaultRouter()

# Register all viewsets
router.register(r'categories', views.CategoryViewSet, basename='category')
router.register(r'products', views.ProductViewSet, basename='product')
router.register(r'testimonials', views.TestimonialViewSet, basename='testimonial')
router.register(r'users', views.UserViewSet, basename='user')
router.register(r'employees', views.EmployeeViewSet, basename='employee')
router.register(r'orders', views.OrderViewSet, basename='order')
router.register(r'wishlist', views.WishlistViewSet, basename='wishlist')
router.register(r'rental-products', views.RentalProductViewSet, basename='rental-product')
router.register(r'rental-orders', views.RentalOrderViewSet, basename='rental-order')
router.register(r'forum-groups', views.ForumGroupViewSet, basename='forum-group')
router.register(r'forum-posts', views.ForumPostViewSet, basename='forum-post')
router.register(r'forum-comments', views.ForumCommentViewSet, basename='forum-comment')
router.register(r'parenting-classes', views.ParentingClassViewSet, basename='parenting-class')
router.register(r'class-enrollments', views.ClassEnrollmentViewSet, basename='class-enrollment')

urlpatterns = [
    # Include router URLs
    path('', include(router.urls)),
    
    # Home Page Specific Endpoints
    path('home/new-arrivals/', views.NewArrivalsView.as_view(), name='new-arrivals'),
    path('home/top-selling/', views.TopSellingView.as_view(), name='top-selling'),
    path('home/testimonials/', views.HomeTestimonialsView.as_view(), name='home-testimonials'),
    path('home/stats/', views.HomeStatsView.as_view(), name='home-stats'),
    
    # Product Related
    path('products/by-category/<slug:category_slug>/', views.ProductsByCategoryView.as_view(), name='products-by-category'),
    path('products/search/', views.ProductSearchView.as_view(), name='product-search'),
    path('products/filter/', views.ProductFilterView.as_view(), name='product-filter'),
    path('products/<slug:slug>/related/', views.RelatedProductsView.as_view(), name='related-products'),
    
    # Cart Operations
    path('cart/', views.GetCartView.as_view(), name='cart-detail'),
    path('cart/add/', views.AddToCartView.as_view(), name='add-to-cart'),
    path('cart/update/', views.UpdateCartView.as_view(), name='update-cart'),
    path('cart/update-rental/<int:item_id>/', views.UpdateRentalCartItemView.as_view(), name='update-rental-cart'),  # ADD THIS LINE
    path('cart/remove/<int:item_id>/', views.RemoveFromCartView.as_view(), name='remove-from-cart'),
    path('cart/clear/', views.ClearCartView.as_view(), name='clear-cart'),
    
    # Rental Cart Operations - ADD NAMED URLs
    path('rental-cart/', views.GetRentalCartView.as_view(), name='rental-cart'),
    path('rental-cart/add/', views.AddToRentalCartView.as_view(), name='add-to-rental-cart'),
    path('rental-cart/update/<int:item_id>/', views.UpdateRentalCartItemView.as_view(), name='update-rental-cart'),
    path('rental-cart/remove/<int:item_id>/', views.RemoveFromRentalCartView.as_view(), name='remove-from-rental-cart'),
    path('rental-cart/clear/', views.ClearRentalCartView.as_view(), name='clear-rental-cart'),
    
    # Order Operations
    path('orders/<int:pk>/track/', views.TrackOrderView.as_view(), name='track-order'),
    path('orders/<int:pk>/cancel/', views.CancelOrderView.as_view(), name='cancel-order'),
    path('orders/my-orders/', views.MyOrdersView.as_view(), name='my-orders'),
    path('payments/', views.PaymentListView.as_view(), name='payment-list'),
    path('payments/my-payments/', views.UserPaymentHistoryView.as_view(), name='user-payments'),
    path('payments/<int:pk>/', views.PaymentDetailView.as_view(), name='payment-detail'),
    path('create-razorpay-order/', views.CreateRazorpayOrderView.as_view(), name='create-razorpay-order'),
    path('verify-payment/', views.VerifyPaymentView.as_view(), name='verify-payment'),
    
    # Wishlist Operations
    path('wishlist/add/<int:product_id>/', views.AddToWishlistView.as_view(), name='add-to-wishlist'),
    path('wishlist/remove/<int:product_id>/', views.RemoveFromWishlistView.as_view(), name='remove-from-wishlist'),
    
    # User Profile Operations
    path('profile/', views.UserProfileView.as_view(), name='profile'),
    path('profile/update/', views.UpdateProfileView.as_view(), name='update-profile'),
    path('profile/settings/', views.ProfileSettingsView.as_view(), name='profile-settings'),
    path('profile/addresses/', views.UserAddressesView.as_view(), name='user-addresses'),
    path('profile/addresses/add/', views.AddAddressView.as_view(), name='add-address'),
    path('profile/addresses/<int:pk>/update/', views.UpdateAddressView.as_view(), name='update-address'),
    path('profile/addresses/<int:pk>/delete/', views.DeleteAddressView.as_view(), name='delete-address'),
    
    # Forum Operations
    path('forum/groups/<int:group_id>/join/', views.JoinForumGroupView.as_view(), name='join-forum'),
    path('forum/groups/<int:group_id>/leave/', views.LeaveForumGroupView.as_view(), name='leave-forum'),
    path('forum/posts/<int:post_id>/comments/', views.PostCommentsView.as_view(), name='post-comments'),
    path('forum-chats/group_chat/', views.ForumChatViewSet.as_view({'get': 'group_chat'}), name='forum-chat-group'),
    path('forum-chats/', views.ForumChatViewSet.as_view({'post': 'create', 'get': 'list'}), name='forum-chats'),
    
    # Parenting Classes
    path('parenting/classes/upcoming/', views.UpcomingClassesView.as_view(), name='upcoming-classes'),
    path('parenting/classes/<int:pk>/enroll/', views.EnrollClassView.as_view(), name='enroll-class'),
    path('parenting/my-classes/', views.MyClassesView.as_view(), name='my-classes'),
    
    # Rental Operations
    path('rental/available/', views.AvailableRentalsView.as_view(), name='available-rentals'),
    path('rental/my-rentals/', views.MyRentalsView.as_view(), name='my-rentals'),
    path('rental/orders/<int:pk>/return/', views.ReturnRentalView.as_view(), name='return-rental'),
    
    # Rental Services
    path('rental-services/', views.RentalServicesView.as_view(), name='rental-services'),
    
    # About Page
    path('about/', views.AboutView.as_view(), name='about'),
    path('about/team/', views.TeamView.as_view(), name='team'),
    path('about/faq/', views.FAQView.as_view(), name='faq'),
    
    # Contact Page
    path('contact/', views.ContactView.as_view(), name='contact'),
    path('contact/submit/', views.SubmitContactView.as_view(), name='submit-contact'),
    
    # Offers & Promotions
    path('offers/', views.OffersView.as_view(), name='offers'),
    path('offers/active/', views.ActiveOffersView.as_view(), name='active-offers'),
    
    # Statistics & Reports (for admin/employees)
    path('stats/dashboard/', views.DashboardStatsView.as_view(), name='dashboard-stats'),
    path('stats/sales/', views.SalesStatsView.as_view(), name='sales-stats'),
    path('stats/products/', views.ProductStatsView.as_view(), name='product-stats'),
]

# API Documentation URLs (optional)
urlpatterns += [
    path('api-docs/', include('rest_framework.urls')),
    path('admin/notify-enrollment/', views.notify_enrollment, name='notify-enrollment'),
]