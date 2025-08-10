
# quizzes/admin.py

from django.contrib import admin
from .models import Quiz, Question, StudentQuizAttempt, StudentAnswer

# تسجيل النماذج بلوحة التحكم للمشرف
admin.site.register(Quiz)
admin.site.register(Question)
admin.site.register(StudentQuizAttempt)
admin.site.register(StudentAnswer)

