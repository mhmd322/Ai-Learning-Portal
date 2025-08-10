# recommendations/ai_engine.py
"""
AI Engine - Hybrid recommender (Collaborative + Content-based).
ضع هذا الملف في recommendations/ai_engine.py
"""
import logging
from typing import List, Dict
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from django.db.models import Q
from courses.models import Lesson
from quizzes.models import StudentQuizAttempt
from users.models import User

logger = logging.getLogger(__name__)


def build_user_item_matrix():
    """
    Builds a pandas DataFrame: rows=student_id, cols=lesson_id, values=score (0..100).
    Returns:
        df_pivot: DataFrame (students x lessons) with NaN where no interaction.
        lessons_meta: DataFrame with lesson_id,title,content
    """
    attempts_qs = StudentQuizAttempt.objects.filter(is_submitted=True).select_related('quiz__lesson', 'student')
    rows = []
    for a in attempts_qs:
        # safety checks
        if not a.quiz or not getattr(a.quiz, "lesson", None):
            continue
        try:
            student_id = a.student_id
            lesson_id = a.quiz.lesson.id
            score = float(a.score) if a.score is not None else np.nan
            rows.append((student_id, lesson_id, score))
        except Exception:
            continue

    if not rows:
        return pd.DataFrame(), pd.DataFrame()

    df = pd.DataFrame(rows, columns=["student_id", "lesson_id", "score"])
    # aggregate (mean) in case multiple attempts per lesson
    df = df.groupby(["student_id", "lesson_id"], as_index=False)["score"].mean()
    df_pivot = df.pivot(index="student_id", columns="lesson_id", values="score")
    # lessons meta
    lessons = Lesson.objects.all()
    lessons_meta = pd.DataFrame([{
        "lesson_id": l.id,
        "title": getattr(l, "title", "") or "",
        "content": (getattr(l, "content", "") or "") + " " + (getattr(l, "title", "") or "")
    } for l in lessons])
    lessons_meta = lessons_meta.set_index("lesson_id")
    return df_pivot, lessons_meta


def collaborative_scores_for_student(df_pivot: pd.DataFrame, student_id: int) -> pd.Series:
    """
    Compute CF predicted scores for unseen lessons for a given student using simple user-based CF (cosine).
    Returns pandas Series indexed by lesson_id with predicted score (0..100).
    """
    if df_pivot.empty or student_id not in df_pivot.index:
        return pd.Series(dtype=float)

    # fill NaN with 0 for cosine similarity (practical approach)
    user_item = df_pivot.fillna(0)
    target_vec = user_item.loc[student_id].values.reshape(1, -1)
    other_vecs = user_item.values  # includes target row too

    # compute cosine similarities
    sims = cosine_similarity(target_vec, other_vecs)[0]  # length = n_users
    # remove self similarity
    user_idx = list(user_item.index).index(student_id)
    sims[user_idx] = 0.0

    # weighted sum of other users' ratings
    weighted = np.dot(sims, other_vecs)  # shape = (n_items,)
    denom = np.sum(sims) if np.sum(sims) > 0 else 1.0
    scores = weighted / denom  # these are in same scale as original (0..100)

    result = pd.Series(scores, index=user_item.columns)
    return result


def content_scores_for_student(lessons_meta: pd.DataFrame, df_pivot: pd.DataFrame, student_id: int) -> pd.Series:
    """
    Compute content-based similarity scores:
    - TF-IDF on lesson content.
    - Student profile vector = weighted sum of TF-IDF vectors of solved lessons (weights = normalized score).
    Returns pandas Series indexed by lesson_id with scores in 0..1.
    """
    if lessons_meta.empty:
        return pd.Series(dtype=float)

    # prepare TF-IDF
    lesson_ids = lessons_meta.index.tolist()
    docs = lessons_meta["content"].fillna("").astype(str).tolist()
    tf = TfidfVectorizer(max_features=5000, stop_words="arabic")
    try:
        tfidf_matrix = tf.fit_transform(docs)
    except Exception:
        # fallback without stop_words if arabic stopwords not available
        tf = TfidfVectorizer(max_features=5000)
        tfidf_matrix = tf.fit_transform(docs)

    id_to_pos = {lid: pos for pos, lid in enumerate(lesson_ids)}

    # build student profile
    if df_pivot.empty or student_id not in df_pivot.index:
        # cold start: return zeros
        return pd.Series(0.0, index=lesson_ids)

    student_series = df_pivot.loc[student_id].dropna()
    if student_series.empty:
        # no prior interactions
        return pd.Series(0.0, index=lesson_ids)

    # weights normalized 0..1
    scores = (student_series - student_series.min()) / (student_series.max() - student_series.min() + 1e-9)
    # build profile as weighted sum
    vectors = []
    weights = []
    for lid, sc in scores.items():
        if lid in id_to_pos:
            vectors.append(tfidf_matrix[id_to_pos[lid]].toarray().ravel())
            weights.append(float(sc))
    if not vectors:
        return pd.Series(0.0, index=lesson_ids)

    profile_vec = np.average(np.vstack(vectors), axis=0, weights=weights)  # shape (n_features,)

    # compute cosine similarity profile_vec vs all lessons
    # handle dense representation
    from sklearn.preprocessing import normalize
    lesson_matrix = tfidf_matrix.toarray()  # may be big; acceptable for medium datasets
    # normalize
    lesson_matrix_norm = normalize(lesson_matrix)
    profile_norm = normalize(profile_vec.reshape(1, -1))
    sims = cosine_similarity(profile_norm, lesson_matrix_norm)[0]  # length = n_lessons

    return pd.Series(sims, index=lesson_ids)


