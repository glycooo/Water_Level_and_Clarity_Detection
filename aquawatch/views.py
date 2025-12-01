
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from .models import WaterLevel, WaterClarity
from django.utils import timezone
from datetime import timedelta
import json

# Add views for history dashboards
@login_required
def history_clarity(request):
    """View for the water clarity history dashboard"""
    readings = WaterClarity.objects.all().order_by('-timestamp')[:100]  # Last 100 readings
    return render(request, 'aquawatch/admin/history_clarity.html', {'readings': readings})

@login_required
def history_level(request):
    """View for the water level history dashboard"""
    readings = WaterLevel.objects.all().order_by('-timestamp')[:100]  # Last 100 readings
    return render(request, 'aquawatch/admin/history_level.html', {'readings': readings})

# Create your views here.

def login(request):
    if request.user.is_authenticated:
        return redirect('admin_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        remember = request.POST.get('remember')
        
        # Try to authenticate with username first
        user = authenticate(request, username=username, password=password)
        
        # If that fails, try to find user by email and authenticate
        if user is None:
            try:
                user_by_email = User.objects.get(email=username)
                user = authenticate(request, username=user_by_email.username, password=password)
            except User.DoesNotExist:
                user = None
        
        if user is not None:
            auth_login(request, user)
            if remember:
                request.session.set_expiry(1209600)  # 2 weeks
            else:
                request.session.set_expiry(0)  # Session expires when browser closes
            return redirect('admin_dashboard')  # Redirect to dashboard after login
        else:
            messages.error(request, 'Invalid username/email or password.')
    
    return render(request, 'aquawatch/login.html')

@login_required
def alerts_dashboard(request):
    """View for the alerts dashboard"""
    return render(request, 'aquawatch/admin/alerts.html')

@login_required
def admin_dashboard(request):
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # AJAX request: return partial content only
        return render(request, 'aquawatch/admin/admin_dashboard_content.html')
    else:
        # Full page request
        return render(request, 'aquawatch/admin/admin.dashboard.html')

@login_required
def logout(request):
    auth_logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')

@login_required
def water_level_dashboard(request):
    """View for the water level dashboard"""
    return render(request, 'aquawatch/admin/water_level_dashboard.html')

@login_required
@require_http_methods(["GET"])
def water_level_api(request):
    """API endpoint to fetch water level data"""
    # Get query parameters
    hours = int(request.GET.get('hours', 24))  # Default to last 24 hours
    limit = int(request.GET.get('limit', 100))  # Default to 100 records
    
    # Calculate time range
    end_time = timezone.now()
    start_time = end_time - timedelta(hours=hours)
    
    # Fetch water level data
    water_levels = WaterLevel.objects.filter(
        timestamp__gte=start_time,
        timestamp__lte=end_time
    ).order_by('-timestamp')[:limit]
    
    # Serialize data
    data = {
        'readings': [
            {
                'id': wl.id,
                'level': float(wl.level),
                'timestamp': wl.timestamp.isoformat(),
                'location': wl.location,
                'notes': wl.notes or ''
            }
            for wl in water_levels
        ],
        'latest': None,
        'stats': {
            'count': water_levels.count(),
            'average': 0,
            'min': 0,
            'max': 0,
            'current': 0
        }
    }
    
    # Calculate statistics
    if water_levels.exists():
        levels = [wl.level for wl in water_levels]
        data['stats']['average'] = round(sum(levels) / len(levels), 2)
        data['stats']['min'] = round(min(levels), 2)
        data['stats']['max'] = round(max(levels), 2)
        data['stats']['current'] = round(water_levels.first().level, 2)
        data['latest'] = {
            'id': water_levels.first().id,
            'level': float(water_levels.first().level),
            'timestamp': water_levels.first().timestamp.isoformat(),
            'location': water_levels.first().location,
            'notes': water_levels.first().notes or ''
        }
    
    return JsonResponse(data, safe=False)

@csrf_exempt
@require_http_methods(["POST"])
def water_level_submit_api(request):
    """
    API endpoint for Arduino devices to submit water level readings.
    Accepts POST requests with JSON data.
    
    Expected JSON format:
    {
        "api_key": "your_api_key",
        "level": 75.5,
        "location": "Main Reservoir",
        "notes": "Optional notes"
    }
    """
    try:
        # Parse JSON data
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            # Fallback for form data
            data = {
                'api_key': request.POST.get('api_key'),
                'level': request.POST.get('level'),
                'location': request.POST.get('location', 'Main Reservoir'),
                'notes': request.POST.get('notes', '')
            }
        
        # Validate API key (simple check - you can enhance this later)
        api_key = data.get('api_key')
        expected_key = getattr(settings, 'ARDUINO_API_KEY', 'arduino_secret_key_2024')
        
        if not api_key or api_key != expected_key:
            return JsonResponse({
                'success': False,
                'error': 'Invalid API key'
            }, status=401)
        
        # Validate required fields
        level = data.get('level')
        if level is None:
            return JsonResponse({
                'success': False,
                'error': 'Missing required field: level'
            }, status=400)
        
        try:
            level = float(level)
            if level < 0 or level > 100:
                return JsonResponse({
                    'success': False,
                    'error': 'Level must be between 0 and 100'
                }, status=400)
        except (ValueError, TypeError):
            return JsonResponse({
                'success': False,
                'error': 'Level must be a valid number'
            }, status=400)
        
        # Create water level reading
        water_level = WaterLevel.objects.create(
            level=level,
            location=data.get('location', 'Main Reservoir'),
            notes=data.get('notes', '')
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Water level reading saved successfully',
            'data': {
                'id': water_level.id,
                'level': float(water_level.level),
                'timestamp': water_level.timestamp.isoformat(),
                'location': water_level.location
            }
        }, status=201)
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON format'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Server error: {str(e)}'
        }, status=500)

