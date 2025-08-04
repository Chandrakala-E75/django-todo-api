# todo_api_project/todo_api_project/urls.py

from django.contrib import admin
from django.urls import path, include
#from rest_framework.authtoken.views import obtain_auth_token
from todos.views import CustomAuthToken

# Import schema views
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
#from drf_spectacular.utils import extend_schema # This import is correct and needed!

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('todos.urls')),
    # THIS LINE NEEDS TO BE MODIFIED AS SHOWN BELOW:
    path('api-token-auth/', CustomAuthToken.as_view(), name='api_token_auth'),

    # API Documentation URLs
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    # Optional UI:
    path('api/schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/schema/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]