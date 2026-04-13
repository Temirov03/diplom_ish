import random
from django.conf import settings
from .models import Question, Submission, TestFile
import json
try:
    from docx import Document
except ImportError:
    Document = None
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

# 🔑 OpenAI client (ixtiyoriy)
client = OpenAI(api_key=getattr(settings, "OPENAI_API_KEY", None)) if OpenAI else None



def get_test_for_student(student):
    # 1) Avval userdagi oraliq bahoni olamiz
    level = student.midterm_score

    # 2) Userda bo'lmasa, graded submissiondan olamiz
    if level not in [3, 4, 5]:
        submission = Submission.objects.filter(
            student=student,
            midterm_score__in=[3, 4, 5]
        ).order_by('-id').first()
        level = submission.midterm_score if submission else None

    if level not in [3, 4, 5]:
        return []

    print("STUDENT LEVEL:", level)

    teacher = student.teacher
    if not teacher:
        return []

    # Faqat o'qituvchi yuklagan va student leveliga mos fayl
    test_file = TestFile.objects.filter(
        teacher=teacher,
        level=level
    ).order_by('-created_at', '-id').first()

    if not test_file:
        return []

    all_questions = parse_test_file(test_file.file.path)

    print("ALL:", all_questions)

    return random.sample(all_questions, min(5, len(all_questions)))



def check_plagiarism_ai(text):
    if client is None:
        return {
            "plagiarism": 0,
            "modified": 0,
            "identical": 0,
            "original": 100,
            "comment": "OpenAI kutubxonasi o'rnatilmagan"
        }

    try:
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {
                    "role": "system",
                    "content": """
Sen plagiarizm tekshiruvchi tizimsan.

Har doim faqat shu formatda JSON qaytar:

{
  "plagiarism": number (0-100),
  "modified": number (0-100),
  "identical": number (0-100),
  "original": number (0-100),
  "comment": "izoh"
}

Hech qachon boolean (true/false) qaytarmagin!
Faqat foiz qaytar!
"""
                },
                {
                    "role": "user",
                    "content": text
                }
            ]
        )

        content = response.choices[0].message.content

        print("AI RESPONSE:", content)

        content = content.replace("```json", "").replace("```", "").strip()

        data = json.loads(content)

        # 🔥 fallback (agar yana noto‘g‘ri bo‘lsa)
        if isinstance(data.get("plagiarism"), bool):
            return {    
                "plagiarism": 0,
                "modified": 0,
                "identical": 0,
                "original": 100,
                "comment": "Aniq foiz topilmadi"
            }

        return data

    except Exception as e:
        print("AI ERROR:", e)
        return {
            "plagiarism": 0,
            "modified": 0,
            "identical": 0,
            "original": 100,
            "comment": "Xatolik yuz berdi"
        }


def get_questions_by_level(student):
    submission = Submission.objects.filter(student=student).last()

    level = submission.midterm_score or 3

    test_file = TestFile.objects.filter(
        teacher=student.teacher,
        level=level
    ).last()

    if not test_file:
        return ["Savollar topilmadi"]

    file_path = test_file.file.path

    questions = []

    # TXT fayl bo‘lsa
    if file_path.endswith(".txt"):
        with open(file_path, 'r', encoding='utf-8') as f:
            questions = f.readlines()

    # DOCX bo‘lsa
    elif file_path.endswith(".docx"):
        if Document:
            doc = Document(file_path)
            questions = [p.text for p in doc.paragraphs if p.text]

    # 🔥 random savollar
    return random.sample(questions, min(5, len(questions)))



def parse_test_file(file_path):
    questions = []

    content = ""

    # 🔥 DOCX bo‘lsa
    if file_path.endswith(".docx"):
        if not Document:
            return []
        doc = Document(file_path)
        content = "\n".join([p.text for p in doc.paragraphs])

    # 🔥 TXT bo‘lsa
    else:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except:
            with open(file_path, 'r', encoding='latin-1') as f:
                content = f.read()

    print("CONTENT:", content)  # 🔥 DEBUG

    blocks = content.split("\n\n")

    for block in blocks:
        lines = block.strip().split("\n")

        data = {
            "question": "",
            "A": "",
            "B": "",
            "C": "",
            "D": "",
            "answer": ""
        }

        for line in lines:
            line = line.strip()

            if line.startswith("Savol:"):
                data["question"] = line.replace("Savol:", "").strip()

            elif line.startswith("A)"):
                data["A"] = line[2:].strip()

            elif line.startswith("B)"):
                data["B"] = line[2:].strip()

            elif line.startswith("C)"):
                data["C"] = line[2:].strip()

            elif line.startswith("D)"):
                data["D"] = line[2:].strip()

            elif line.upper().startswith("ANSWER:"):
                data["answer"] = line.split(":", 1)[1].strip().upper()

        if (
            data["question"]
            and data["A"]
            and data["B"]
            and data["C"]
            and data["D"]
            and data["answer"] in {"A", "B", "C", "D"}
        ):
            questions.append(data)

    print("PARSED QUESTIONS:", questions)  # 🔥 DEBUG

    return questions


# =========================================
# 🎯 BALL → DARAJA
# =========================================
def get_level(score):
    try:
        score = int(score)
    except:
        score = 3

    if score == 5:
        return "qiyin"
    elif score == 4:
        return "o‘rtacha"
    else:
        return "oson"


# =========================================
# 🔥 FALLBACK (AI va DB ishlamasa)
# =========================================


# =========================================
# 🤖 ASOSIY FUNKSIYA
# =========================================


def generate_questions(score):

    questions = []

    topics = Question.objects.values_list('task', flat=True).distinct()

    for task_id in topics:
        q = Question.objects.filter(
            task_id=task_id,
            level=score
        ).first()

        if q:
            questions.append(q.text)

    return questions






































































