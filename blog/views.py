from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.utils import timezone
from datetime import timedelta
import random

import json
from django.shortcuts import get_object_or_404, redirect
from .models import Submission
from .utils import check_plagiarism_ai

from .models import User, Task, Submission, Notification, Question
from .forms import TeacherCreationForm, StudentCreationForm
from .utils import generate_questions

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import PyPDF2
from docx import Document


def notifications(request):
    if request.user.is_authenticated:
        return {
            'notifications': Notification.objects.filter(
                user=request.user,
                is_read=False
            )
        }
    return {}

@login_required
def final_exam(request, submission_id):
    submission = get_object_or_404(Submission, id=submission_id)

    if submission.student != request.user:
        return redirect('student_dashboard')

    # 🔒 AGAR ALLAQACHON TOPSHIRGAN BO‘LSA
    if submission.is_final_submitted:
        messages.warning(request, "Siz allaqachon yakuniy nazoratni topshirgansiz!")
        return redirect('student_dashboard')

    # savollarni ajratish
    questions_list = []
    if submission.final_questions:
        questions_list = [
            q.strip() for q in submission.final_questions.split("\n") if q.strip()
        ]

    # 🔥 SUBMIT
    if request.method == "POST":
        answers = request.POST.getlist("answers")

        submission.final_answer = answers
        submission.is_final_submitted = True  # 🔥 MUHIM
        submission.save()

        messages.success(request, "Yakuniy nazorat topshirildi!")
        return redirect('student_dashboard')

    return render(request, 'final_exam.html', {
        'submission': submission,
        'questions_list': questions_list
    })



@login_required
def generate_final_questions(request):
    if request.method == "POST":

        submissions = Submission.objects.all()

        for submission in submissions:

            # 🔥 fallback score
            score = submission.student.midterm_score or 3

            # 🔥 TO‘G‘RI YUBORISH
            questions = generate_questions(score)

            submission.final_questions = "\n".join(questions)
            submission.save()

            # 🔔 notification
            Notification.objects.create(
                user=submission.student,
                title="Yakuniy nazorat",
                message="Sizga yakuniy savollar berildi!",
                link=f"/final-exam/{submission.id}/"
            )

        messages.success(request, "Savollar yaratildi!")
        return redirect('student_list')

    return redirect('student_list')




def question_list(request):
    questions = Question.objects.all()
    return render(request, 'question_list.html', {
        'questions': questions
    })

def task_questions(request, task_id):
    questions = Question.objects.filter(task_id=task_id)
    return render(request, 'question_list.html', {
        'questions': questions
    })


def task_list(request):
    if request.method == "POST":
        task_id = request.POST.get('task_id')
        text = request.POST.get('text')
        level = request.POST.get('level')

        if task_id and text and level:
            task = Task.objects.get(id=task_id)

            Question.objects.create(
                task=task,
                text=text,
                level=level
            )

            return redirect('task_list')

    tasks = Task.objects.prefetch_related('question_set').all()

    return render(request, 'tasklist.html', {
        'tasks': tasks
    })


def create_question(request, task_id):
    task = get_object_or_404(Task, id=task_id)

    if request.method == "POST":
        text = request.POST.get('text')
        level = request.POST.get('level')

        Question.objects.create(
            task=task,
            teacher=request.user,
            text=text,
            level=level
        )

        return redirect('teacher_dashboard')

    return render(request, 'create_question.html', {'task': task})


def generate_exam_questions(submission):
    score = submission.midterm_score

    # 🔥 BALLGA MOS SAVOL
    questions = Question.objects.filter(
        task=submission.task,
        level=score
    )

    questions = list(questions)
    random.shuffle(questions)

    return questions[:5]  # 5 ta savol


