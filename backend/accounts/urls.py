from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('profile/', views.UserProfileView.as_view(), name='profile'),
    # Refresh the access token (ROTATE_REFRESH_TOKENS is enabled in settings)
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    # Alias used by base.html which calls /api/auth/user/
    path('user/', views.UserProfileView.as_view(), name='user-alias'),
    # Email verification
    path('verify-email/', views.VerifyEmailView.as_view(), name='verify-email'),
    path('resend-verification/', views.ResendVerificationView.as_view(), name='resend-verification'),
]
