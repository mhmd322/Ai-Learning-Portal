# quizzes/forms.py

from django import forms
from .models import Quiz, Question


class QuizForm(forms.ModelForm):
    """
    يستخدمه المعلم لإضافة اختبار لدرس.
    """
    class Meta:
        model = Quiz
        fields = ["lesson", "title", "duration_minutes"]


class QuestionForm(forms.ModelForm):
    """
    يستخدمه المعلم لإضافة سؤال ضمن اختبار.
    """
    class Meta:
        model = Question
        fields = [
            "quiz", "text", "option_1", "option_2", "option_3", "option_4", "correct_option"
        ]
