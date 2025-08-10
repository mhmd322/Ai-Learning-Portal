# recommendations/models.py

from django.db import models
from users.models import User
from courses.models import Lesson


class Recommendation(models.Model):
    """
    توصية مخصصة لطالب بناءً على أدائه في الدروس.
    """
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="recommendations")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="recommended_to")
    reason = models.CharField(max_length=255)  # لماذا نوصي بهذا الدرس؟
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.email} → {self.lesson.title}"  # توصية لطالب نحو درس معين
