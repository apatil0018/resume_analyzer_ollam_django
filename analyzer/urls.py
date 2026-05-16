from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('upload/', views.upload_resume, name='upload_resume'),
    path('analysis/<uuid:analysis_id>/', views.analysis_detail, name='analysis_detail'),
    path('analyses/', views.analysis_list, name='analysis_list'),
    path('analysis/<uuid:analysis_id>/delete/', views.delete_analysis, name='delete_analysis'),
    path('api/ollama-status/', views.check_ollama_status, name='ollama_status'),
]
