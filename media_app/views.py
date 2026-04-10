from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.http import JsonResponse, HttpResponseRedirect
from django.urls import reverse
from django.db.models import Sum, Count
from PIL import Image
import time

from .models import (
    MediaUpload, AnalysisResult, UploadStatus,
    Producer, Product, ProductCategory, Inventory, QualityScore,
    Customer, Order, OrderItem, OrderStatus,
    PurchaseHistory, ProductPrediction, InteractionLog
)
from .forms import MediaUploadForm
from ai_engine import predict


def home(request):
    return render(request, 'media_app/home.html')


def upload_view(request):
    if request.method == 'POST':
        form = MediaUploadForm(request.POST, request.FILES)
        if form.is_valid():
            upload = form.save(commit=False)
            upload.filename = upload.file.name
            upload.file_size = upload.file.size
            
            try:
                img = Image.open(upload.file)
                upload.width, upload.height = img.size
                upload.file.seek(0)
            except:
                pass
            
            upload.status = UploadStatus.PROCESSING
            upload.save()
            
            start_time = time.time()
            
            try:
                result = predict(upload.file)
                upload.file.seek(0)
                
                AnalysisResult.objects.create(
                    upload=upload,
                    predicted_class=result.get('predicted_class', 'unknown'),
                    confidence=result.get('confidence', 0.0),
                    all_predictions=result.get('all_predictions', {})
                )
                
                upload.status = UploadStatus.COMPLETED
                upload.processing_time = time.time() - start_time
                upload.processed_timestamp = timezone.now()
                upload.save()
                
                messages.success(request, f'Analysis complete: {result.get("predicted_class")}')
                return redirect('detail', upload_id=upload.id)
                
            except Exception as e:
                upload.status = UploadStatus.FAILED
                upload.save()
                messages.error(request, f'Analysis failed: {str(e)}')
                return redirect('upload')
    else:
        form = MediaUploadForm()
    
    return render(request, 'media_app/upload.html', {'form': form})


def gallery_view(request):
    uploads_list = MediaUpload.objects.all()
    paginator = Paginator(uploads_list, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'media_app/gallery.html', {'page_obj': page_obj})


def detail_view(request, upload_id):
    upload = get_object_or_404(MediaUpload, id=upload_id)
    result = getattr(upload, 'result', None)
    
    return render(request, 'media_app/detail.html', {
        'upload': upload,
        'result': result
    })


def delete_view(request, upload_id):
    upload = get_object_or_404(MediaUpload, id=upload_id)
    
    if request.method == 'POST':
        if upload.file:
            if upload.file.name:
                upload.file.delete()
        upload.delete()
        messages.success(request, 'Upload deleted successfully')
        return redirect('gallery')
    
    return render(request, 'media_app/confirm_delete.html', {'upload': upload})


def health_check(request):
    from ai_engine import is_model_loaded
    
    status = {
        'status': 'ok',
        'model_loaded': is_model_loaded(),
    }
    
    return JsonResponse(status)


def marketplace_home(request):
    products = Product.objects.filter(is_active=True).select_related('producer', 'inventory')[:20]
    categories = ProductCategory.objects.all()
    producer_count = Producer.objects.filter(is_active=True).count()
    product_count = Product.objects.filter(is_active=True).count()
    available_units = (
        Inventory.objects.filter(product__is_active=True).aggregate(total=Sum('quantity')).get('total') or 0
    )
    
    return render(request, 'marketplace/home.html', {
        'products': products,
        'categories': categories,
        'producer_count': producer_count,
        'product_count': product_count,
        'available_units': available_units,
    })


def product_list(request):
    category = request.GET.get('category')
    producer_id = request.GET.get('producer')
    
    products = Product.objects.filter(is_active=True).select_related('producer', 'inventory')
    
    if category:
        products = products.filter(category=category)
    if producer_id:
        products = products.filter(producer_id=producer_id)
    
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    categories = ProductCategory.objects.all()
    producers = Producer.objects.filter(is_active=True)
    
    return render(request, 'marketplace/products.html', {
        'page_obj': page_obj,
        'categories': categories,
        'producers': producers
    })


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    demand_data = predict.predict_demand(product.id, days_ahead=7)
    
    return render(request, 'marketplace/product_detail.html', {
        'product': product,
        'demand_data': demand_data
    })


