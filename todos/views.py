from django.shortcuts import render
# todo_api_project/todos/views.py

from rest_framework import generics, status
from rest_framework.response import Response
from .serializers import TodoSerializer, UserSerializer
from django.contrib.auth.models import User
from .models import Todo
from rest_framework.permissions import IsAuthenticatedOrReadOnly,IsAuthenticated
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.views import ObtainAuthToken
from drf_spectacular.utils import extend_schema, extend_schema_view


class TodoListCreate(generics.ListCreateAPIView):
    queryset = Todo.objects.all()
    serializer_class = TodoSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    filterset_fields = ['completed', 'created_at']
    search_fields = ['title', 'description']
    ordering_fields = ['title', 'created_at', 'completed']  # Fields to allow ordering by
    # Default ordering if none is specified in the URL
    ordering = ['-created_at']  # Example: default to ne

    def get_queryset(self):  # Add this method
        """
        This view should return a list of all the todos
        for the currently authenticated user.
        """
        user = self.request.user
        if user.is_authenticated:
            return Todo.objects.filter(owner=user)
        return Todo.objects.none()

    def perform_create(self, serializer):
       print(f"DEBUG: Request user is: {self.request.user}")  # <-- ADD THIS LINE
       print(f"DEBUG: Is user authenticated? {self.request.user.is_authenticated}")
       serializer.save(owner=self.request.user)
       print(f"DEBUG (AFTER SAVE): Serializer data is: {serializer.data}")

class TodoRetrieveUpdateDestroy(generics.RetrieveUpdateDestroyAPIView):
    queryset = Todo.objects.all()
    serializer_class = TodoSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):  # Add this method as well
        """
        Ensure a user can only retrieve/update/delete their own todo.
        """
        user = self.request.user
        if user.is_authenticated:
            return Todo.objects.filter(owner=user)
        return Todo.objects.none()

class UserRegister(generics.CreateAPIView):
    queryset = User.objects.all() # Or User.objects.none() as this is primarily for creation
    serializer_class = UserSerializer
    permission_classes = [] # No permissions needed for registration
    authentication_classes = [] # No authentication needed for registration

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save() # This calls the create method in UserSerializer

        # Optionally, create and return an auth token immediately after registration
        from rest_framework.authtoken.models import Token # Import Token model
        token, created = Token.objects.get_or_create(user=user)

        return Response({
            "message": "User registered successfully",
            "username": user.username,
            "token": token.key
        }, status=status.HTTP_201_CREATED)

@extend_schema_view(
    post=extend_schema(
        summary="Obtain authentication token (Login)",
        description="Allows a user to log in and obtain an authentication token.",
        request={"application/json": {"example": {"username": "your_username", "password": "your_password"}}},
        responses={
            200: {
                "description": "Token obtained successfully.",
                "examples": [
                    {"application/json": {"token": "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0"}}
                ]
            },
            400: {"description": "Bad Request - Invalid credentials."}
        }
    )
)
class CustomAuthToken(ObtainAuthToken):
    """
    API View to obtain authentication token. This custom view is primarily to
    provide proper documentation for the ObtainAuthToken endpoint.
    """
    pass # We don't need to add any custom logic, just inherit.