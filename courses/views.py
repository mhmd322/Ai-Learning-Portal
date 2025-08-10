# courses/views.py

from django.shortcuts import render, redirect, get_object_or_404
from .models import Course, Lesson
from .forms import CourseForm, LessonForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages


def is_instructor(user):
    return user.is_authenticated and user.role == "instructor"


def is_student(user):
    return user.is_authenticated and user.role == "student"


# ---------- Instructor Views ----------

@login_required
@user_passes_test(is_instructor)
def instructor_courses(request):
    courses = Course.objects.filter(instructor=request.user)
    return render(request, "courses/instructor_courses.html", {"courses": courses})


@login_required
@user_passes_test(is_instructor)
def create_course(request):
    if request.method == "POST":
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save(commit=False)
            course.instructor = request.user
            course.save()
            messages.success(request, "تم إنشاء الكورس بنجاح.")
            return redirect("instructor_courses")
    else:
        form = CourseForm()
    return render(request, "courses/create_course.html", {"form": form})


@login_required
@user_passes_test(is_instructor)
def course_lessons(request, course_id):
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    lessons = course.lessons.all()
    return render(request, "courses/course_lessons.html", {"course": course, "lessons": lessons})


@login_required
@user_passes_test(is_instructor)
def create_lesson(request, course_id):
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    if request.method == "POST":
        form = LessonForm(request.POST)
        if form.is_valid():
            lesson = form.save(commit=False)
            lesson.course = course
            lesson.save()
            messages.success(request, "تم إضافة الدرس بنجاح.")
            return redirect("course_lessons", course_id=course.id)
    else:
        form = LessonForm(initial={"course": course})
    return render(request, "courses/create_lesson.html", {"form": form, "course": course})


# ---------- Student Views ----------

@login_required
@user_passes_test(is_student)
def available_courses(request):
    courses = Course.objects.all()
    return render(request, "courses/student_courses.html", {"courses": courses})


@login_required
@user_passes_test(is_student)
def view_lesson(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    return render(request, "courses/view_lesson.html", {"lesson": lesson})

@login_required
@user_passes_test(is_student)
def s_course_lessons(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    lessons = Lesson.objects.filter(course=course).order_by('id')
    return render(request, 'courses/s_course_lessons.html', {'course': course, 'lessons': lessons})