@login_required
def water_clarity_dashboard(request):
    """View for the water clarity dashboard"""
    return render(request, 'aquawatch/admin/Water_clarity_dashboard.html')

@login_required
@require_http_methods(["GET"])
def water_clarity_api(request):
    """API endpoint to fetch water clarity data"""
    # Get query parameters
    hours = int(request.GET.get('hours', 24))  # Default to last 24 hours
    limit = int(request.GET.get('limit', 100))  # Default to 100 records
    
    # Calculate time range
    end_time = timezone.now()
    start_time = end_time - timedelta(hours=hours)
    
    # Fetch water clarity data
    water_clarities = WaterClarity.objects.filter(
        timestamp__gte=start_time,
        timestamp__lte=end_time
    ).order_by('-timestamp')[:limit]
    
    # Serialize data
    data = {
        'readings': [
            {
                'id': wc.id,
                'clarity': float(wc.clarity),
                'timestamp': wc.timestamp.isoformat(),
                'location': wc.location,
                'notes': wc.notes or ''
            }
            for wc in water_clarities
        ],
        'latest': None,
        'stats': {
            'count': water_clarities.count(),
            'average': 0,
            'min': 0,
            'max': 0,
            'current': 0
        }
    }
    
    # Calculate statistics
    if water_clarities.exists():
        clarities = [wc.clarity for wc in water_clarities]
        data['stats']['average'] = round(sum(clarities) / len(clarities), 2)
        data['stats']['min'] = round(min(clarities), 2)
        data['stats']['max'] = round(max(clarities), 2)
        data['stats']['current'] = round(water_clarities.first().clarity, 2)
        data['latest'] = {
            'id': water_clarities.first().id,
            'clarity': float(water_clarities.first().clarity),
            'timestamp': water_clarities.first().timestamp.isoformat(),
            'location': water_clarities.first().location,
            'notes': water_clarities.first().notes or ''
        }
    
    return JsonResponse(data, safe=False)

@csrf_exempt
@require_http_methods(["POST"])
def water_clarity_submit_api(request):
    """
    API endpoint for Arduino devices to submit water clarity readings.
    Accepts POST requests with JSON data.
    
    Expected JSON format:
    {
        "api_key": "your_api_key",
        "clarity": 85.5,
        "location": "Main Reservoir",
        "notes": "Optional notes"
    }
    """
    try:
        # Parse JSON data
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            # Fallback for form data
            data = {
                'api_key': request.POST.get('api_key'),
                'clarity': request.POST.get('clarity'),
                'location': request.POST.get('location', 'Main Reservoir'),
                'notes': request.POST.get('notes', '')
            }
        
        # Validate API key
        api_key = data.get('api_key')
        expected_key = getattr(settings, 'ARDUINO_API_KEY', 'arduino_secret_key_2024')
        
        if not api_key or api_key != expected_key:
            return JsonResponse({
                'success': False,
                'error': 'Invalid API key'
            }, status=401)
        
        # Validate required fields
        clarity = data.get('clarity')
        if clarity is None:
            return JsonResponse({
                'success': False,
                'error': 'Missing required field: clarity'
            }, status=400)
        
        try:
            clarity = float(clarity)
            if clarity < 0 or clarity > 100:
                return JsonResponse({
                    'success': False,
                    'error': 'Clarity must be between 0 and 100'
                }, status=400)
        except (ValueError, TypeError):
            return JsonResponse({
                'success': False,
                'error': 'Clarity must be a valid number'
            }, status=400)
        
        # Create water clarity reading
        water_clarity = WaterClarity.objects.create(
            clarity=clarity,
            location=data.get('location', 'Main Reservoir'),
            notes=data.get('notes', '')
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Water clarity reading saved successfully',
            'data': {
                'id': water_clarity.id,
                'clarity': float(water_clarity.clarity),
                'timestamp': water_clarity.timestamp.isoformat(),
                'location': water_clarity.location
            }
        }, status=201)
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON format'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Server error: {str(e)}'
        }, status=500)