def cart_view(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total = 0
    
    for product_id, quantity in cart.items():
        try:
            product = Product.objects.get(id=product_id, is_active=True)
            item_total = float(product.price_per_unit) * quantity
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'total': item_total
            })
            total += item_total
        except Product.DoesNotExist:
            continue
    
    return render(request, 'marketplace/cart.html', {
        'cart_items': cart_items,
        'total': total
    })


def add_to_cart(request, product_id):
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        cart = request.session.get('cart', {})
        
        if str(product_id) in cart:
            cart[str(product_id)] += quantity
        else:
            cart[str(product_id)] = quantity
        
        request.session['cart'] = cart
        messages.success(request, 'Added to cart!')
    
    return redirect('product_list')


def remove_from_cart(request, product_id):
    cart = request.session.get('cart', {})
    if str(product_id) in cart:
        del cart[str(product_id)]
        request.session['cart'] = cart
        messages.success(request, 'Removed from cart!')
    
    return redirect('cart')


def checkout(request):
    cart = request.session.get('cart', {})
    
    if not cart:
        messages.warning(request, 'Your cart is empty!')
        return redirect('product_list')
    
    customer_id = request.session.get('customer_id')
    if not customer_id:
        messages.warning(request, 'Please login to checkout!')
        return redirect('product_list')
    
    try:
        customer = Customer.objects.get(id=customer_id)
    except Customer.DoesNotExist:
        messages.warning(request, 'Customer not found!')
        return redirect('product_list')
    
    order = Order.objects.create(
        customer=customer,
        status=OrderStatus.PENDING
    )
    
    total = 0
    for product_id, quantity in cart.items():
        product = Product.objects.get(id=product_id)
        unit_price = product.price_per_unit
        subtotal = float(unit_price) * quantity
        
        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=quantity,
            unit_price=unit_price
        )
        
        PurchaseHistory.objects.create(
            customer=customer,
            product=product,
            quantity=quantity,
            price_at_purchase=unit_price
        )
        
        total += subtotal
    
    order.total_amount = total
    order.save()
    
    request.session['cart'] = {}
    messages.success(request, f'Order #{order.id} placed successfully!')
    
    return redirect('order_confirmation', order_id=order.id)


def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'marketplace/order_confirmation.html', {'order': order})


def my_orders(request):
    customer_id = request.session.get('customer_id')
    if not customer_id:
        messages.warning(request, 'Please login to view orders!')
        return redirect('product_list')
    
    orders = Order.objects.filter(customer_id=customer_id).prefetch_related('items__product')
    
    return render(request, 'marketplace/my_orders.html', {'orders': orders})


def quick_reorder(request, order_id):
    customer_id = request.session.get('customer_id')
    if not customer_id:
        messages.warning(request, 'Please login!')
        return redirect('product_list')
    
    order = get_object_or_404(Order, id=order_id, customer_id=customer_id)
    
    cart = request.session.get('cart', {})
    for item in order.items.all():
        if str(item.product_id) in cart:
            cart[str(item.product_id)] += float(item.quantity)
        else:
            cart[str(item.product_id)] = float(item.quantity)
    
    request.session['cart'] = cart
    messages.success(request, 'Items added to cart!')
    
    return redirect('cart')


def frequent_orders(request):
    customer_id = request.session.get('customer_id')
    if not customer_id:
        return JsonResponse({'error': 'Not authenticated'}, status=401)
    
    frequent_items = predict.get_frequently_ordered_items(customer_id)
    return JsonResponse({'items': frequent_items})


