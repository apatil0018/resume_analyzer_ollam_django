from django.contrib import admin
from .models import ResumeUpload, JobDescription, AnalysisResult


@admin.register(ResumeUpload)
class ResumeUploadAdmin(admin.ModelAdmin):
    list_display = ['original_filename', 'status', 'file_size', 'uploaded_at']
    list_filter = ['status', 'uploaded_at']
    search_fields = ['original_filename']
    readonly_fields = ['id', 'uploaded_at', 'processed_at']


@admin.register(JobDescription)
class JobDescriptionAdmin(admin.ModelAdmin):
    list_display = ['title', 'company', 'experience_level', 'created_at']
    list_filter = ['experience_level']
    search_fields = ['title', 'company']


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    list_display = ['candidate_name', 'current_role', 'overall_score',
                    'hiring_recommendation', 'ollama_model', 'created_at']
    list_filter = ['hiring_recommendation', 'ollama_model', 'created_at']
    search_fields = ['candidate_name', 'email']
    readonly_fields = ['id', 'created_at', 'raw_llm_response']
