# views.py - Add missing ClassEnrollmentViewSet and other missing views

from rest_framework import generics, status, viewsets, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.decorators import action
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Count, Sum, Avg, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.conf import settings
from django.db import transaction
import razorpay
import json
import time

from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from .models import *
from .serializers import *
from .permissions import IsAdminOrManager, IsAdminOrStaff, IsOwnerOrAdmin
from .views_auth import (
    CustomTokenObtainPairView,
    register,
    logout,
    change_password,
    forgot_password
)

# ==================== HOME PAGE VIEWS ====================

class HomeView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        return Response({
            'message': 'Welcome to Baby Zone Shop API',
            'version': '1.0.0',
            'endpoints': {
                'auth': '/api/auth/',
                'products': '/api/products/',
                'categories': '/api/categories/',
            }
        })

# ==================== USER VIEWS ====================

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_permissions(self):
        if self.action == 'create':
            self.permission_classes = [permissions.AllowAny]
        return super().get_permissions()
    
    @action(detail=False, methods=['get', 'put'])
    def profile(self, request):
        if request.method == 'GET':
            serializer = self.get_serializer(request.user)
            return Response(serializer.data)
        elif request.method == 'PUT':
            serializer = self.get_serializer(request.user, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# ==================== CATEGORY VIEWS ====================

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            self.permission_classes = [permissions.IsAdminUser]
        else:
            self.permission_classes = [permissions.AllowAny]
        return super().get_permissions()

# ==================== PRODUCT VIEWS ====================

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        
        category = params.get('category')
        if category:
            if category == 'Rental Services' or category == 'rental-services':
                queryset = queryset.filter(
                    is_rental_available=True,
                    rental_info__is_active=True,
                    rental_info__available_quantity__gt=0
                )
            else:
                queryset = queryset.filter(category__name=category)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def rental_products(self, request):
        products = Product.objects.filter(
            is_rental_available=True,
            is_active=True,
            rental_info__is_active=True,
            rental_info__available_quantity__gt=0
        ).select_related('rental_info')
        
        serializer = self.get_serializer(products, many=True)
        return Response(serializer.data)

# ==================== RENTAL SERVICES VIEWS ====================

class RentalServicesView(generics.ListAPIView):
    serializer_class = RentalProductSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        return RentalProduct.objects.filter(
            product__category__name='Rental Services',
            is_active=True,
            available_quantity__gt=0
        ).select_related('product')

class UpdateRentalProductsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrManager]
    
    def post(self, request):
        try:
            rental_category = Category.objects.get(name='Rental Services')
            products = Product.objects.filter(category=rental_category, is_active=True)
            
            updated = []
            created = []
            
            for product in products:
                rental_info = RentalProduct.objects.filter(product=product).first()
                
                if rental_info:
                    rental_info.rental_price_per_day = request.data.get('rental_price_per_day', product.price * 0.1)
                    rental_info.rental_price_per_week = request.data.get('rental_price_per_week', product.price * 0.5)
                    rental_info.rental_price_per_month = request.data.get('rental_price_per_month', product.price * 1.5)
                    rental_info.security_deposit = request.data.get('security_deposit', product.price * 0.5)
                    rental_info.available_quantity = request.data.get('available_quantity', product.stock)
                    rental_info.save()
                    updated.append(product.name)
                else:
                    rental_info = RentalProduct.objects.create(
                        product=product,
                        rental_price_per_day=request.data.get('rental_price_per_day', product.price * 0.1),
                        rental_price_per_week=request.data.get('rental_price_per_week', product.price * 0.5),
                        rental_price_per_month=request.data.get('rental_price_per_month', product.price * 1.5),
                        security_deposit=request.data.get('security_deposit', product.price * 0.5),
                        available_quantity=request.data.get('available_quantity', product.stock),
                        min_rental_days=1,
                        max_rental_days=30,
                        terms_conditions="Standard rental terms apply."
                    )
                    created.append(product.name)
                
                product.is_rental_available = True
                product.save()
            
            return Response({
                'message': 'Rental products updated successfully',
                'updated': updated,
                'created': created,
                'total': len(products)
            })
            
        except Category.DoesNotExist:
            return Response({'error': 'Rental Services category not found'}, status=404)
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# ==================== RENTAL CART VIEWS ====================

class GetRentalCartView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            rental_cart, created = RentalCart.objects.get_or_create(
                user=request.user,
                is_active=True
            )
            serializer = RentalCartSerializer(rental_cart)
            return Response(serializer.data)
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# views.py - Update AddToRentalCartView

