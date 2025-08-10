# recommendations/tasks.py

from celery import shared_task
from quizzes.models import StudentQuizAttempt
from .models import Recommendation
from courses.models import Lesson
from users.models import User
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# قائمة كلمات توقف عربية شائعة
ARABIC_STOP_WORDS = set([
    "في", "من", "إلى", "على", "و", "يا", "عن", "أن", "إن", "لكن", "كما", "أو",
    "ثم", "كل", "لم", "لن", "له", "لها", "إذ", "به", "بها", "هذا", "هذه",
    "هناك", "هو", "هي", "هم", "هن", "ذلك", "تلك", "كان", "كانت", "قد", "ما", "ماذا"
])

@shared_task
def generate_recommendations_task(student_id):
    """
    توليد توصيات ذكية للطالب باستخدام TF-IDF وتحليل اللغة العربية.
    """
    student = User.objects.get(id=student_id)
    attempts = StudentQuizAttempt.objects.filter(student=student, is_submitted=True)

    if not attempts.exists():
        return

    # تحديد الدروس الضعيفة
    weak_lessons_ids = [a.quiz.lesson.id for a in attempts if a.score < 50]
    if not weak_lessons_ids:
        return

    # جلب جميع الدروس
    lessons = Lesson.objects.all()
    lesson_titles = [l.title for l in lessons]

    # TF-IDF بالعربية
    vectorizer = TfidfVectorizer(stop_words=ARABIC_STOP_WORDS)
    tfidf_matrix = vectorizer.fit_transform(lesson_titles)

    # البحث عن الدروس المشابهة
    for weak_lesson_id in weak_lessons_ids:
        weak_lesson = Lesson.objects.get(id=weak_lesson_id)
        weak_index = lesson_titles.index(weak_lesson.title)

        similarities = cosine_similarity(tfidf_matrix[weak_index], tfidf_matrix).flatten()
        similar_indices = [
            i for i in similarities.argsort()[::-1]
            if i != weak_index and similarities[i] > 0.2
        ]

        for idx in similar_indices[:3]:
            similar_lesson = lessons[idx]
            exists = Recommendation.objects.filter(
                student=student, lesson=similar_lesson
            ).exists()
            if not exists:
                Recommendation.objects.create(
                    student=student,
                    lesson=similar_lesson,
                    reason=f"تشابه محتوى مع الدرس '{weak_lesson.title}'"
                )
