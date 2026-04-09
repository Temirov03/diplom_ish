from .models import Task

def global_tasks(request):
    if request.user.is_authenticated and request.user.role == 'teacher':
        tasks = Task.objects.all()  # yoki filter(teacher=request.user)
    else:
        tasks = []

    return {'tasks': tasks}