def producer_dashboard(request):
    producer_id = request.session.get('producer_id')
    if not producer_id:
        return redirect('product_list')
    
    try:
        producer = Producer.objects.get(id=producer_id)
    except Producer.DoesNotExist:
        messages.error(request, 'Producer not found!')
        return redirect('product_list')
    
    products = Product.objects.filter(producer=producer).select_related('inventory')
    low_stock = [p for p in products if p.inventory.is_low_stock if hasattr(p, 'inventory')]
    
    recent_quality_scores = QualityScore.objects.filter(
        inventory__product__producer=producer
    ).order_by('-created_at')[:10]
    
    return render(request, 'producer/dashboard.html', {
        'producer': producer,
        'products': products,
        'low_stock': low_stock,
        'quality_scores': recent_quality_scores
    })


def assess_quality(request, inventory_id):
    inventory = get_object_or_404(Inventory, id=inventory_id)
    
    if request.method == 'POST':
        upload_id = request.POST.get('upload_id')
        
        try:
            upload = MediaUpload.objects.get(id=upload_id)
            result = predict(upload.file)
            upload.file.seek(0)
            
            quality = result.get('quality_analysis', {})
            xai = result.get('xai_explanation', {})
            
            quality_score = QualityScore.objects.create(
                inventory=inventory,
                color_score=quality.get('color_score', 0),
                size_score=quality.get('size_score', 0),
                ripeness_score=quality.get('ripeness_score', 0),
                overall_grade=quality.get('overall_grade', 'C'),
                is_rotten=quality.get('is_rotten', False),
                confidence=result.get('confidence', 0),
                image=upload.file,
                model_version='v1.0',
                xai_explanation=xai
            )
            
            if quality.get('is_rotten', False):
                inventory.quantity = 0
                inventory.save()
                messages.warning(request, 'Product marked as rotten - inventory set to 0')
            else:
                messages.success(request, f'Quality assessed: Grade {quality_score.overall_grade}')
            
            return redirect('producer_dashboard')
            
        except MediaUpload.DoesNotExist:
            messages.error(request, 'Upload not found!')
    
    return render(request, 'producer/assess_quality.html', {'inventory': inventory})


def demand_forecast(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    days = int(request.GET.get('days', 7))
    
    predictions = []
    for i in range(1, days + 1):
        pred = predict.predict_demand(product.id, days_ahead=i)
        if pred:
            predictions.append(pred)
    
    return render(request, 'producer/forecast.html', {
        'product': product,
        'predictions': predictions
    })


def admin_dashboard(request):
    total_producers = Producer.objects.filter(is_active=True).count()
    total_products = Product.objects.filter(is_active=True).count()
    total_customers = Customer.objects.filter(is_active=True).count()
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status=OrderStatus.PENDING).count()
    
    recent_orders = Order.objects.all()[:10]
    recent_interactions = InteractionLog.objects.all()[:10]
    
    total_predictions = InteractionLog.objects.filter(interaction_type='predict').count()
    total_overrides = InteractionLog.objects.filter(interaction_type='override').count()
    
    accuracy = None
    if total_predictions > 0:
        accuracy = ((total_predictions - total_overrides) / total_predictions) * 100
    
    grade_dist = QualityScore.objects.values('overall_grade').annotate(count=Count('id'))
    
    return render(request, 'admin/dashboard.html', {
        'total_producers': total_producers,
        'total_products': total_products,
        'total_customers': total_customers,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'recent_orders': recent_orders,
        'recent_interactions': recent_interactions,
        'accuracy': accuracy,
        'grade_dist': list(grade_dist)
    })


def model_performance(request):
    total_predictions = InteractionLog.objects.filter(interaction_type='predict').count()
    total_overrides = InteractionLog.objects.filter(interaction_type='override').count()
    
    accuracy = None
    if total_predictions > 0:
        accuracy = ((total_predictions - total_overrides) / total_predictions) * 100
    
    grade_dist = QualityScore.objects.values('overall_grade').annotate(count=Count('id'))
    
    return JsonResponse({
        'total_predictions': total_predictions,
        'total_overrides': total_overrides,
        'accuracy': accuracy,
        'grade_distribution': list(grade_dist)
    })