class AddToRentalCartView(APIView):
    """Add item to rental cart"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        try:
            product_id = request.data.get('product_id')
            rental_product_id = request.data.get('rental_product_id')
            quantity = request.data.get('quantity', 1)
            rental_days = request.data.get('rental_days', 1)
            start_date = request.data.get('start_date')
            end_date = request.data.get('end_date')
            
            # Get rental product from product_id or directly
            rental_product = None
            
            if rental_product_id:
                try:
                    rental_product = RentalProduct.objects.get(id=rental_product_id, is_active=True)
                except RentalProduct.DoesNotExist:
                    pass
            
            if not rental_product and product_id:
                try:
                    product = Product.objects.get(id=product_id, is_active=True)
                    if hasattr(product, 'rental_info'):
                        rental_product = product.rental_info
                except Product.DoesNotExist:
                    return Response({'error': 'Product not found'}, status=404)
            
            if not rental_product:
                return Response({'error': 'Rental product not found. This product may not be available for rent.'}, status=404)
            
            # Check availability
            if rental_product.available_quantity < quantity:
                return Response({'error': 'Not enough stock available'}, status=400)
            
            # Validate rental days
            if rental_days < rental_product.min_rental_days:
                return Response({'error': f'Minimum rental days is {rental_product.min_rental_days}'}, status=400)
            
            if rental_days > rental_product.max_rental_days:
                return Response({'error': f'Maximum rental days is {rental_product.max_rental_days}'}, status=400)
            
            # Get or create rental cart
            rental_cart, created = RentalCart.objects.get_or_create(
                user=request.user,
                is_active=True
            )
            
            # Check if item already exists in cart
            cart_item, created = RentalCartItem.objects.get_or_create(
                rental_cart=rental_cart,
                rental_product=rental_product,
                defaults={
                    'quantity': quantity,
                    'rental_days': rental_days,
                    'start_date': start_date,
                    'end_date': end_date
                }
            )
            
            if not created:
                cart_item.quantity += quantity
                cart_item.rental_days = rental_days
                cart_item.start_date = start_date
                cart_item.end_date = end_date
                cart_item.save()
            
            serializer = RentalCartSerializer(rental_cart)
            return Response(serializer.data)
            
        except Exception as e:
            print(f"Error adding to rental cart: {e}")
            import traceback
            traceback.print_exc()
            return Response({'error': str(e)}, status=500)


class UpdateRentalCartItemView(APIView):
    permission_classes = [IsAuthenticated]
    
    def put(self, request, item_id):
        try:
            cart_item = RentalCartItem.objects.get(id=item_id, rental_cart__user=request.user)
            
            quantity = request.data.get('quantity', cart_item.quantity)
            rental_days = request.data.get('rental_days', cart_item.rental_days)
            start_date = request.data.get('start_date', cart_item.start_date)
            end_date = request.data.get('end_date', cart_item.end_date)
            
            cart_item.quantity = quantity
            cart_item.rental_days = rental_days
            cart_item.start_date = start_date
            cart_item.end_date = end_date
            cart_item.save()
            
            serializer = RentalCartSerializer(cart_item.rental_cart)
            return Response(serializer.data)
            
        except RentalCartItem.DoesNotExist:
            return Response({'error': 'Item not found'}, status=404)

class RemoveFromRentalCartView(APIView):
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, item_id):
        try:
            cart_item = RentalCartItem.objects.get(id=item_id, rental_cart__user=request.user)
            cart_item.delete()
            
            serializer = RentalCartSerializer(cart_item.rental_cart)
            return Response(serializer.data)
            
        except RentalCartItem.DoesNotExist:
            return Response({'error': 'Item not found'}, status=404)

class ClearRentalCartView(APIView):
    permission_classes = [IsAuthenticated]
    
    def delete(self, request):
        try:
            rental_cart = RentalCart.objects.get(user=request.user, is_active=True)
            rental_cart.items.all().delete()
            return Response({'message': 'Cart cleared successfully'})
        except RentalCart.DoesNotExist:
            return Response({'message': 'Cart is already empty'})

# ==================== TESTIMONIAL VIEWS ====================

class TestimonialViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        if self.request.user.is_authenticated and self.request.user.is_staff:
            return Review.objects.all().order_by('-created_at')
        return Review.objects.filter(is_approved=True).order_by('-created_at')

    def get_permissions(self):
        if self.action == 'create':
            self.permission_classes = [IsAuthenticated]
        elif self.action in ['update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAdminUser]
        else:
            self.permission_classes = [AllowAny]
        return super().get_permissions()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, is_approved=False)

# ==================== EMPLOYEE VIEWS ====================

class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsAdminOrManager]
        else:
            self.permission_classes = [IsAuthenticated, IsAdminOrStaff]
        return super().get_permissions()
    
    @action(detail=False, methods=['get'])
    def managers(self, request):
        managers = Employee.objects.filter(employee_type='manager', is_active=True)
        serializer = self.get_serializer(managers, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def staff(self, request):
        staff = Employee.objects.filter(employee_type='staff', is_active=True)
        serializer = self.get_serializer(staff, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def my_profile(self, request):
        if hasattr(request.user, 'employee_profile'):
            serializer = self.get_serializer(request.user.employee_profile)
            return Response(serializer.data)
        return Response({'error': 'Not an employee'}, status=status.HTTP_400_BAD_REQUEST)

# ==================== FORUM VIEWS ====================

class ForumGroupViewSet(viewsets.ModelViewSet):
    queryset = ForumGroup.objects.filter(is_active=True)
    serializer_class = ForumGroupSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsAdminOrManager]
        else:
            self.permission_classes = [AllowAny]
        return super().get_permissions()
    
    @action(detail=False, methods=['get'])
    def joined(self, request):
        if not request.user.is_authenticated:
            return Response([])
        
        joined_groups = request.user.forum_groups.filter(is_active=True)
        serializer = self.get_serializer(joined_groups, many=True)
        return Response(serializer.data)

class ForumPostViewSet(viewsets.ModelViewSet):
    serializer_class = ForumPostSerializer
    
    def get_queryset(self):
        return ForumPost.objects.all()
    
    def get_permissions(self):
        if self.action in ['create']:
            self.permission_classes = [IsAuthenticated]
        elif self.action in ['update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAuthenticated]
        else:
            self.permission_classes = [AllowAny]
        return super().get_permissions()
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def increment_views(self, request, pk=None):
        post = self.get_object()
        post.views += 1
        post.save()
        return Response({'views': post.views})

class ForumCommentViewSet(viewsets.ModelViewSet):
    serializer_class = ForumCommentSerializer
    
    def get_queryset(self):
        return ForumComment.objects.all()
    
    def get_permissions(self):
        if self.action in ['create']:
            self.permission_classes = [IsAuthenticated]
        elif self.action in ['update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAuthenticated]
        else:
            self.permission_classes = [AllowAny]
        return super().get_permissions()
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class ForumChatViewSet(viewsets.ModelViewSet):
    serializer_class = ForumChatSerializer
    
    def get_queryset(self):
        return ForumChat.objects.all()
    
    def get_permissions(self):
        if self.action in ['create']:
            self.permission_classes = [IsAuthenticated]
        else:
            self.permission_classes = [AllowAny]
        return super().get_permissions()
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def group_chat(self, request):
        group_id = request.query_params.get('group_id')
        if group_id:
            chats = ForumChat.objects.filter(group_id=group_id)[:50]
            serializer = self.get_serializer(chats, many=True)
            return Response(serializer.data)
        return Response({'error': 'group_id required'}, status=status.HTTP_400_BAD_REQUEST)

class JoinForumGroupView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, group_id):
        try:
            group = ForumGroup.objects.get(id=group_id, is_active=True)
            group.members.add(request.user)
            return Response({'message': f'Joined {group.name} group'})
        except ForumGroup.DoesNotExist:
            return Response({'error': 'Group not found'}, status=status.HTTP_404_NOT_FOUND)

class LeaveForumGroupView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, group_id):
        try:
            group = ForumGroup.objects.get(id=group_id)
            group.members.remove(request.user)
            return Response({'message': f'Left {group.name} group'})
        except ForumGroup.DoesNotExist:
            return Response({'error': 'Group not found'}, status=status.HTTP_404_NOT_FOUND)

class PostCommentsView(generics.ListCreateAPIView):
    serializer_class = ForumCommentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return ForumComment.objects.filter(post_id=self.kwargs['post_id'])
    
    def perform_create(self, serializer):
        post = ForumPost.objects.get(id=self.kwargs['post_id'])
        serializer.save(user=self.request.user, post=post)

# ==================== PARENTING CLASSES VIEWS ====================

class ParentingClassViewSet(viewsets.ModelViewSet):
    queryset = ParentingClass.objects.filter(is_active=True)
    serializer_class = ParentingClassSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsAdminOrManager]
        else:
            self.permission_classes = [AllowAny]
        return super().get_permissions()

class UpcomingClassesView(generics.ListAPIView):
    serializer_class = ParentingClassSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        return ParentingClass.objects.filter(
            schedule_date__gte=timezone.now(),
            is_active=True
        ).order_by('schedule_date')[:20]

class EnrollClassView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            parenting_class = ParentingClass.objects.get(id=pk, is_active=True)
            
            if ClassEnrollment.objects.filter(
                parent=request.user,
                parenting_class=parenting_class
            ).exists():
                return Response({
                    'error': 'Already enrolled in this class'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if parenting_class.enrollments.count() >= parenting_class.max_participants:
                return Response({
                    'error': 'Class is full'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            enrollment = ClassEnrollment.objects.create(
                parent=request.user,
                parenting_class=parenting_class
            )
            
            serializer = ClassEnrollmentSerializer(enrollment)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except ParentingClass.DoesNotExist:
            return Response({'error': 'Class not found'}, status=status.HTTP_404_NOT_FOUND)

class MyClassesView(generics.ListAPIView):
    serializer_class = ClassEnrollmentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return ClassEnrollment.objects.filter(parent=self.request.user)

# ==================== CLASS ENROLLMENT VIEWS ====================

class ClassEnrollmentViewSet(viewsets.ModelViewSet):
    """Class enrollment management"""
    serializer_class = ClassEnrollmentSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and (user.user_type in ['admin', 'employee']):
            return ClassEnrollment.objects.all()
        return ClassEnrollment.objects.filter(parent=user) if user.is_authenticated else ClassEnrollment.objects.none()
    
    def get_permissions(self):
        if self.action in ['create']:
            self.permission_classes = [IsAuthenticated]
        elif self.action in ['update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsAdminOrManager]
        else:
            self.permission_classes = [IsAuthenticated]
        return super().get_permissions()
    
    def perform_create(self, serializer):
        serializer.save(parent=self.request.user)

# ==================== RENTAL ORDER VIEWS ====================

class RentalOrderViewSet(viewsets.ModelViewSet):
    serializer_class = RentalOrderSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and (user.user_type in ['admin', 'employee']):
            return RentalOrder.objects.all().order_by('-created_at')
        return RentalOrder.objects.filter(user=user).order_by('-created_at') if user.is_authenticated else RentalOrder.objects.none()
    
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        try:
            rental_cart = RentalCart.objects.get(user=request.user, is_active=True)
            
            if not rental_cart.items.exists():
                return Response(
                    {'error': 'Rental cart is empty'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            orders = []
            for cart_item in rental_cart.items.all():
                if cart_item.rental_product.available_quantity < cart_item.quantity:
                    return Response(
                        {'error': f'Not enough stock for {cart_item.rental_product.product.name}'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                rental_order = RentalOrder.objects.create(
                    user=request.user,
                    rental_product=cart_item.rental_product,
                    start_date=cart_item.start_date,
                    end_date=cart_item.end_date,
                    total_price=cart_item.total_price,
                    security_deposit_paid=cart_item.security_deposit,
                    status='pending',
                    notes=f"Quantity: {cart_item.quantity}, Days: {cart_item.rental_days}"
                )
                orders.append(rental_order)
                
                cart_item.rental_product.available_quantity -= cart_item.quantity
                cart_item.rental_product.save()
            
            rental_cart.items.all().delete()
            
            serializer = self.get_serializer(orders, many=True)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except RentalCart.DoesNotExist:
            return Response(
                {'error': 'Rental cart not found'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response({'error': str(e)}, status=500)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        rental = self.get_object()
        rental.status = 'approved'
        rental.save()
        return Response({'message': 'Rental order approved successfully'})
    
    @action(detail=True, methods=['post'])
    def return_rental(self, request, pk=None):
        rental = self.get_object()
        if rental.status != 'active':
            return Response({'error': 'Rental is not active'}, status=status.HTTP_400_BAD_REQUEST)
        rental.status = 'returned'
        rental.save()
        rental.rental_product.available_quantity += 1
        rental.rental_product.save()
        return Response({'message': 'Rental returned successfully'})

# ==================== RENTAL PRODUCT VIEWS ====================

class RentalProductViewSet(viewsets.ModelViewSet):
    serializer_class = RentalProductSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        queryset = RentalProduct.objects.filter(is_active=True)
        
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(product__category__name=category)
        
        rental_services = self.request.query_params.get('rental_services')
        if rental_services == 'true':
            queryset = queryset.filter(product__category__name='Rental Services')
        
        return queryset.select_related('product')
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsAdminOrManager]
        else:
            self.permission_classes = [AllowAny]
        return super().get_permissions()
    
    @action(detail=False, methods=['get'])
    def rental_services(self, request):
        rentals = RentalProduct.objects.filter(
            product__category__name='Rental Services',
            is_active=True,
            available_quantity__gt=0
        ).select_related('product')
        serializer = self.get_serializer(rentals, many=True)
        return Response(serializer.data)

class AvailableRentalsView(generics.ListAPIView):
    serializer_class = RentalProductSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        return RentalProduct.objects.filter(available_quantity__gt=0)

class MyRentalsView(generics.ListAPIView):
    serializer_class = RentalOrderSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return RentalOrder.objects.filter(user=self.request.user)

class ReturnRentalView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            rental = RentalOrder.objects.get(id=pk, user=request.user)
            
            if rental.status != 'active':
                return Response({
                    'error': 'Rental is not active'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            rental.status = 'returned'
            rental.save()
            
            rental.rental_product.available_quantity += 1
            rental.rental_product.save()
            
            return Response({'message': 'Rental returned successfully'})
            
        except RentalOrder.DoesNotExist:
            return Response({'error': 'Rental not found'}, status=status.HTTP_404_NOT_FOUND)

# ==================== HOME PAGE VIEWS ====================

class NewArrivalsView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        return Product.objects.filter(
            is_new_arrival=True, 
            is_active=True
        ).order_by('-created_at')[:20]

class TopSellingView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        return Product.objects.filter(
            is_top_selling=True, 
            is_active=True
        )[:20]

class HomeTestimonialsView(generics.ListAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Review.objects.filter(is_approved=True).order_by('-created_at')[:4]

class HomeStatsView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        stats = {
            'total_products': Product.objects.filter(is_active=True).count(),
            'total_customers': User.objects.filter(user_type='customer').count(),
            'total_orders': Order.objects.filter(status='delivered').count(),
            'satisfied_parents': Review.objects.filter(rating__gte=4, is_approved=True).count(),
        }
        return Response(stats)

# ==================== PRODUCT RELATED VIEWS ====================

class ProductsByCategoryView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        category_slug = self.kwargs.get('category_slug')
        return Product.objects.filter(
            category__slug=category_slug,
            is_active=True
        )

class ProductSearchView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        query = self.request.query_params.get('q', '')
        return Product.objects.filter(
            Q(name__icontains=query) | 
            Q(description__icontains=query),
            is_active=True
        )

class ProductFilterView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = Product.objects.filter(is_active=True)
        params = self.request.query_params

        category = params.get('category')
        if category:
            queryset = queryset.filter(category__name=category)
        
        categories = params.get('categories')
        if categories:
            category_list = categories.split(',')
            queryset = queryset.filter(category__name__in=category_list)

        gender = params.get('gender')
        if gender:
            queryset = queryset.filter(gender=gender)

        brand = params.get('brand')
        if brand:
            brands = brand.split(',')
            queryset = queryset.filter(brand__in=brands)

        age_group = params.get('age_group')
        if age_group:
            queryset = queryset.filter(age_groups__name=age_group)

        min_price = params.get('min_price')
        max_price = params.get('max_price')
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)

        if params.get('is_top_selling') == 'true':
            queryset = queryset.filter(is_top_selling=True)
        if params.get('is_new_arrival') == 'true':
            queryset = queryset.filter(is_new_arrival=True)

        sort_by = params.get('sort_by', '-created_at')
        allowed_sort = ['price', '-price', 'created_at', '-created_at', 'name', '-name', 'is_top_selling', '-is_top_selling']
        if sort_by in allowed_sort:
            queryset = queryset.order_by(sort_by)

        return queryset

class RelatedProductsView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        product = get_object_or_404(Product, slug=self.kwargs.get('slug'))
        return Product.objects.filter(
            category=product.category,
            is_active=True
        ).exclude(id=product.id)[:10]

# ==================== CART VIEWS ====================

# views.py - AddToCartView with better error handling

class AddToCartView(APIView):
    """Add item to cart (supports both regular and rental items)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        try:
            print("=" * 50)
            print("Add to cart request received")
            print("Request data:", request.data)
            print("User:", request.user.username)
            print("=" * 50)
            
            product_id = request.data.get('product_id')
            quantity = request.data.get('quantity', 1)
            is_rental = request.data.get('is_rental', False)
            rental_days = request.data.get('rental_days', 1)
            start_date = request.data.get('start_date')
            end_date = request.data.get('end_date')
            
            # Validate required fields
            if not product_id:
                return Response({'error': 'product_id is required'}, status=400)
            
            # Get product
            try:
                product = Product.objects.get(id=product_id, is_active=True)
                print(f"Product found: {product.name}")
            except Product.DoesNotExist:
                print(f"Product not found: {product_id}")
                return Response({'error': 'Product not found'}, status=404)
            
            # Get or create cart
            cart, created = Cart.objects.get_or_create(
                user=request.user,
                is_active=True
            )
            print(f"Cart ID: {cart.id}, Created: {created}")
            
            # Get rental info if this is a rental item
            rental_price_per_day = 0
            security_deposit = 0
            
            if is_rental:
                if hasattr(product, 'rental_info') and product.rental_info:
                    rental_price_per_day = product.rental_info.rental_price_per_day
                    security_deposit = product.rental_info.security_deposit
                    print(f"Rental info found - Price/day: {rental_price_per_day}, Deposit: {security_deposit}")
                else:
                    print(f"Warning: Product {product.name} marked as rental but has no rental_info")
                    # You might want to return an error here
                    return Response(
                        {'error': 'This product is not available for rent'},
                        status=400
                    )
            
            # Check if item already exists in cart
            cart_item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=product,
                defaults={
                    'quantity': quantity,
                    'is_rental': is_rental,
                    'rental_days': rental_days if is_rental else 0,
                    'start_date': start_date if is_rental else None,
                    'end_date': end_date if is_rental else None,
                    'rental_price_per_day': rental_price_per_day,
                    'security_deposit': security_deposit
                }
            )
            
            if not created:
                print(f"Updating existing cart item (ID: {cart_item.id})")
                if is_rental:
                    cart_item.rental_days = rental_days
                    cart_item.start_date = start_date
                    cart_item.end_date = end_date
                    cart_item.rental_price_per_day = rental_price_per_day
                    cart_item.security_deposit = security_deposit
                    cart_item.quantity = quantity
                else:
                    cart_item.quantity += quantity
                cart_item.save()
            else:
                print(f"Created new cart item (ID: {cart_item.id})")
            
            # Update cart total
            cart.update_total()
            
            serializer = CartSerializer(cart)
            return Response(serializer.data, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"Error in AddToCartView: {e}")
            import traceback
            traceback.print_exc()
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class GetCartView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            cart, created = Cart.objects.get_or_create(
                user=request.user,
                is_active=True
            )
            serializer = CartSerializer(cart)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
