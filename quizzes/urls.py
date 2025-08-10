from django.urls import path
from .views import (
    create_quiz,
    add_question,
    start_quiz,
    submit_quiz,
    quiz_result,
    student_quizzes,  # ← نضيف هذا
)

urlpatterns = [
    # Instructor URLs
    path("instructor/create/", create_quiz, name="create_quiz"),
    path("instructor/<int:quiz_id>/add-question/", add_question, name="add_question"),

    # Student URLs
    path("student/", student_quizzes, name="student_quizzes"),  # ← جديدة
    path("start/<int:quiz_id>/", start_quiz, name="start_quiz"),
    path("submit/<int:attempt_id>/", submit_quiz, name="submit_quiz"),
    path("result/<int:quiz_id>/", quiz_result, name="quiz_result"),
]
