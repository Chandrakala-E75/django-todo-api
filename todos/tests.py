# todos/tests.py

from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Todo
import time

class TodoAPITests(APITestCase):

    def setUp(self):
        """
        Set up common test data before each test method runs.
        Creates a test user and a token for authentication.
        """
        self.user = User.objects.create_user(username='testuser', password='testpassword')
        self.client.force_authenticate(user=self.user) # Authenticate the client for API requests

        # Reverse the URLs to ensure consistency
        self.todo_list_url = reverse('todo-list-create')
        self.user_register_url = reverse('user-register')
        self.api_token_auth_url = reverse('api_token_auth') # Use the name from urls.py

    # --- Test User Registration ---
    def test_user_registration(self):
        """
        Ensure we can register a new user.
        """
        data = {'username': 'newuser', 'password': 'newpassword'}
        response = self.client.post(self.user_register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data) # Check if token is returned
        self.assertEqual(User.objects.count(), 2) # testuser + newuser (self.user + newuser)

    def test_user_registration_missing_fields(self):
        """
        Ensure we cannot register a user with missing fields.
        """
        data = {'username': 'incompleteuser'} # Missing password
        response = self.client.post(self.user_register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', response.data)

    # --- Test Token Authentication ---
    def test_obtain_auth_token(self):
        """
        Ensure we can obtain an authentication token for an existing user.
        """
        data = {'username': 'testuser', 'password': 'testpassword'}
        # Use a new unauthenticated client for this test, as self.client is already authenticated
        unauthenticated_client = self.client_class()
        response = unauthenticated_client.post(self.api_token_auth_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)

    def test_obtain_auth_token_invalid_credentials(self):
        """
        Ensure we cannot obtain a token with invalid credentials.
        """
        data = {'username': 'testuser', 'password': 'wrongpassword'}
        unauthenticated_client = self.client_class()
        response = unauthenticated_client.post(self.api_token_auth_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('non_field_errors', response.data)

    # --- Test To-Do List (GET) ---
    def test_get_todo_list(self):
        """
        Ensure we can retrieve a list of todos for the authenticated user.
        """
        # Create two todo items for ordering test
        Todo.objects.create(title='My First Todo', owner=self.user)
        time.sleep(0.001) # <--- ADD THIS LINE (1 millisecond delay)
        Todo.objects.create(title='My Second Todo', owner=self.user, completed=True)

        # Request the list endpoint with explicit ordering
        response = self.client.get(self.todo_list_url + '?ordering=-created_at', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)
        # Assert the order based on -created_at (newest first)
        self.assertEqual(response.data['results'][0]['title'], 'My Second Todo')
        self.assertEqual(response.data['results'][1]['title'], 'My First Todo')

    def test_get_todo_list_unauthenticated(self):
        """
        Ensure unauthenticated users cannot retrieve todos.
        """
        self.client.force_authenticate(user=None) # Remove authentication
        response = self.client.get(self.todo_list_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- Test To-Do Creation (POST) ---
    def test_create_todo(self):
        """
        Ensure we can create a new todo item.
        """
        data = {'title': 'New Todo', 'description': 'Description for new todo', 'completed': False}
        response = self.client.post(self.todo_list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Todo.objects.count(), 1)
        self.assertEqual(Todo.objects.get().title, 'New Todo')
        self.assertEqual(Todo.objects.get().owner, self.user) # Check ownership

    def test_create_todo_missing_title(self):
        """
        Ensure we cannot create a todo without a title.
        """
        data = {'description': 'Missing title'}
        response = self.client.post(self.todo_list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('title', response.data)

    # --- Test To-Do Detail (GET, PUT, PATCH, DELETE) ---
    def test_get_todo_detail(self):
        """
        Ensure we can retrieve a single todo item.
        """
        todo = Todo.objects.create(title='Single Todo', owner=self.user)
        url = reverse('todo-retrieve-update-destroy', kwargs={'pk': todo.pk})
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Single Todo')

    def test_update_todo(self):
        """
        Ensure we can update an existing todo item.
        """
        todo = Todo.objects.create(title='Todo to Update', owner=self.user)
        url = reverse('todo-retrieve-update-destroy', kwargs={'pk': todo.pk})
        data = {'title': 'Updated Todo', 'completed': True}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        todo.refresh_from_db()
        self.assertEqual(todo.title, 'Updated Todo')
        self.assertTrue(todo.completed)

    def test_patch_todo(self):
        """
        Ensure we can partially update an existing todo item.
        """
        todo = Todo.objects.create(title='Todo to Patch', owner=self.user, completed=False)
        url = reverse('todo-retrieve-update-destroy', kwargs={'pk': todo.pk})
        data = {'completed': True}
        response = self.client.patch(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        todo.refresh_from_db()
        self.assertTrue(todo.completed)

    def test_delete_todo(self):
        """
        Ensure we can delete a todo item.
        """
        todo = Todo.objects.create(title='Todo to Delete', owner=self.user)
        url = reverse('todo-retrieve-update-destroy', kwargs={'pk': todo.pk})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Todo.objects.count(), 0)

    # --- Test Object-Level Permissions ---
    def test_user_cannot_access_other_users_todo(self):
        """
        Ensure a user cannot access another user's todo item.
        """
        other_user = User.objects.create_user(username='otheruser', password='otherpassword')
        other_todo = Todo.objects.create(title='Other User\'s Todo', owner=other_user)

        # Try to access other_todo with current testuser
        url = reverse('todo-retrieve-update-destroy', kwargs={'pk': other_todo.pk})
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND) # Should not be found for testuser

    def test_user_cannot_update_other_users_todo(self):
        """
        Ensure a user cannot update another user's todo item.
        """
        other_user = User.objects.create_user(username='otheruser', password='otherpassword')
        other_todo = Todo.objects.create(title='Other User\'s Todo', owner=other_user)

        url = reverse('todo-retrieve-update-destroy', kwargs={'pk': other_todo.pk})
        data = {'title': 'Malicious Update'}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_cannot_delete_other_users_todo(self):
        """
        Ensure a user cannot delete another user's todo item.
        """
        other_user = User.objects.create_user(username='otheruser', password='otherpassword')
        other_todo = Todo.objects.create(title='Other User\'s Todo', owner=other_user)

        url = reverse('todo-retrieve-update-destroy', kwargs={'pk': other_todo.pk})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # --- Test Filtering, Searching, Ordering ---
    def test_filter_todos_by_completed(self):
        """
        Ensure filtering by 'completed' status works.
        """
        Todo.objects.create(title='Completed Todo', owner=self.user, completed=True)
        Todo.objects.create(title='Incomplete Todo', owner=self.user, completed=False)

        response = self.client.get(self.todo_list_url + '?completed=true', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertTrue(response.data['results'][0]['completed'])

    def test_search_todos_by_title(self):
        """
        Ensure searching by 'title' works.
        """
        Todo.objects.create(title='Meeting Notes', owner=self.user)
        Todo.objects.create(title='Grocery List', owner=self.user)

        response = self.client.get(self.todo_list_url + '?search=Meeting', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['title'], 'Meeting Notes')

    def test_order_todos_by_title_ascending(self):
        """
        Ensure ordering by 'title' ascending works.
        """
        Todo.objects.create(title='B Todo', owner=self.user)
        Todo.objects.create(title='A Todo', owner=self.user)

        response = self.client.get(self.todo_list_url + '?ordering=title', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results'][0]['title'], 'A Todo')
        self.assertEqual(response.data['results'][1]['title'], 'B Todo')

    def test_order_todos_by_title_descending(self):
        """
        Ensure ordering by 'title' descending works.
        """
        Todo.objects.create(title='B Todo', owner=self.user)
        Todo.objects.create(title='A Todo', owner=self.user)

        response = self.client.get(self.todo_list_url + '?ordering=-title', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results'][0]['title'], 'B Todo')
        self.assertEqual(response.data['results'][1]['title'], 'A Todo')