def check_plagiarism(request, pk):
    submission = get_object_or_404(Submission, id=pk)

    text = submission.practical_work or ""

    if submission.file:
        try:
            file_path = submission.file.path

            if file_path.endswith(".pdf"):
                from PyPDF2 import PdfReader
                reader = PdfReader(file_path)
                for page in reader.pages:
                    text += page.extract_text() or ""

            elif file_path.endswith(".docx"):
                from docx import Document
                doc = Document(file_path)
                text += "\n".join([p.text for p in doc.paragraphs])

        except Exception as e:
            print("FILE ERROR:", e)

    data = check_plagiarism_ai(text)

    submission.plagiarism_percentage = data.get("plagiarism", 0)
    submission.minor_changes_percent = data.get("modified", 0)
    submission.identical_percent = data.get("identical", 0)
    submission.original_percent = data.get("original", 100)
    submission.ai_comment = data.get("comment", "")

    submission.is_checked = True
    submission.save()

    # 🔥 ENG MUHIM
    return redirect('view_student_submission', student_id=submission.student.id)

def get_local_analysis(new_text, user_id, task_id):
    submissions = Submission.objects.filter(task_id=task_id)

    texts = []

    for sub in submissions:
        text = sub.practical_work or ""
        if text.strip():
            texts.append(text)

    if not texts or not new_text.strip():
        return {"total": 0, "minor": 0, "identical": 0}

    texts.append(new_text)

    vectorizer = TfidfVectorizer().fit_transform(texts)
    vectors = vectorizer.toarray()

    cosine_matrix = cosine_similarity(vectors)
    similarities = cosine_matrix[-1][:-1]

    max_sim = max(similarities) if len(similarities) > 0 else 0

    return {
        "total": round(max_sim * 100, 2),
        "minor": round(max_sim * 50, 2),
        "identical": round(max_sim * 50, 2)
    }



# =========================
# 🔐 AUTH
# =========================

def user_login(request):
    if request.method == 'POST':
        u_name = request.POST.get('username')
        p_word = request.POST.get('password')
        selected_role = request.POST.get('role')

        user = authenticate(username=u_name, password=p_word)

        if user is not None:
            if hasattr(user, 'role') and user.role == selected_role:
                auth_login(request, user)

                if user.role == 'admin':
                    return redirect('admin_dashboard')
                elif user.role == 'teacher':
                    return redirect('teacher_dashboard')
                else:
                    return redirect('student_dashboard')
            else:
                messages.error(request, "Rol mos kelmadi!")
        else:
            messages.error(request, "Login yoki parol xato!")

    return render(request, 'login.html')


def logout_view(request):
    auth_logout(request)
    return redirect('login')

# blog/views.py

# blog/views.py


def save_grades(request):
    if request.method == "POST":

        for key, value in request.POST.items():

            if key.startswith("grade_") and value:
                student_id = key.replace("grade_", "")

                student = User.objects.get(id=student_id)

                # 🔒 faqat 1 marta
                if student.midterm_score is None:
                    student.midterm_score = int(value)
                    student.save()

    return redirect('student_list')  # 🔥 shu viewga qaytsin



def students_list(request):
    # Faqat o'qituvchiga biriktirilgan talabalarni olish (to'g'rirog'i)
    students = User.objects.filter(
        role='student',
        teacher=request.user
    )

    return render(request, 'grade_students.html', {'students': students})

# AI orqali plagiatni tekshirish funksiyasi
def check_plagiarism_with_ai(content):
    try:
        openai.api_key = "SIZNING_OPENAI_API_KEYINGIZ"
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Sen plagiat tekshiruvchi mutaxassisman. Matnni tahlil qil va uning originallik darajasini (foizda) faqat raqam bilan qaytar (0-100)."},
                {"role": "user", "content": f"Ushbu matn qanchalik original: {content[:3000]}"} # Limit uchun kesib olamiz
            ],
            temperature=0
        )
        original_percent = int(response.choices[0].message['content'].strip())
        return 100 - original_percent # Plagiat foizi = 100 - originallik
    except Exception as e:
        print(f"AI Xatosi: {e}")
        return 0

