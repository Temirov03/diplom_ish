from django.urls import path
from . import views
from django.contrib.auth.views import LogoutView



urlpatterns = [
    # Asosiy sahifalar
    path('home/', views.admin_dashboard, name='home'), # Admin uchun bosh sahifa
    
    # Login va Logout (Xatolik tuzatilgan variant)
    path('', views.user_login, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('my-students/', views.my_students, name='my_students'),
    
    # --- O'QITUVCHI UCHUN (Baholash tizimi) ---
    # Talabalar ro'yxatini ko'rish (Siz so'ragan HTML sahifa)
    path('students-grading/', views.students_list, name='student_list'),
    path('teachers-list/', views.teachers_list, name='teachers_list'),
    # Ballarni bazaga saqlash (Forma yuboriladigan manzil)
    path('save-grades/', views.save_grades, name='save_grades'),
    # Vazifa yaratish
    path('create-task/', views.create_task, name='create_task'),
    
    # --- DASHBOARDLAR ---
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('teacher-dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('student-dashboard/', views.student_dashboard, name='student_dashboard'),
    
    # --- TALABA UCHUN ---
    # Vazifa topshirish sahifasi
    path('submit-task/<int:task_id>/', views.submit_task, name='submit_task'),
    path('view-submission/<int:student_id>/', views.view_student_submission, name='view_student_submission'),
    path('check-plagiarism/<int:pk>/', views.check_plagiarism, name='check_plagiarism'),
    path('final-exam/<int:submission_id>/', views.final_exam, name='final_exam'),
    path('create-question/<int:task_id>/', views.create_question, name='create_question'),
    path('questions/', views.question_list, name='question_list'),
    path('task/<int:task_id>/questions/', views.task_questions, name='task_questions'),
    path('tasklist/', views.task_list, name='task_list'),
    path('question/<int:id>/edit/', views.edit_question, name='edit_question'),
    path('question/<int:id>/delete/', views.delete_question, name='delete_question'),
    path('generate-final/', views.generate_final_questions, name='generate_final_questions'),
    path('final-entry/', views.final_exam_entry, name='final_exam_entry'),
    path('edit-task/<int:id>/', views.edit_task, name='edit_task'),
    path('delete-task/<int:id>/', views.delete_task, name='delete_task'),
    path('final-exam/<int:submission_id>/', views.final_exam, name='final_exam'),

    # 📂 TEST FILE UPLOAD
    path('upload-test/', views.upload_test_file, name='upload_test'),

    
    # --- ADMIN FUNKSIYALARI ---
    path('add-teacher/', views.add_teacher, name='add_teacher'),
    path('add-student/', views.add_student, name='add_student'),
    path('assign-students/', views.assign_students, name='assign_students'),
]

