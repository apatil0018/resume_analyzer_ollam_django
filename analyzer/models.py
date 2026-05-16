from django.db import models
from django.contrib.auth.models import User
import uuid


class ResumeUpload(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    file = models.FileField(upload_to='resumes/%Y/%m/%d/')
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Resume Upload'
        verbose_name_plural = 'Resume Uploads'

    def __str__(self):
        return f"{self.original_filename} ({self.status})"


class JobDescription(models.Model):
    title = models.CharField(max_length=255)
    company = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    required_skills = models.TextField(blank=True, help_text='Comma-separated skills')
    experience_level = models.CharField(
        max_length=50,
        choices=[
            ('entry', 'Entry Level (0-2 years)'),
            ('mid', 'Mid Level (2-5 years)'),
            ('senior', 'Senior Level (5+ years)'),
            ('lead', 'Lead/Principal'),
        ],
        default='mid'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} at {self.company}"


class AnalysisResult(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resume = models.ForeignKey(ResumeUpload, on_delete=models.CASCADE, related_name='analyses')
    job_description = models.ForeignKey(
        JobDescription, on_delete=models.SET_NULL, null=True, blank=True, related_name='analyses'
    )

    # Extracted Resume Data
    candidate_name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    location = models.CharField(max_length=255, blank=True)
    years_of_experience = models.FloatField(null=True, blank=True)
    current_role = models.CharField(max_length=255, blank=True)
    education = models.TextField(blank=True)
    skills = models.TextField(blank=True)  # JSON string
    raw_text = models.TextField(blank=True)

    # AI Analysis Results
    overall_score = models.FloatField(null=True, blank=True)  # 0-100
    skills_match_score = models.FloatField(null=True, blank=True)
    experience_score = models.FloatField(null=True, blank=True)
    education_score = models.FloatField(null=True, blank=True)

    strengths = models.TextField(blank=True)       # JSON list
    weaknesses = models.TextField(blank=True)       # JSON list
    recommendations = models.TextField(blank=True)  # JSON list
    missing_skills = models.TextField(blank=True)   # JSON list
    summary = models.TextField(blank=True)
    hiring_recommendation = models.CharField(
        max_length=50,
        choices=[
            ('strong_yes', 'Strong Yes'),
            ('yes', 'Yes'),
            ('maybe', 'Maybe'),
            ('no', 'No'),
            ('strong_no', 'Strong No'),
        ],
        blank=True
    )

    # Metadata
    ollama_model = models.CharField(max_length=100, default='phi')
    analysis_duration = models.FloatField(null=True, blank=True)  # seconds
    created_at = models.DateTimeField(auto_now_add=True)
    raw_llm_response = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Analysis Result'
        verbose_name_plural = 'Analysis Results'

    def __str__(self):
        return f"Analysis of {self.resume.original_filename} - Score: {self.overall_score}"

    def get_score_grade(self):
        if self.overall_score is None:
            return 'N/A'
        if self.overall_score >= 85:
            return 'A'
        elif self.overall_score >= 70:
            return 'B'
        elif self.overall_score >= 55:
            return 'C'
        elif self.overall_score >= 40:
            return 'D'
        return 'F'

    def get_recommendation_color(self):
        colors = {
            'strong_yes': '#10b981',
            'yes': '#3b82f6',
            'maybe': '#f59e0b',
            'no': '#ef4444',
            'strong_no': '#7f1d1d',
        }
        return colors.get(self.hiring_recommendation, '#6b7280')
