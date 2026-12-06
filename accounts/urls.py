from django.urls import path
from . import views



urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('profile/', views.UserProfileView.as_view(), name='profile'),
    # Alias used by base.html for /api/auth/user
    path('profile/', views.UserProfileView.as_view(), name='user-alias'),
]