from django.core.management.base import BaseCommand
from courses.models import Lesson
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pickle
import os

class Command(BaseCommand):
    help = "إعادة تدريب نظام التوصيات"

    def handle(self, *args, **kwargs):
        self.stdout.write("📊 جاري تحميل البيانات...")

        lessons = Lesson.objects.all()
        if not lessons.exists():
            self.stdout.write("🚫 لا توجد دروس في النظام.")
            return

        data = []
        for lesson in lessons:
            data.append({
                "lesson_id": lesson.id,
                "lesson_title": lesson.title,
                "lesson_desc": getattr(lesson, "description", ""),  # تعديل لتفادي الخطأ
            })

        df = pd.DataFrame(data)

        # تجهيز النصوص
        texts = (df["lesson_title"] + " " + df["lesson_desc"]).fillna("")

        # تحويل النصوص إلى شعاع TF-IDF
        vectorizer = TfidfVectorizer(stop_words=None)
        tfidf_matrix = vectorizer.fit_transform(texts)

        # حساب تشابه الدروس
        cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)

        # حفظ الموديل والمصفوفة
        model_path = os.path.join("recommendations", "recs_model.pkl")
        with open(model_path, "wb") as f:
            pickle.dump((df, vectorizer, cosine_sim), f)

        self.stdout.write(self.style.SUCCESS("✅ تم تدريب وحفظ نموذج التوصيات بنجاح"))
