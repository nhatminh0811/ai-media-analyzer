from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.http import JsonResponse
from PIL import Image
import time

from .models import MediaUpload, AnalysisResult, UploadStatus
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