@login_required
def check_submission(request, submission_id):
    submission = get_object_or_404(Submission, id=submission_id)

    if request.method == "POST":
        grade = int(request.POST.get("grade"))

        # 🔥 BAHO QO‘YILADI
        submission.midterm_score = grade

        # 🔥 DEADLINE BERILADI
        submission.final_deadline = timezone.now() + timedelta(days=2)

        submission.save()

        # 🔔 NOTIFICATION YARATILADI
        Notification.objects.create(
            user=submission.student,
            title="Yakuniy nazorat",
            message=f"Sizga yakuniy nazorat berildi. Oxirgi muddat: {submission.final_deadline.strftime('%d.%m.%Y %H:%M')}"
        )

        messages.success(request, "Baho saqlandi va yakuniy nazorat berildi!")
        return redirect('teacher_dashboard')

    return render(request, 'check_submission.html', {
        'submission': submission
    })

@login_required
def submit_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)

    if task.deadline < timezone.now():
        messages.error(request, "Vazifa muddati tugagan!")
        return redirect('student_dashboard')

    # 🔒 ENG MUHIM: faqat 1 marta
    existing = Submission.objects.filter(
        task=task,
        student=request.user
    ).exists()

    if existing:
        messages.error(request, "Siz bu vazifani allaqachon topshirgansiz!")
        return redirect('student_dashboard')

    if request.method == 'POST':
        referat_file = request.FILES.get('referat_file')
        practical_text = request.POST.get('practical_work') or ""

        file_text = extract_text_from_file(referat_file) if referat_file else ""
        full_content = f"{file_text} {practical_text}"

        analysis = get_local_analysis(
            full_content,
            request.user.id,
            task.id
        )

        Submission.objects.create(
            task=task,
            student=request.user,
            referat_file=referat_file,
            practical_work=practical_text,
            plagiarism_percentage=analysis['total'],
            minor_changes_percent=analysis['minor'],
            identical_percent=analysis['identical'],
        )

        messages.success(request, f"Topshiriq yuborildi! Plagiat: {analysis['total']}%")
        return redirect('student_dashboard')

    return render(request, 'submit_task.html', {'task': task})





@login_required
def view_student_submission(request, student_id):
    if not (request.user.is_superuser or request.user.role in ['teacher', 'admin']):
        return redirect('dashboard')

    # Talabaning barcha topshiriqlarini vaqtiga qarab olish
    submissions = Submission.objects.filter(student_id=student_id).order_by('submitted_at')
    
    if not submissions.exists():
        messages.warning(request, "Ushbu talaba hali topshiriq topshirmagan!")
        return redirect('my_students')

    # Talaba ma'lumotlarini olish uchun birinchi obyektdan foydalanamiz
    student = submissions.first().student

    return render(request, 'view_submission.html', {
        'submissions': submissions, 
        'student': student
    })


@login_required
def admin_dashboard(request):
    if request.user.role != 'admin':
        return redirect('login')
    
    context = {
        'users': User.objects.all().order_by('-date_joined'),
        'student_count': User.objects.filter(role='student').count(),
        'teacher_count': User.objects.filter(role='teacher').count(),
        'task_count': Task.objects.count(),
        'avg_plagiarism': Submission.objects.aggregate(Avg('plagiarism_percentage'))['plagiarism_percentage__avg'] or 0,
    }
    return render(request, 'admin_dashboard.html', context)


@login_required
def final_exam_entry(request):
    # studentning oxirgi submissionini olish
    submission = Submission.objects.filter(student=request.user).last()

    if not submission:
        messages.error(request, "Sizda hali yakuniy nazorat yo‘q")
        return redirect('student_dashboard')

    return redirect('final_exam', submission_id=submission.id)


