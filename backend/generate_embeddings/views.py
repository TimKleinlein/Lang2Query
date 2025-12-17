from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.conf import settings
import json
import ast
import pandas as pd

from .generate_vectorDB import generate_embeddings

@csrf_exempt  # Disable CSRF for now, better to use tokens later
@require_POST
def generate_embeddings_api(request):
    try:
        csv_file = request.FILES["file"]  # InMemoryUploadedFile or TemporaryUploadedFile
        result = generate_embeddings(
            input_csv=csv_file,
            model_path=settings.MODEL_PATH,
            out_parquet_path=settings.PARQUET_PATH,
            out_faiss_index_path=settings.FAISS_PATH,
            out_metadata_csv_path=settings.META_CSV,
        )
        return JsonResponse(result)

    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)