def generate_ai_recommendations(student: User, top_k: int = 5, alpha: float = 0.6) -> List[Dict]:
    """
    Main entry: returns a list of recommendation dicts:
      [{'lesson': <Lesson obj>, 'score': float (0..100), 'reason': str}, ...]
    """
    df_pivot, lessons_meta = build_user_item_matrix()
    if lessons_meta.empty:
        # no lessons in DB
        return []

    # popularity baseline (average score or count) in case of cold start
    attempts = StudentQuizAttempt.objects.filter(is_submitted=True).select_related('quiz__lesson')
    popularity = attempts.values_list('quiz__lesson_id', flat=True)
    pop_counts = pd.Series(list(popularity)).value_counts().astype(float)
    pop_scores = (pop_counts / pop_counts.max() * 100).to_dict()  # 0..100

    # collaborative scores
    cf_scores = collaborative_scores_for_student(df_pivot, student.id)  # may be empty

    # content scores (0..1) -> scale to 0..100
    content_s = content_scores_for_student(lessons_meta, df_pivot, student.id) * 100

    # unify index set = all lessons
    lesson_ids = lessons_meta.index.tolist()
    cf_s_full = pd.Series(index=lesson_ids, dtype=float)
    # fill cf_s_full with cf_scores where available, else NaN
    for lid in lesson_ids:
        cf_s_full[lid] = cf_scores.get(lid, np.nan)
    # replace NaN by popularity-based baseline (if available) or 0
    for lid in lesson_ids:
        if np.isnan(cf_s_full[lid]):
            cf_s_full[lid] = pop_scores.get(lid, 0.0)

    content_s_full = content_s.reindex(lesson_ids).fillna(0.0)

    # final score
    final_scores = alpha * cf_s_full + (1.0 - alpha) * content_s_full

    # remove lessons student already attempted
    attempted_lids = set()
    if not df_pivot.empty and student.id in df_pivot.index:
        attempted_lids = set(df_pivot.loc[student.id].dropna().index.tolist())

    candidates = [(lid, final_scores[lid]) for lid in lesson_ids if lid not in attempted_lids]
    candidates_sorted = sorted(candidates, key=lambda x: x[1], reverse=True)[:top_k]

    results = []
    for lid, score in candidates_sorted:
        try:
            lesson_obj = Lesson.objects.get(id=lid)
        except Lesson.DoesNotExist:
            continue

        # build reason heuristically
        reason_parts = []
        # if content similarity high
        if content_s_full.get(lid, 0) > 40:
            reason_parts.append("محتوى مشابه لما درسته")
        if cf_s_full.get(lid, 0) > 40:
            reason_parts.append("طلاب مشابهون استفادوا من هذا الدرس")
        if not reason_parts:
            reason_parts.append("مقترح بناءً على تحليلات الأداء")

        reason = " و ".join(reason_parts)
        results.append({
            "lesson": lesson_obj,
            "score": float(round(score, 2)),
            "reason": reason
        })

    return results


# ---------------------------------------------------------
# recommendations/tasks.py  (تعديل صغير — استخدم ملفك الحالي واجعلّه يستدعي ai_engine)
# استبدل/عدّل المهمة الحالية لتستدعي generate_ai_recommendations
