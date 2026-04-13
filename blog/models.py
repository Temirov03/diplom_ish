from django.db import models
from django.contrib.auth.models import AbstractUser

# 1. Foydalanuvchi modeli (Admin, Teacher, Student rollari bilan)
class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('teacher', 'O\'qituvchi'),
        ('student', 'Talaba'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    phone = models.CharField(max_length=15, blank=True, null=True)
    teacher = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, 
                               limit_choices_to={'role': 'teacher'}, related_name='students')
    
    midterm_grade = models.IntegerField(null=True, blank=True) 
    midterm_score = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return f"{self.username} ({self.role})"

# 2. Vazifa modeli (O'qituvchi tomonidan yaratiladi)
class Task(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': 'teacher'})
    title = models.CharField(max_length=255)
    description = models.TextField()
    deadline = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

# 3. Topshiriq (Submission) modeli - Asosiy mantiq shu yerda
class Submission(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE)
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    
    referat_file = models.FileField(upload_to='referats/', null=True, blank=True)
    file = models.FileField(upload_to='submissions/', null=True, blank=True) 
    practical_work = models.TextField()

    submitted_at = models.DateTimeField(auto_now_add=True)
    ai_comment = models.TextField(blank=True, null=True)
    is_checked = models.BooleanField(default=False)
    original_percent = models.FloatField(default=0)

    # 🔥 SHU YERGA QO‘SHASIZ
    plagiarism_percentage = models.FloatField(default=0)
    minor_changes_percent = models.FloatField(default=0)
    identical_percent = models.FloatField(default=0)
    is_checked = models.BooleanField(default=False)
    midterm_score = models.IntegerField(default=0)  # oraliq
    final_questions = models.TextField(blank=True, null=True)  # AI savollar
    final_answer = models.JSONField(null=True, blank=True)
    final_score = models.IntegerField(null=True, blank=True)
    final_total = models.IntegerField(null=True, blank=True)
    final_deadline = models.DateTimeField(null=True, blank=True)
    final_started = models.BooleanField(default=False)
    final_submitted = models.BooleanField(default=False)
    is_final_submitted = models.BooleanField(default=False)



class TestFile(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.FileField(upload_to='tests/')
    level = models.IntegerField(choices=[(3, '3 ball'), (4, '4 ball'), (5, '5 ball')], default=3)
    created_at = models.DateTimeField(auto_now_add=True)

# models.py

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    message = models.TextField()
    link = models.CharField(max_length=255, null=True, blank=True)

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


# 4. AI tomonidan generatsiya qilingan savollar
class AIQuestion(models.Model):
    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name='ai_questions')
    questions_json = models.JSONField() # Savollarni ro'yxat ko'rinishida saqlash uchun
    grade_level = models.IntegerField() # Savollar qaysi bahoga moslab berilgan (3, 4 yoki 5)
    created_at = models.DateTimeField(auto_now_add=True)


class Question(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE)
    text = models.TextField()
    level = models.IntegerField(choices=[(3, '3 ball'), (4, '4 ball'), (5, '5 ball')])

    def __str__(self):
        return self.text
