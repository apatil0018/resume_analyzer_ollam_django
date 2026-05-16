from django import forms
from .models import JobDescription


class ResumeUploadForm(forms.Form):
    resume_file = forms.FileField(
        label='Resume File',
        help_text='Upload PDF, DOCX, or TXT file (max 10MB)',
        widget=forms.FileInput(attrs={
            'accept': '.pdf,.docx,.txt',
            'class': 'file-input',
            'id': 'resumeFile',
        })
    )
    job_title = forms.CharField(
        max_length=255,
        required=False,
        label='Job Title (Optional)',
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Senior Python Developer',
            'class': 'form-input',
        })
    )
    company = forms.CharField(
        max_length=255,
        required=False,
        label='Company (Optional)',
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Google, Microsoft',
            'class': 'form-input',
        })
    )
    job_description = forms.CharField(
        required=False,
        label='Job Description (Optional)',
        help_text='Paste the job description for targeted analysis',
        widget=forms.Textarea(attrs={
            'rows': 5,
            'placeholder': 'Paste job description here for matched analysis...',
            'class': 'form-textarea',
        })
    )
    required_skills = forms.CharField(
        required=False,
        label='Required Skills (Optional)',
        help_text='Comma-separated list of skills',
        widget=forms.TextInput(attrs={
            'placeholder': 'Python, Django, REST API, PostgreSQL',
            'class': 'form-input',
        })
    )
    experience_level = forms.ChoiceField(
        choices=[
            ('', 'Any Level'),
            ('entry', 'Entry Level (0-2 years)'),
            ('mid', 'Mid Level (2-5 years)'),
            ('senior', 'Senior Level (5+ years)'),
            ('lead', 'Lead/Principal'),
        ],
        required=False,
        label='Required Experience Level',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    def clean_resume_file(self):
        file = self.cleaned_data.get('resume_file')
        if file:
            from .utils import validate_resume_file
            valid, error = validate_resume_file(file)
            if not valid:
                raise forms.ValidationError(error)
        return file


class JobDescriptionForm(forms.ModelForm):
    class Meta:
        model = JobDescription
        fields = ['title', 'company', 'description', 'required_skills', 'experience_level']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Job Title'}),
            'company': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Company Name'}),
            'description': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 8}),
            'required_skills': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Python, Django, AWS'}),
            'experience_level': forms.Select(attrs={'class': 'form-select'}),
        }
