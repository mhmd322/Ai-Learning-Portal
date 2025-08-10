# recommendations/urls.py

from django.urls import path
from .views import student_recommendations

urlpatterns = [
    path("student/", student_recommendations, name="student_recommendations"),
]