@login_required
def student_dashboard(request):
    if request.user.role != 'student':
        return redirect('login')

    # 🔥 HAMMA submission
    submissions = Submission.objects.filter(student=request.user)

    # 🔥 FAQAT YAKUNIY SAVOLI BOR submission
    submission = Submission.objects.filter(
        student=request.user,
        final_questions__isnull=False
    ).last()

    # 🔥 topshirilgan tasklar
    submitted_task_ids = submissions.values_list('task_id', flat=True)

    # 🔥 tasklar
    if request.user.teacher:
        tasks = Task.objects.filter(
            teacher=request.user.teacher
        ).order_by('-created_at')
    else:
        tasks = []

    return render(request, 'student_dashboard.html', {
        'tasks': tasks,
        'submissions': submissions,
        'submission': submission,  # 🔥 ENG MUHIM
        'submitted_task_ids': submitted_task_ids,
        'now': timezone.now()
    })





def edit_task(request, id):
    task = get_object_or_404(Task, id=id)

    if request.method == "POST":
        title = request.POST.get('title')
        description = request.POST.get('description')

        task.title = title
        task.description = description
        task.save()

        messages.success(request, "Mavzu yangilandi!")
        return redirect('task_list')  # 🔁 shu sahifangiz nomi

    return render(request, 'edit_task.html', {
        'task': task
    })


def delete_task(request, id):
    task = get_object_or_404(Task, id=id)

    task.delete()

    messages.success(request, "Mavzu o‘chirildi!")
    return redirect('task_list')  # 🔁 shu sahifangiz nomi




@login_required
def assign_students(request):
    if not request.user.is_superuser: # Faqat admin kirsin
        return redirect('dashboard')

    if request.method == 'POST':
        teacher_id = request.POST.get('teacher_id')
        student_ids = request.POST.getlist('student_ids')
        
        if teacher_id and student_ids:
            teacher = User.objects.get(id=teacher_id)
            User.objects.filter(id__in=student_ids).update(teacher=teacher)
            return redirect('my_students')

    # BARCHA talabalarni ko'rsatish (biriktirilgan bo'lsa ham)
    teachers = User.objects.filter(role='teacher')
    unassigned_students = User.objects.filter(role='student') # __isnull=True olib tashlandi
    
    return render(request, 'assign_students.html', {
        'teachers': teachers,
        'unassigned_students': unassigned_students
    })



@login_required
def teacher_dashboard(request):
    if request.user.role != 'teacher':
        return redirect('login')

    all_submissions = Submission.objects.all().order_by('-id')

    unique_submissions = {}

    for sub in all_submissions:
        if sub.student.id not in unique_submissions:
            unique_submissions[sub.student.id] = sub

    submissions = unique_submissions.values()

    # 🔥 ENG MUHIM QO‘SHILGAN QISM
    for sub in submissions:
        questions = sub.final_questions.split("\n") if sub.final_questions else []
        answers = sub.final_answer or []

        # listga aylantirib olish xavfsizroq
        sub.qa_list = list(zip(questions, answers))

    context = {
        'submissions': submissions,
        'tasks': Task.objects.all(),
        'pending_submissions': len([s for s in submissions if not s.is_checked]),
        'checked_submissions': len([s for s in submissions if s.is_checked]),
    }

    return render(request, 'teacher_dashboard.html', context)




def add_teacher(request):
    if request.user.role != 'admin':
        return redirect('login')

    if request.method == 'POST':
        form = TeacherCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('admin_dashboard')
    else:
        form = TeacherCreationForm()
    return render(request, 'add_teacher.html', {'form': form})

@login_required
def add_student(request):
    if request.user.role != 'admin':
        return redirect('login')

    if request.method == 'POST':
        form = StudentCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('admin_dashboard')
    else:
        form = StudentCreationForm()
    return render(request, 'add_student.html', {'form': form})

# Admin uchun talabalar ro'yxati (nomini login bilan adashmasligi uchun saqladik)
@login_required
def admin_students_list(request): 
    if request.user.role != 'admin':
        return redirect('login')
    students = User.objects.filter(role='student').order_by('-date_joined')
    return render(request, 'students_list.html', {'students': students})

