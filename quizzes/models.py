# quizzes/models.py

from django.db import models
from users.models import User
from courses.models import Lesson


class Quiz(models.Model):
    """
    اختبار مرتبط بدرس محدد، يتم إنشاؤه من قبل المعلم المرتبط بالدرس.
    """
    lesson = models.OneToOneField(Lesson, on_delete=models.CASCADE, related_name="quiz")
    title = models.CharField(max_length=200)
    duration_minutes = models.PositiveIntegerField(default=10)  # المدة الزمنية لحل الاختبار بالدقائق
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Quiz: {self.title}"


class Question(models.Model):
    """
    سؤال داخل اختبار، يحتوي على 4 خيارات مع تحديد الإجابة الصحيحة.
    """
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    text = models.TextField()
    option_1 = models.CharField(max_length=255)
    option_2 = models.CharField(max_length=255)
    option_3 = models.CharField(max_length=255)
    option_4 = models.CharField(max_length=255)
    correct_option = models.PositiveSmallIntegerField(choices=[(1, "1"), (2, "2"), (3, "3"), (4, "4")])

    def __str__(self):
        return self.text


class StudentQuizAttempt(models.Model):
    """
    تمثل محاولة الطالب لاختبار محدد.
    الطالب يمكنه إعادة المحاولة إذا كانت نتيجته أقل من 50٪.
    """
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="quiz_attempts")
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    score = models.FloatField(null=True, blank=True)  # يتم حسابها بعد الإرسال
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    is_submitted = models.BooleanField(default=False)  # يتم تعيينها True عند إنهاء المحاولة

    def __str__(self):
        return f"{self.student.email} - {self.quiz.title}"

    def can_retry(self):
        """
        إذا كانت نتيجة الطالب أقل من 50٪، يمكنه إعادة المحاولة مرة واحدة فقط.
        """
        return self.score is not None and self.score < 50


class StudentAnswer(models.Model):
    """
    إجابة الطالب على سؤال معين داخل محاولته.
    """
    attempt = models.ForeignKey(StudentQuizAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.PositiveSmallIntegerField(choices=[(1, "1"), (2, "2"), (3, "3"), (4, "4")])
    is_correct = models.BooleanField()

    def __str__(self):
        return f"{self.attempt.student.email} - Q{self.question.id}"
