# todo_api_project/todos/serializers.py

from rest_framework import serializers
from .models import Todo
from django.contrib.auth.models import User

class TodoSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source='owner.username')

    class Meta:
        model = Todo
        fields = ['id', 'title', 'description', 'completed', 'created_at','owner']
        #fields = '__all__' # This includes all fields from the Todo model

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # This will print the fields that DRF has actually registered for this serializer instance
        print(f"DEBUG (Serializer): Fields being used: {list(self.fields.keys())}")

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)  # Password should only be writable, not readable

    class Meta:
        model = User
        fields = ['username', 'password']  # We only need username and password for registration

    def create(self, validated_data):
        # Create a new user with the provided username and a hashed password
        user = User.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password']
        )
        return user