from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json
import ast

from .translate_query import sq_resolver

@csrf_exempt
@require_POST
def translate_query_api(request):
    try:
        data = json.loads(request.body)

        query = data.get('query')
        if not query:
            return JsonResponse({'status': 'error', 'message': 'Missing "query"'}, status=400)

        # Safely parse if input is a string representation of a dict
        if isinstance(query, str):
            query = ast.literal_eval(query)

        sql_query = sq_resolver(query)

        return JsonResponse({'status': 'success', 'sql': sql_query})

    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
