from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json

from .generate_query import generate_query

@csrf_exempt  # Disable CSRF for dev/testing
@require_POST
def generate_query_api(request):
    try:
        data = json.loads(request.body)

        question = data.get('question')
        keyword_model = data.get('keyword_extraction_model', 'thewindmom/llama3-med42-8b:latest')
        query_model = data.get('query_creation_model', 'gpt-oss:120b')

        if not question:
            return JsonResponse({'status': 'error', 'message': 'Missing "question"'}, status=400)

        query_result = generate_query(question, keyword_model, query_model)

        return JsonResponse({'status': 'success', 'query': query_result})

    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
