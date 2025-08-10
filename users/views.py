# users/views.py

from django.shortcuts import render, redirect
from .forms import CustomUserCreationForm
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages


def register_view(request):
    """
    يسجّل مستخدم جديد ويتم تعيين دوره تلقائيًا كطالب.
    """
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = "student"  # تعيين افتراضي كطالب
            user.save()
            messages.success(request, "تم إنشاء الحساب بنجاح. يمكنك تسجيل الدخول الآن.")
            return redirect("login")
        else:
            print("Form errors:", form.errors)  # ← إضافة هذه السطر مهم!
    else:
        form = CustomUserCreationForm()
    return render(request, "users/register.html", {"form": form})


def login_view(request):
    """
    يعالج عملية تسجيل الدخول ويوجّه المستخدم حسب دوره:
    - الطالب → لوحة الطالب
    - المعلم → لوحة المعلم
    - المدير → لوحة المدير
    """
    if request.method == "POST":
        email = request.POST["email"]
        password = request.POST["password"]
        user = authenticate(request, email=email, password=password)
        if user is not None:
            login(request, user)
            role = user.role
            if role == "student":
                return redirect("home")
            elif role == "instructor":
                return redirect("home")
            elif role == "admin":
                return redirect("admin_dashboard")
            else:
                messages.error(request, "نوع المستخدم غير معروف.")
        else:
            messages.error(request, "بيانات الدخول غير صحيحة.")
    return render(request, "users/login.html")


def logout_view(request):
    """
    يسجّل خروج المستخدم.
    """
    logout(request)
    messages.info(request, "تم تسجيل الخروج.")
    return redirect("login")


def home(request):
    return render(request, "home.html")  # أنشئ home.html في templates
