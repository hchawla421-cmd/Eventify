from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password, check_password
from django.http import JsonResponse
from .models import CustomUser, Event, Registration
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import login
from django.core.mail import send_mail
from django.http import JsonResponse
from django.conf import settings
import requests;
from datetime import date


def home(request):
    return render(request, "home.html")


def ViewEvents(request):
    views = Event.objects.all()
    return render(request , "events.html" ,{"eventData": views})


def CreateEvents(request):
    if not request.session.get('is_admin'):
        messages.error(request, "Only admins can create events.")
        return redirect("Events")
    
    if request.method == 'POST':
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        event_date = request.POST.get('event_date')
        
        # Convert today's date to string (yyyy-mm-dd format)
        today = date.today().isoformat()  # 'YYYY-MM-DD'
        
        # Check if the form dates are earlier than today's date
        if start_date < today or end_date < today or event_date < today:
            messages.error(request, "Event dates cannot be in the past.")
            return redirect('CreateEvent')  # Or return an error page or re-render the form

    return render(request, "createEvent.html")


def insertEvent(request):
    event = Event(
        event_name=request.POST.get('event_name'),
        start_date=request.POST.get('start_date'),
        end_date=request.POST.get('end_date'),
        event_date=request.POST.get('event_date'),
        event_location=request.POST.get('event_location'),
        fees=request.POST.get('fees')
    )
    event.save()
    return redirect("Success")

def deleteEvent(request, event_id):
    event = Event.objects.get(event_id = event_id)
    event.delete()
    return render(request , "DeleteEvent.html")

def UpdateEvent(request, event_id):
    if not request.session.get('is_admin'):
        messages.error(request, "Only admins can update events.")
        return redirect("Events")
    
    event = get_object_or_404(Event, event_id=event_id)
    return render(request, "UpdateEvent.html", {'event': event})

def EditEvent(request, event_id):
    event = get_object_or_404(Event, event_id=event_id)
    event.event_name = request.POST.get('event_name')
    event.start_date = request.POST.get('start_date')
    event.end_date = request.POST.get('end_date')
    event.event_date = request.POST.get('event_date')
    event.event_location = request.POST.get('event_location')
    event.fees = request.POST.get('fees')
    event.save()
    return redirect("Events")

@login_required
def register_for_event(request, event_id):
    user_id = request.session.get('user_id')  # Retrieve the logged-in user's ID
    user = get_object_or_404(CustomUser, pk=user_id)
    event = get_object_or_404(Event, event_id=event_id)

    # Check if the user is already registered for the event
    if Registration.objects.filter(user=user, event=event).exists():
        return JsonResponse({'status': 'already_registered'}, status=400)

    # Register the user for the event
    Registration.objects.create(user=user, event=event)

    # Send confirmation email
    subject = f"Registration Confirmation for {event.event_name}"
    message = f"Hi {user.username},\n\nYou have successfully registered for the event '{event.event_name}' scheduled on {event.event_date} at {event.event_location}.\n\nThank you!"
    send_mail(
        subject,
        message,
        'no-reply@example.com',
        [user.email],
        fail_silently=False,
    )

    return JsonResponse({'status': 'registered'}, status=200)

def LoginUser(request):
    return render(request, "login.html")

def CheckUser(request):
    email = request.POST.get('email')
    password = request.POST.get('password')

    try:
        # Attempt to get user by email
        user = CustomUser.objects.get(email=email)
        if check_password(password, user.password):
            # Set session data for the user and login the user explicitly
            login(request, user)  # Ensure user is logged in and session is set
            request.session['is_logged_in'] = True
            request.session['user_id'] = user.user_id
            request.session['username'] = user.username
            request.session['is_admin'] = user.is_admin


            return redirect("Home") 

        else:
            messages.error(request, "Login failed: Incorrect password.")
            return render(request, "login.html")

    except CustomUser.DoesNotExist:
        messages.error(request, "Login failed: Email not registered.")
        return render(request, "login.html")

def RegisterUser(request):
    return render(request, "signup.html")


def CreateUser(request):
    username = request.POST.get('username')
    email = request.POST.get('email')
    password = request.POST.get('password')
    
    if CustomUser.objects.filter(email=email).exists():
        messages.error(request, 'Email already exists.')
        return redirect("RegisterUser")
    
    user = CustomUser(username=username, email=email, password=make_password(password))
    user.save()
    messages.success(request, 'User registered successfully!')
    return redirect("LoginUser")



def ai_info_page(request, event_id):
    # Fetch event details
    event = get_object_or_404(Event, pk=event_id)
    location = event.event_location

    # Call AI API or external service for hotel/hangout spot info
    google_places_api_key = settings.GOOGLE_PLACES_API_KEY
    url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
    params = {
        "query": f"hotels and hangout spots near {location}",
        "key": google_places_api_key
    }

    response = requests.get(url, params=params)
    data = response.json()

    # Pass data to the template
    return render(request, "ai_info.html", {"event": event, "places": data.get("results", [])})



def logout_CustomUser(request):
    request.session.flush()
    messages.success(request, "Logged out successfully.")
    return redirect("LoginUser")


def ContactUs(request):
    return render(request, "Contact.html")

def AboutUs(request):
    return render(request, "About.html")

def SuccessPage(request):
    return render(request, "successPage.html")


def your_view(request):
    referer = request.META.get('HTTP_REFERER', '/')
    return render(request, 'home.html', {'referer': referer})
