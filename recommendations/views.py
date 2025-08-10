# مثال view (recommendations/views.py) — إن لم يكن موجود
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import Recommendation

@login_required
def student_recommendations(request):
    recs = Recommendation.objects.filter(student=request.user).order_by("-created_at")
    return render(request, "recommendations/student_recommendations.html", {"recommendations": recs})