class UpdateCartView(APIView):
    """Update cart item quantity"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        item_id = request.data.get('item_id')
        quantity = request.data.get('quantity')
        
        try:
            cart_item = CartItem.objects.get(id=item_id, cart__user=request.user)
            cart_item.quantity = quantity
            cart_item.save()
            cart_item.cart.update_total()
            
            serializer = CartSerializer(cart_item.cart)
            return Response(serializer.data)
        except CartItem.DoesNotExist:
            return Response({'error': 'Item not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=500)
# views.py - Add this view

class UpdateRentalCartItemView(APIView):
    """Update rental days for a cart item"""
    permission_classes = [IsAuthenticated]
    
    def put(self, request, item_id):
        try:
            cart_item = CartItem.objects.get(id=item_id, cart__user=request.user)
            
            if not cart_item.is_rental:
                return Response({'error': 'Item is not a rental item'}, status=400)
            
            rental_days = request.data.get('rental_days')
            start_date = request.data.get('start_date')
            end_date = request.data.get('end_date')
            
            if rental_days:
                cart_item.rental_days = int(rental_days)
            if start_date:
                cart_item.start_date = start_date
            if end_date:
                cart_item.end_date = end_date
            
            cart_item.save()
            
            # Update cart total
            cart_item.cart.update_total()
            
            serializer = CartSerializer(cart_item.cart)
            return Response(serializer.data)
            
        except CartItem.DoesNotExist:
            return Response({'error': 'Item not found'}, status=404)
        except Exception as e:
            print(f"Error updating rental cart item: {e}")
            return Response({'error': str(e)}, status=500)


class RemoveFromCartView(APIView):
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, item_id):
        try:
            cart_item = CartItem.objects.get(id=item_id, cart__user=request.user)
            cart_item.delete()
            cart_item.cart.update_total()
            
            if cart_item.cart.items.count() == 0:
                cart_item.cart.delete()
                return Response({'message': 'Cart is empty'})
            
            serializer = CartSerializer(cart_item.cart)
            return Response(serializer.data)
        except CartItem.DoesNotExist:
            return Response({'error': 'Item not found'}, status=status.HTTP_404_NOT_FOUND)

class ClearCartView(APIView):
    permission_classes = [IsAuthenticated]
    
    def delete(self, request):
        Cart.objects.filter(user=request.user, is_active=True).delete()
        return Response({'message': 'Cart cleared successfully'})

# ==================== ORDER VIEWS ====================


# views.py - Updated OrderViewSet.create

# views.py - Update OrderViewSet.create

class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.user_type in ['admin', 'employee']:
            return Order.objects.all().prefetch_related('status_history', 'items__product', 'payment')
        return Order.objects.filter(user=user).prefetch_related('status_history', 'items__product', 'payment')
    
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        try:
            # Get cart from database
            cart = Cart.objects.filter(user=request.user, is_active=True).first()
            
            if not cart:
                return Response(
                    {'error': 'Cart not found'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            cart_items = cart.items.all()
            if not cart_items.exists():
                return Response(
                    {'error': 'Your cart is empty'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Separate regular and rental items
            regular_items = [item for item in cart_items if not item.is_rental]
            rental_items = [item for item in cart_items if item.is_rental]
            
            # Calculate totals
            regular_total = sum(
                item.quantity * item.product.final_price 
                for item in regular_items
            )
            rental_total = sum(
                item.quantity * item.rental_price_per_day * item.rental_days 
                for item in rental_items
            )
            total_security_deposit = sum(
                item.quantity * item.security_deposit 
                for item in rental_items
            )
            grand_total = regular_total + rental_total + total_security_deposit
            
            import random
            import time
            timestamp = time.strftime('%Y%m%d%H%M%S')
            random_num = random.randint(100, 999)
            order_number = f"ORD{timestamp}{random_num}"
            
            shipping_address = request.data.get('shipping_address', '')
            shipping_name = request.data.get('shipping_name', '')
            shipping_phone = request.data.get('shipping_phone', '')
            shipping_email = request.data.get('shipping_email', '')
            payment_method = request.data.get('payment_method', 'cod')
            
            # Create main order (contains all items for reference)
            order = Order.objects.create(
                user=request.user,
                order_number=order_number,
                total_amount=regular_total + rental_total,
                discount_amount=0,
                shipping_charge=0,
                tax_amount=0,
                grand_total=grand_total,
                status='pending',
                payment_status='pending',
                payment_method=payment_method,
                shipping_address=shipping_address,
                shipping_name=shipping_name,
                shipping_phone=shipping_phone,
                shipping_email=shipping_email,
                tracking_number='',
                notes=f"Regular items: {len(regular_items)}, Rental items: {len(rental_items)}. Security Deposit Total: ₹{total_security_deposit}" if total_security_deposit > 0 else f"Regular items: {len(regular_items)}, Rental items: {len(rental_items)}",
                admin_notes=''
            )
            
            # Create order items from cart items
            order_items = []
            for cart_item in cart_items:
                order_item = OrderItem(
                    order=order,
                    product=cart_item.product,
                    product_name=cart_item.product.name,
                    product_price=cart_item.product.final_price or cart_item.product.price,
                    quantity=cart_item.quantity,
                    subtotal=cart_item.quantity * (cart_item.product.final_price or cart_item.product.price),
                    is_rental=cart_item.is_rental,
                    rental_days=cart_item.rental_days if cart_item.is_rental else 0,
                    start_date=cart_item.start_date if cart_item.is_rental else None,
                    end_date=cart_item.end_date if cart_item.is_rental else None,
                    rental_price_per_day=cart_item.rental_price_per_day if cart_item.is_rental else 0,
                    security_deposit=cart_item.security_deposit if cart_item.is_rental else 0
                )
                order_items.append(order_item)
            
            OrderItem.objects.bulk_create(order_items)
            
            # CRITICAL: Create separate RentalOrder records for each rental item
            rental_orders_created = []
            for cart_item in rental_items:
                if cart_item.is_rental and hasattr(cart_item.product, 'rental_info'):
                    rental_order = RentalOrder.objects.create(
                        user=request.user,
                        rental_product=cart_item.product.rental_info,
                        start_date=cart_item.start_date,
                        end_date=cart_item.end_date,
                        total_price=cart_item.quantity * cart_item.rental_price_per_day * cart_item.rental_days,
                        security_deposit_paid=cart_item.quantity * cart_item.security_deposit,
                        status='pending',
                        notes=f"Order #{order.order_number} - Product: {cart_item.product.name}, Quantity: {cart_item.quantity}, Days: {cart_item.rental_days}"
                    )
                    rental_orders_created.append(rental_order)
                    print(f"✅ Created rental order for: {cart_item.product.name}")
            
            # Clear cart
            cart.items.all().delete()
            cart.total_amount = 0
            cart.save()
            
            # Create status history
            OrderStatusHistory.objects.create(
                order=order,
                status='pending',
                notes=f"Order placed with {len(regular_items)} regular items and {len(rental_items)} rental items"
            )
            
            # Prepare response with both order and rental orders
            serializer = self.get_serializer(order)
            response_data = serializer.data
            response_data['rental_orders'] = [
                {
                    'id': ro.id, 
                    'status': ro.status,
                    'product_name': ro.rental_product.product.name,
                    'start_date': ro.start_date,
                    'end_date': ro.end_date,
                    'total_price': float(ro.total_price)
                } 
                for ro in rental_orders_created
            ]
            
            return Response(response_data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            print(f"Order creation error: {e}")
            import traceback
            traceback.print_exc()
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class MyOrdersView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by('-created_at')

class TrackOrderView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            order = Order.objects.get(id=pk, user=request.user)
            
            status_history_queryset = OrderStatusHistory.objects.filter(order=order).order_by('created_at')
            
            status_history_data = []
            for history in status_history_queryset:
                status_history_data.append({
                    'status': history.status,
                    'notes': history.notes,
                    'created_at': history.created_at
                })
            
            latest_status = order.status
            if status_history_data:
                latest_status = status_history_data[-1]['status']
            
            items_data = []
            for item in order.items.all():
                items_data.append({
                    'id': item.id,
                    'product_id': item.product.id,
                    'product_name': item.product_name,
                    'product_price': float(item.product_price),
                    'quantity': item.quantity,
                    'subtotal': float(item.subtotal),
                    'product_image': item.product.image.url if item.product and item.product.image else None
                })
            
            data = {
                'id': order.id,
                'order_id': order.id,
                'order_number': order.order_number,
                'status': latest_status,
                'tracking_number': order.tracking_number,
                'estimated_delivery': order.estimated_delivery,
                'status_history': status_history_data,
                'payment_status': order.payment_status,
                'payment_method': order.payment_method,
                'transaction_id': order.payment_id,
                'payment': {
                    'status': order.payment_status,
                    'method': order.payment_method,
                    'transaction_id': order.payment_id
                },
                'items': items_data,
                'shipping_name': order.shipping_name,
                'shipping_email': order.shipping_email,
                'shipping_phone': order.shipping_phone,
                'shipping_address': order.shipping_address,
                'grand_total': float(order.grand_total),
                'created_at': order.created_at
            }
            return Response(data)
            
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CancelOrderView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            order = Order.objects.get(id=pk, user=request.user)
            
            allowed_statuses = ['pending', 'confirmed', 'processing', 'shipped', 'out_for_delivery']
            
            if order.status not in allowed_statuses:
                return Response({
                    'error': f'Order cannot be cancelled. Current status: {order.status}. Allowed statuses: {", ".join(allowed_statuses)}'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            old_status = order.status
            is_paid = order.payment_status == 'paid' or order.payment_status == 'success'
            
            if is_paid:
                custom_notes = f"Refund will be processed in 5-7 working days."
            else:
                custom_notes = None
            
            order.status = 'cancelled'
            
            if is_paid:
                order.payment_status = 'refund_pending'
            
            order.save(custom_notes=custom_notes)
            
            for item in order.items.all():
                if item.product:
                    item.product.stock += item.quantity
                    item.product.save()
            
            if hasattr(order, 'payment') and order.payment and is_paid:
                order.payment.payment_status = 'refund_pending'
                order.payment.notes = f"Order cancelled on {timezone.now()}. Refund will be processed in 5-7 working days."
                order.payment.save()
            
            message = 'Order cancelled successfully.'
            if is_paid:
                message += ' Your payment will be refunded within 5-7 working days.'
            
            status_history_data = []
            for history in order.status_history.all().order_by('created_at'):
                status_history_data.append({
                    'status': history.status,
                    'notes': history.notes,
                    'created_at': history.created_at
                })
            
            return Response({
                'message': message,
                'order_id': order.id,
                'order_number': order.order_number,
                'status': order.status,
                'payment_status': order.payment_status,
                'refund_message': 'Your refund will be processed within 5-7 working days.' if is_paid else None,
                'status_history': status_history_data
            })
            
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(f"Error cancelling order: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ==================== WISHLIST VIEWS ====================

class WishlistViewSet(viewsets.ModelViewSet):
    serializer_class = WishlistSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Wishlist.objects.filter(user=self.request.user)

class AddToWishlistView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, product_id):
        try:
            product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)
        
        wishlist, created = Wishlist.objects.get_or_create(user=request.user)
        wishlist_item, created = WishlistItem.objects.get_or_create(
            wishlist=wishlist,
            product=product
        )
        
        return Response({'message': 'Added to wishlist'})

class RemoveFromWishlistView(APIView):
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, product_id):
        try:
            wishlist = Wishlist.objects.get(user=request.user)
            wishlist_item = WishlistItem.objects.get(
                wishlist=wishlist,
                product_id=product_id
            )
            wishlist_item.delete()
            return Response({'message': 'Removed from wishlist'})
        except (Wishlist.DoesNotExist, WishlistItem.DoesNotExist):
            return Response({'error': 'Item not found'}, status=status.HTTP_404_NOT_FOUND)

# ==================== USER PROFILE VIEWS ====================

class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

class UpdateProfileView(APIView):
    permission_classes = [IsAuthenticated]
    
    def put(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProfileSettingsView(APIView):
    permission_classes = [IsAuthenticated]
    
    def put(self, request):
        user = request.user
        user.first_name = request.data.get('first_name', user.first_name)
        user.last_name = request.data.get('last_name', user.last_name)
        user.email = request.data.get('email', user.email)
        user.phone = request.data.get('phone', user.phone)
        user.save()
        
        serializer = UserSerializer(user)
        return Response(serializer.data)

class UserAddressesView(generics.ListCreateAPIView):
    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class AddAddressView(generics.CreateAPIView):
    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class UpdateAddressView(generics.UpdateAPIView):
    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

class DeleteAddressView(generics.DestroyAPIView):
    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

# ==================== ABOUT & CONTACT VIEWS ====================

class AboutView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        data = {
            'company_name': 'Baby Zone Shop',
            'description': 'Your trusted partner in parenting journey',
            'mission': 'To provide quality products and services for babies and parents',
            'vision': 'To be the most trusted baby care brand',
            'founded': 2024,
            'values': ['Quality', 'Safety', 'Customer First', 'Innovation']
        }
        return Response(data)

class TeamView(generics.ListAPIView):
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        return Employee.objects.filter(is_active=True)[:10]
    
    def get_serializer_class(self):
        return EmployeeSerializer

class FAQView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        faqs = [
            {
                'question': 'How to place an order?',
                'answer': 'You can browse products, add to cart, and proceed to checkout.'
            },
            {
                'question': 'What is the return policy?',
                'answer': 'We accept returns within 30 days of purchase.'
            },
            {
                'question': 'Do you offer international shipping?',
                'answer': 'Currently we only ship within India.'
            }
        ]
        return Response(faqs)

class ContactView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        data = {
            'address': '123 Baby Zone Street, City, Country',
            'phone': '+91 1234567890',
            'email': 'support@babyzone.com',
            'working_hours': 'Mon-Sat: 9 AM - 7 PM',
            'social_media': {
                'facebook': 'https://facebook.com/babyzone',
                'instagram': 'https://instagram.com/babyzone',
                'twitter': 'https://twitter.com/babyzone'
            }
        }
        return Response(data)

class SubmitContactView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        name = request.data.get('name')
        email = request.data.get('email')
        subject = request.data.get('subject')
        message = request.data.get('message')
        
        return Response({
            'message': 'Your message has been sent successfully'
        }, status=status.HTTP_200_OK)

# ==================== OFFERS VIEWS ====================

class OffersView(generics.ListAPIView):
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        return Offer.objects.filter(is_active=True)
    
    def get_serializer_class(self):
        return OfferSerializer

class ActiveOffersView(generics.ListAPIView):
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        return Offer.objects.filter(
            is_active=True,
            valid_from__lte=timezone.now(),
            valid_to__gte=timezone.now()
        )

# ==================== STATISTICS VIEWS ====================

class DashboardStatsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrManager]
    
    def get(self, request):
        today = timezone.now().date()
        
        stats = {
            'total_sales': Order.objects.filter(status='delivered').aggregate(
                total=Sum('total_amount')
            )['total'] or 0,
            'total_orders': Order.objects.count(),
            'total_customers': User.objects.filter(user_type='customer').count(),
            'total_products': Product.objects.count(),
            'low_stock_products': Product.objects.filter(stock__lte=5).count(),
            'today_orders': Order.objects.filter(created_at__date=today).count(),
            'pending_orders': Order.objects.filter(status='pending').count(),
            'active_rentals': RentalOrder.objects.filter(status='active').count(),
            'forum_members': sum([g.members.count() for g in ForumGroup.objects.all()])
        }
        return Response(stats)

class SalesStatsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrManager]
    
    def get(self, request):
        from django.db.models.functions import TruncMonth
        
        monthly_sales = Order.objects.filter(
            status='delivered'
        ).annotate(
            month=TruncMonth('created_at')
        ).values('month').annotate(
            total=Sum('total_amount'),
            count=Count('id')
        ).order_by('-month')
        
        return Response(monthly_sales[:12])

class ProductStatsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrManager]
    
    def get(self, request):
        stats = {
            'top_selling': Product.objects.filter(is_top_selling=True)[:10],
            'most_viewed': Product.objects.order_by('-views')[:10],
            'category_distribution': Category.objects.annotate(
                product_count=Count('products')
            ).values('name', 'product_count')
        }
        
        serializer = ProductSerializer(stats['top_selling'], many=True)
        return Response({
            'top_selling': serializer.data,
            'category_distribution': stats['category_distribution']
        })

# ==================== ENROLLMENT NOTIFICATION ====================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def notify_enrollment(request):
    data = request.data
    enrollment_type = data.get('type')
    item_id = data.get('itemId')

    if not enrollment_type or not item_id:
        return Response({'error': 'type and itemId are required'}, status=status.HTTP_400_BAD_REQUEST)

    user = request.user

    if enrollment_type == 'class':
        try:
            parenting_class = ParentingClass.objects.get(id=item_id, is_active=True)
        except ParentingClass.DoesNotExist:
            return Response({'error': 'Class not found'}, status=status.HTTP_404_NOT_FOUND)

        if ClassEnrollment.objects.filter(parent=user, parenting_class=parenting_class).exists():
            return Response({'error': 'Already enrolled in this class'}, status=status.HTTP_400_BAD_REQUEST)

        enrollment = ClassEnrollment.objects.create(parent=user, parenting_class=parenting_class)
        serializer = ClassEnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    elif enrollment_type == 'workshop':
        try:
            workshop = Workshop.objects.get(id=item_id, is_active=True)
        except Workshop.DoesNotExist:
            return Response({'error': 'Workshop not found'}, status=status.HTTP_404_NOT_FOUND)

        if WorkshopEnrollment.objects.filter(parent=user, workshop=workshop).exists():
            return Response({'error': 'Already registered for this workshop'}, status=status.HTTP_400_BAD_REQUEST)

        enrollment = WorkshopEnrollment.objects.create(parent=user, workshop=workshop)
        serializer = WorkshopEnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    else:
        return Response({'error': 'Invalid type. Use "class" or "workshop"'}, status=status.HTTP_400_BAD_REQUEST)

# ==================== RAZORPAY PAYMENT VIEWS ====================

class CreateRazorpayOrderView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        try:
            amount = request.data.get('amount')
            shipping_name = request.data.get('shipping_name')
            shipping_email = request.data.get('shipping_email')
            shipping_phone = request.data.get('shipping_phone')
            shipping_address = request.data.get('shipping_address')
            
            print(f"Received amount from frontend: {amount}")
            
            if not amount:
                return Response(
                    {'error': 'Amount is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            try:
                amount_int = int(amount)
            except (ValueError, TypeError):
                amount_int = int(float(amount))
            
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            
            order_data = {
                'amount': amount_int,
                'currency': 'INR',
                'receipt': f'order_{request.user.id}_{int(time.time())}',
                'notes': {
                    'user_id': request.user.id,
                    'user_email': request.user.email,
                    'shipping_name': shipping_name,
                    'shipping_email': shipping_email,
                    'shipping_phone': shipping_phone,
                    'shipping_address': shipping_address
                }
            }
            
            razorpay_order = client.order.create(data=order_data)
            
            return Response({
                'id': razorpay_order['id'],
                'amount': razorpay_order['amount'],
                'currency': razorpay_order['currency'],
                'key_id': settings.RAZORPAY_KEY_ID,
                'order_number': f"ORD{int(time.time())}{request.user.id}",
                'order_id': None,
                'amount_in_rupees': amount_int / 100
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"Razorpay order creation error: {e}")
            import traceback
            traceback.print_exc()
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class PaymentListView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    def get_queryset(self):
        queryset = Payment.objects.all()
        
        status = self.request.query_params.get('status')
        if status:
            queryset = queryset.filter(payment_status=status)
        
        method = self.request.query_params.get('method')
        if method:
            queryset = queryset.filter(payment_method=method)
        
        from_date = self.request.query_params.get('from_date')
        to_date = self.request.query_params.get('to_date')
        if from_date:
            queryset = queryset.filter(payment_initiated_at__date__gte=from_date)
        if to_date:
            queryset = queryset.filter(payment_initiated_at__date__lte=to_date)
        
        return queryset

class UserPaymentHistoryView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Payment.objects.filter(order__user=self.request.user).order_by('-payment_initiated_at')

class PaymentDetailView(generics.RetrieveAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Payment.objects.all()
        return Payment.objects.filter(order__user=user)

@method_decorator(csrf_exempt, name='dispatch')
class RazorpayWebhookView(APIView):
    permission_classes = []
    
    def post(self, request):
        try:
            payload = request.body
            signature = request.headers.get('X-Razorpay-Signature')
            
            secret = settings.RAZORPAY_KEY_SECRET
            razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, secret))
            razorpay_client.utility.verify_webhook_signature(payload, signature, secret)
            
            data = json.loads(payload)
            payment_id = data['payload']['payment']['entity']['id']
            order_id = data['payload']['order']['entity']['id']
            status = data['payload']['payment']['entity']['status']
            
            if status == 'captured':
                pass
            
            return Response({'status': 'success'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

# views.py - Update VerifyPaymentView

class VerifyPaymentView(APIView):
    permission_classes = [IsAuthenticated]
    
    @transaction.atomic
    def post(self, request):
        try:
            razorpay_payment_id = request.data.get('razorpay_payment_id')
            razorpay_order_id = request.data.get('razorpay_order_id')
            razorpay_signature = request.data.get('razorpay_signature')
            order_data = request.data.get('order_data', {})
            
            print(f"Verifying payment - Payment ID: {razorpay_payment_id}")
            print(f"Order ID: {razorpay_order_id}")
            print(f"Order data: {order_data}")
            
            # Initialize Razorpay client
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            
            # Verify signature
            params_dict = {
                'razorpay_order_id': razorpay_order_id,
                'razorpay_payment_id': razorpay_payment_id,
                'razorpay_signature': razorpay_signature
            }
            
            try:
                client.utility.verify_payment_signature(params_dict)
                print("✅ Payment signature verified successfully")
            except Exception as e:
                print(f"❌ Signature verification failed: {e}")
                return Response(
                    {'status': 'failed', 'message': 'Payment signature verification failed'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get user's cart
            cart = Cart.objects.filter(user=request.user, is_active=True).first()
            
            if not cart or not cart.items.exists():
                return Response(
                    {'status': 'failed', 'message': 'Cart is empty'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            cart_items = cart.items.all()
            
            # Calculate totals
            regular_total = sum(
                item.quantity * item.product.final_price 
                for item in cart_items if not item.is_rental
            )
            rental_total = sum(
                item.quantity * item.rental_price_per_day * item.rental_days 
                for item in cart_items if item.is_rental
            )
            total_security_deposit = sum(
                item.quantity * item.security_deposit 
                for item in cart_items if item.is_rental
            )
            grand_total = regular_total + rental_total + total_security_deposit
            
            # Generate order number
            import random
            import time
            timestamp = time.strftime('%Y%m%d%H%M%S')
            random_num = random.randint(100, 999)
            order_number = f"ORD{timestamp}{random_num}"
            
            # Create the order
            order = Order.objects.create(
                user=request.user,
                order_number=order_number,
                total_amount=regular_total + rental_total,
                discount_amount=0,
                shipping_charge=0,
                tax_amount=0,
                grand_total=grand_total,
                status='pending',
                payment_status='paid',
                payment_method='razorpay',
                payment_id=razorpay_payment_id,
                shipping_address=order_data.get('shipping_address', ''),
                shipping_name=order_data.get('shipping_name', ''),
                shipping_phone=order_data.get('shipping_phone', ''),
                shipping_email=order_data.get('shipping_email', ''),
                tracking_number='',
                notes=f"Security Deposit Total: ₹{total_security_deposit}" if total_security_deposit > 0 else '',
                admin_notes=''
            )
            
            # Create order items
            order_items = []
            for cart_item in cart_items:
                order_item = OrderItem(
                    order=order,
                    product=cart_item.product,
                    product_name=cart_item.product.name,
                    product_price=cart_item.product.final_price or cart_item.product.price,
                    quantity=cart_item.quantity,
                    subtotal=cart_item.quantity * (cart_item.product.final_price or cart_item.product.price),
                    is_rental=cart_item.is_rental,
                    rental_days=cart_item.rental_days if cart_item.is_rental else 0,
                    start_date=cart_item.start_date if cart_item.is_rental else None,
                    end_date=cart_item.end_date if cart_item.is_rental else None,
                    rental_price_per_day=cart_item.rental_price_per_day if cart_item.is_rental else 0,
                    security_deposit=cart_item.security_deposit if cart_item.is_rental else 0
                )
                order_items.append(order_item)
            
            OrderItem.objects.bulk_create(order_items)
            
            # Create rental orders for rental items
            rental_orders_created = []
            for cart_item in cart_items:
                if cart_item.is_rental:
                    rental_order = RentalOrder.objects.create(
                        user=request.user,
                        rental_product=cart_item.product.rental_info,
                        start_date=cart_item.start_date,
                        end_date=cart_item.end_date,
                        total_price=cart_item.quantity * cart_item.rental_price_per_day * cart_item.rental_days,
                        security_deposit_paid=cart_item.quantity * cart_item.security_deposit,
                        status='pending',
                        notes=f"Order #{order.order_number}"
                    )
                    rental_orders_created.append(rental_order)
            
            # Create payment record
            payment = Payment.objects.create(
                order=order,
                razorpay_payment_id=razorpay_payment_id,
                razorpay_order_id=razorpay_order_id,
                amount=grand_total,
                payment_method='razorpay',
                payment_status='success',
                transaction_id=razorpay_payment_id,
                customer_name=order_data.get('shipping_name', ''),
                customer_email=order_data.get('shipping_email', ''),
                customer_phone=order_data.get('shipping_phone', ''),
                payment_completed_at=timezone.now()
            )
            
            # Create status history
            OrderStatusHistory.objects.create(
                order=order,
                status='pending',
                notes=f"Order placed with payment via Razorpay"
            )
            
            # Clear the cart
            cart.items.all().delete()
            cart.total_amount = 0
            cart.save()
            
            print(f"✅ Order created: {order.order_number}")
            print(f"   Rental orders created: {len(rental_orders_created)}")
            
            # Prepare response
            order_items_data = []
            for item in order.items.all():
                order_items_data.append({
                    'id': item.id,
                    'product_name': item.product_name,
                    'product_price': float(item.product_price),
                    'quantity': item.quantity,
                    'subtotal': float(item.subtotal),
                    'product_image': item.product.image.url if item.product and item.product.image else None,
                    'is_rental': item.is_rental,
                    'rental_days': item.rental_days,
                    'start_date': item.start_date,
                    'end_date': item.end_date
                })
            
            return Response({
                'status': 'success',
                'message': 'Payment verified and order created successfully',
                'order_id': order.id,
                'order_number': order.order_number,
                'items_count': order.items.count(),
                'items': order_items_data,
                'total_amount': float(order.grand_total),
                'rental_orders': [{'id': ro.id, 'status': ro.status} for ro in rental_orders_created]
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"❌ Payment verification error: {e}")
            import traceback
            traceback.print_exc()
            return Response(
                {'status': 'failed', 'message': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )