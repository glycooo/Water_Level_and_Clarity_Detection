from django.contrib import admin
from django.urls import path, include
from . import views

urlpatterns = [
    # for admin panel
    path('', views.login, name='login'),  # Make login the default page
    path('login/', views.login, name='login'),
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('logout/', views.logout, name='logout'),
    # Alias for home/dashboard
    path('home/', views.admin_dashboard, name='home'),
    # Water level dashboard
    path('water-level-dashboard/', views.water_level_dashboard, name='water_level_dashboard'),
    path('api/water-level/', views.water_level_api, name='water_level_api'),
    # Arduino API endpoint for submitting water level data
    path('api/water-level/submit/', views.water_level_submit_api, name='water_level_submit_api'),
    # Water clarity dashboard
    path('water-clarity-dashboard/', views.water_clarity_dashboard, name='water_clarity_dashboard'),
    path('api/water-clarity/', views.water_clarity_api, name='water_clarity_api'),
    # Arduino API endpoint for submitting water clarity data
    path('api/water-clarity/submit/', views.water_clarity_submit_api, name='water_clarity_submit_api'),
    # History dashboards
    path('history/clarity/', views.history_clarity, name='history_clarity'),
    path('history/level/', views.history_level, name='history_level'),
    # Alerts dashboard
    path('alerts/', views.alerts_dashboard, name='alerts_dashboard'),
]
