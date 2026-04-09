import random
from openai import OpenAI
from django.conf import settings
from .models import Question
import json
# 🔑 OpenAI client (ixtiyoriy)
client = OpenAI(api_key=settings.OPENAI_API_KEY)




def check_plagiarism_ai(text):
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






































































