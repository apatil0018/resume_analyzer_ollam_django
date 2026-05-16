import json
import logging
import time
from datetime import datetime

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

from .forms import ResumeUploadForm
from .models import ResumeUpload, AnalysisResult, JobDescription
from .services import OllamaService
from .utils import extract_text_from_file, clean_text

logger = logging.getLogger('analyzer')


def dashboard(request):
    """Main dashboard view."""
    recent_analyses = AnalysisResult.objects.select_related('resume').order_by('-created_at')[:5]
    total_resumes = ResumeUpload.objects.count()
    total_analyses = AnalysisResult.objects.count()
    avg_score = 0
    if total_analyses > 0:
        scores = [a.overall_score for a in AnalysisResult.objects.all() if a.overall_score]
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0

    # Check Ollama status
    ollama = OllamaService()
    ollama_connected = ollama.check_connection()
    available_models = ollama.get_available_models()

    context = {
        'recent_analyses': recent_analyses,
        'total_resumes': total_resumes,
        'total_analyses': total_analyses,
        'avg_score': avg_score,
        'ollama_connected': ollama_connected,
        'available_models': available_models,
        'form': ResumeUploadForm(),
    }
    return render(request, 'analyzer/dashboard.html', context)


@require_http_methods(["GET", "POST"])
def upload_resume(request):
    """Handle resume upload and trigger analysis."""
    if request.method == 'POST':
        form = ResumeUploadForm(request.POST, request.FILES)
        if form.is_valid():
            file = request.FILES['resume_file']
            try:
                # Save the resume
                resume = ResumeUpload.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    file=file,
                    original_filename=file.name,
                    file_size=file.size,
                    status='processing'
                )

                # Extract text
                file.seek(0)
                raw_text = extract_text_from_file(file, file.name)
                cleaned_text = clean_text(raw_text)

                if not cleaned_text:
                    resume.status = 'failed'
                    resume.save()
                    return JsonResponse({
                        'success': False,
                        'error': 'Could not extract text from the resume. Please check the file.'
                    }, status=400)

                # Prepare job context
                job_description_text = form.cleaned_data.get('job_description', '')
                required_skills_str = form.cleaned_data.get('required_skills', '')
                required_skills = [s.strip() for s in required_skills_str.split(',') if s.strip()]
                job_title = form.cleaned_data.get('job_title', '')
                company = form.cleaned_data.get('company', '')

                # Save job description if provided
                job_desc_obj = None
                if job_description_text and job_title:
                    job_desc_obj = JobDescription.objects.create(
                        title=job_title,
                        company=company,
                        description=job_description_text,
                        required_skills=required_skills_str,
                        experience_level=form.cleaned_data.get('experience_level', 'mid') or 'mid'
                    )

                # Run Ollama analysis
                ollama = OllamaService()

                # Extract resume info
                logger.info(f"Extracting info from resume: {file.name}")
                info = ollama.extract_resume_info(cleaned_text)

                # Full analysis
                logger.info(f"Running full analysis on: {file.name}")
                analysis_data = ollama.analyze_resume(
                    cleaned_text,
                    job_description=job_description_text,
                    required_skills=required_skills
                )

                # Save analysis result
                duration = analysis_data.pop('_duration', None)
                raw_response = analysis_data.pop('_raw', '')

                result = AnalysisResult.objects.create(
                    resume=resume,
                    job_description=job_desc_obj,
                    candidate_name=info.get('name', ''),
                    email=info.get('email', ''),
                    phone=info.get('phone', ''),
                    location=info.get('location', ''),
                    years_of_experience=info.get('years_of_experience'),
                    current_role=info.get('current_role', ''),
                    education=info.get('education', ''),
                    skills=json.dumps(info.get('skills', [])),
                    raw_text=cleaned_text[:5000],
                    overall_score=analysis_data.get('overall_score'),
                    skills_match_score=analysis_data.get('skills_match_score'),
                    experience_score=analysis_data.get('experience_score'),
                    education_score=analysis_data.get('education_score'),
                    strengths=json.dumps(analysis_data.get('strengths', [])),
                    weaknesses=json.dumps(analysis_data.get('weaknesses', [])),
                    recommendations=json.dumps(analysis_data.get('recommendations', [])),
                    missing_skills=json.dumps(analysis_data.get('missing_skills', [])),
                    summary=analysis_data.get('summary', ''),
                    hiring_recommendation=analysis_data.get('hiring_recommendation', 'maybe'),
                    ollama_model='phi',
                    analysis_duration=duration,
                    raw_llm_response=raw_response[:2000],
                )

                resume.status = 'completed'
                resume.processed_at = datetime.now()
                resume.save()

                logger.info(f"Analysis complete: {result.id}")
                return JsonResponse({
                    'success': True,
                    'analysis_id': str(result.id),
                    'redirect_url': f'/analysis/{result.id}/'
                })

            except Exception as e:
                logger.error(f"Analysis failed: {e}", exc_info=True)
                if 'resume' in locals():
                    resume.status = 'failed'
                    resume.save()
                return JsonResponse({'success': False, 'error': str(e)}, status=500)
        else:
            return JsonResponse({'success': False, 'errors': form.errors}, status=400)

    # GET request
    form = ResumeUploadForm()
    return render(request, 'analyzer/upload.html', {'form': form})


def analysis_detail(request, analysis_id):
    """Display detailed analysis result."""
    result = get_object_or_404(AnalysisResult, id=analysis_id)

    # Parse JSON fields
    skills = []
    strengths = []
    weaknesses = []
    recommendations = []
    missing_skills = []

    try:
        skills = json.loads(result.skills) if result.skills else []
    except (json.JSONDecodeError, TypeError):
        skills = []

    try:
        strengths = json.loads(result.strengths) if result.strengths else []
    except (json.JSONDecodeError, TypeError):
        strengths = []

    try:
        weaknesses = json.loads(result.weaknesses) if result.weaknesses else []
    except (json.JSONDecodeError, TypeError):
        weaknesses = []

    try:
        recommendations = json.loads(result.recommendations) if result.recommendations else []
    except (json.JSONDecodeError, TypeError):
        recommendations = []

    try:
        missing_skills = json.loads(result.missing_skills) if result.missing_skills else []
    except (json.JSONDecodeError, TypeError):
        missing_skills = []

    context = {
        'result': result,
        'skills': skills,
        'strengths': strengths,
        'weaknesses': weaknesses,
        'recommendations': recommendations,
        'missing_skills': missing_skills,
        'score_grade': result.get_score_grade(),
        'recommendation_color': result.get_recommendation_color(),
    }
    return render(request, 'analyzer/analysis_detail.html', context)


def analysis_list(request):
    """List all analyses."""
    analyses = AnalysisResult.objects.select_related('resume', 'job_description').order_by('-created_at')
    return render(request, 'analyzer/analysis_list.html', {'analyses': analyses})


def check_ollama_status(request):
    """API endpoint to check Ollama connection status."""
    ollama = OllamaService()
    connected = ollama.check_connection()
    models = ollama.get_available_models()
    return JsonResponse({
        'connected': connected,
        'models': models,
        'base_url': ollama.base_url,
        'model': ollama.model,
    })


def delete_analysis(request, analysis_id):
    """Delete an analysis result."""
    if request.method == 'POST':
        result = get_object_or_404(AnalysisResult, id=analysis_id)
        result.resume.delete()  # Also deletes the file
        result.delete()
        messages.success(request, 'Analysis deleted successfully.')
    return redirect('analysis_list')
