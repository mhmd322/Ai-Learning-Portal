from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from users import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("users/", include("users.urls")),
    path("courses/", include("courses.urls")),
    path("quizzes/", include("quizzes.urls")),
    path("recommendations/", include("recommendations.urls")),

    # ✅ الصفحة الرئيسية
    path('', views.home, name='home'),
]
