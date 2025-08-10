# quizzes/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils import timezone
from django.contrib import messages

from .models import Quiz, Question, StudentQuizAttempt, StudentAnswer
from .forms import QuizForm, QuestionForm

from users.models import User
from courses.models import Lesson

from recommendations.tasks import generate_recommendations_task


def is_instructor(user):
    return user.is_authenticated and user.role == "instructor"


def is_student(user):
    return user.is_authenticated and user.role == "student"


# ---------- Instructor Views ----------

@login_required
@user_passes_test(is_instructor)
def create_quiz(request):
    """
    يتيح للمعلم إنشاء اختبار جديد مرتبط بدرس.
    """
    if request.method == "POST":
        form = QuizForm(request.POST)
        if form.is_valid():
            quiz = form.save()
            messages.success(request, "تم إنشاء الاختبار بنجاح.")
            return redirect("add_question", quiz.id)
    else:
        form = QuizForm()
    return render(request, "quizzes/create_quiz.html", {"form": form})


@login_required
@user_passes_test(is_instructor)
def add_question(request, quiz_id):
    """
    يتيح للمعلم إضافة سؤال إلى اختبار معين.
    """
    quiz = get_object_or_404(Quiz, id=quiz_id)
    if request.method == "POST":
        form = QuestionForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "تمت إضافة السؤال.")
            return redirect("add_question", quiz.id)
    else:
        form = QuestionForm(initial={"quiz": quiz})
    return render(request, "quizzes/add_question.html", {"form": form, "quiz": quiz})


# ---------- Student Views ----------

@login_required
@user_passes_test(is_student)
def start_quiz(request, quiz_id):
    """
    يبدأ الطالب محاولة جديدة إذا لم يسبق له النجاح أو إذا كان راسبًا ويمكنه الإعادة.
    """
    quiz = get_object_or_404(Quiz, id=quiz_id)
    previous_attempts = StudentQuizAttempt.objects.filter(student=request.user, quiz=quiz).order_by("-started_at")

    if previous_attempts.exists():
        last_attempt = previous_attempts.first()
        if not last_attempt.can_retry():
            messages.info(request, "لقد أتممت هذا الاختبار بالفعل.")
            return redirect("quiz_result", quiz.id)

    # إنشاء محاولة جديدة
    attempt = StudentQuizAttempt.objects.create(student=request.user, quiz=quiz)
    questions = quiz.questions.all()
    return render(request, "quizzes/start_quiz.html", {"quiz": quiz, "questions": questions, "attempt": attempt})


@login_required
@user_passes_test(is_student)
def submit_quiz(request, attempt_id):
    """
    يعالج إرسال إجابات الطالب وحساب النتيجة.
    """
    attempt = get_object_or_404(StudentQuizAttempt, id=attempt_id, student=request.user)
    quiz = attempt.quiz
    questions = quiz.questions.all()
    correct = 0
    total = questions.count()

    for question in questions:
        selected = int(request.POST.get(f"question_{question.id}", 0))
        is_correct = selected == question.correct_option
        StudentAnswer.objects.create(
            attempt=attempt,
            question=question,
            selected_option=selected,
            is_correct=is_correct,
        )
        if is_correct:
            correct += 1

    attempt.score = round((correct / total) * 100, 2)
    attempt.finished_at = timezone.now()
    attempt.is_submitted = True
    attempt.save()
    generate_recommendations_task.delay(request.user.id)

    messages.success(request, f"تم إرسال الاختبار. نتيجتك: {attempt.score}%")
    return redirect("quiz_result", quiz.id)


@login_required
@user_passes_test(is_student)
def quiz_result(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    attempt = StudentQuizAttempt.objects.filter(student=request.user, quiz=quiz).order_by("-started_at").first()

    can_retry = False
    score = 0
    recommendation = "لا توجد توصيات"

    if attempt:
        score = attempt.score if attempt.score is not None else 0
        can_retry = attempt.can_retry()
        # لو عندك توصيات مخزنة في attempt أو تحسبها تقدر تعدل هنا
        # مثلاً: recommendation = attempt.recommendation
        # أو توصية ثابتة بناءً على النتيجة:
        if score < 50:
            recommendation = "أنصحك بمراجعة الدرس والمحاولة مرة أخرى."
        else:
            recommendation = "مستوى جيد، استمر بالتقدم!"

    context = {
        "quiz": quiz,
        "attempt": attempt,
        "score": score,
        "recommendation": recommendation,
        "can_retry": can_retry,
    }
    return render(request, "quizzes/quiz_result.html", context)



@login_required
@user_passes_test(is_student)
def student_quizzes(request):
    quizzes = Quiz.objects.all()  # لاحقاً ممكن نعمل فلترة حسب الطالب
    return render(request, "quizzes/student_quizzes.html", {"quizzes": quizzes})