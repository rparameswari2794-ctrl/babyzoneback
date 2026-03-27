from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from django.views.generic import TemplateView
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView
from core.views_auth import CustomTokenObtainPairView, register, logout, change_password, forgot_password

# Simple home view for API
def api_home(request):
    return JsonResponse({
        'name': 'BabyZone API',
        'version': '1.0.0',
        'status': 'running',
        'documentation': '/api/docs/',
        'admin': '/admin/',
        'api_endpoints': {
            'products': '/api/products/',
            'categories': '/api/categories/',
            'orders': '/api/orders/',
            'cart': '/api/cart/',
            'rental_products': '/api/rental-products/',
            'rental_orders': '/api/rental-orders/',
            'forum': '/api/forum-groups/',
            'parenting_classes': '/api/parenting-classes/',
            'auth_login': '/api/auth/login/',
            'auth_register': '/api/auth/register/',
        }
    })

urlpatterns = [
    # Root URL - handles requests to /
    path('', api_home, name='home'),
    
    # Admin
    path('admin/', admin.site.urls),
    
    # API Base
    path('api/', include('core.urls')),
    
    # Authentication URLs
    path('api/auth/login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('api/auth/register/', register, name='register'),
    path('api/auth/logout/', logout, name='logout'),
    path('api/auth/change-password/', change_password, name='change_password'),
    path('api/auth/forgot-password/', forgot_password, name='forgot_password'),
]

# Media and Static files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)