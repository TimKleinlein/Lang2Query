from django.contrib import admin
from django.urls import path

from generate_embeddings.views import generate_embeddings_api
from generate_query.views import generate_query_api
from translate_query.views import translate_query_api

urlpatterns = [
    path('admin/', admin.site.urls),

    # Flat API endpoints
    path('generate_embeddings/', generate_embeddings_api),
    path('generate_query/', generate_query_api),
    path('translate_query/', translate_query_api),
]