@login_required
def teachers_list(request):
    if request.user.role != 'admin':
        return redirect('login')
    teachers = User.objects.filter(role='teacher').order_by('-date_joined')
    return render(request, 'teachers_list.html', {'teachers': teachers})

@login_required
def my_students(request):
    # 1. Admin uchun shart: Agar foydalanuvchi admin bo'lsa, barcha talabalarni ko'radi
    if request.user.is_superuser or request.user.role == 'admin':
        students = User.objects.filter(role='student')
    
    # 2. O'qituvchi uchun shart: Faqat o'ziga biriktirilgan talabalarni ko'radi
    elif request.user.role == 'teacher':
        students = User.objects.filter(role='student', teacher=request.user)
    
    # 3. Agar roli mos kelmasa (masalan, talaba o'zi kirmoqchi bo'lsa), dashboardga qaytarish
    else:
        return redirect('dashboard') # Login emas, asosiy sahifaga yuboring (chunki u tizimga kirgan)

    return render(request, 'my_students.html', {'students': students})
    


@login_required
def create_task(request):
    if request.user.role != 'teacher':
        return redirect('login')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        deadline = request.POST.get('deadline') # Formadan muddati olish
        
        # Xatolikni oldini olish: barcha maydonlar to'ldirilganini tekshiramiz
        if title and description and deadline:
            Task.objects.create(
                teacher=request.user,
                title=title,
                description=description,
                deadline=deadline # Bazaga saqlash
            )
            messages.success(request, "Vazifa muvaffaqiyatli yaratildi!")
            return redirect('teacher_dashboard')
        else:
            messages.error(request, "Iltimos, barcha maydonlarni, jumladan muddatni (deadline) to'ldiring!")
            
    return render(request, 'create_task.html')



# Plagiatizm tekshiruvi va baholash funksiyalari keyinchalik qo'shiladi (masalan, AI savollar generatsiyasi va baholash logikasi)


def extract_text_from_file(file):
    ext = file.name.split('.')[-1].lower()
    text = ""

    try:
        if ext == 'pdf':
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                text += page.extract_text() or ""

        elif ext == 'docx':
            doc = Document(file)
            text = " ".join([p.text for p in doc.paragraphs])

        else:
            text = file.read().decode('utf-8', errors='ignore')

    except Exception as e:
        print("Fayl xato:", e)

    return text


def calculate_plagiarism(new_text):
    """Bazadagi barcha ishlar bilan solishtirish"""
    # Bazadagi barcha amaliy ishlar va referat matnlarini olish
    existing_submissions = Submission.objects.exclude(practical_work="").values_list('practical_work', flat=True)
    
    if not existing_submissions:
        return 0
    
    all_texts = list(existing_submissions)
    all_texts.append(new_text) # Yangi matnni oxiriga qo'shamiz
    
    # TF-IDF orqali matnlarni vektorga o'tkazish
    vectorizer = TfidfVectorizer().fit_transform(all_texts)
    vectors = vectorizer.toarray()
    
    # Kosinus o'xshashlikni hisoblash (oxirgi matnni qolganlari bilan)
    cosine_matrix = cosine_similarity(vectors)
    # Oxirgi matnning boshqalari bilan o'xshashligi (o'zidan tashqari)
    similarities = cosine_matrix[-1][:-1] 
    
    if len(similarities) == 0: return 0
    return round(max(similarities) * 100, 2)


def edit_question(request, id):
    question = get_object_or_404(Question, id=id)

    if request.method == "POST":
        question.text = request.POST.get('text')
        question.level = request.POST.get('level')
        question.save()
        return redirect('task_list')

    return render(request, 'edit_question.html', {'question': question})

def delete_question(request, id):
    question = get_object_or_404(Question, id=id)
    question.delete()
    return redirect('task_list')

