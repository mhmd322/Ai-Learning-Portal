from django.urls import path
from .views import (
    instructor_courses, create_course, course_lessons, create_lesson,
    available_courses, s_course_lessons, view_lesson, 
)

urlpatterns = [
    # Instructor URLs
    path("instructor/", instructor_courses, name="instructor_courses"),
    path("instructor/create/", create_course, name="create_course"),
    path("instructor/<int:course_id>/", course_lessons, name="course_lessons"),
    path("instructor/<int:course_id>/lesson/add/", create_lesson, name="create_lesson"),

    # Student URLs
    path("student/", available_courses, name="student_courses"),
    path("student/lesson/<int:lesson_id>/", view_lesson, name="view_lesson"),
    path('student/course/<int:course_id>/lessons/', s_course_lessons, name='s_course_lessons'),
]
