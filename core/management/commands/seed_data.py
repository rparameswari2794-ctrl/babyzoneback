# core/management/commands/seed_data.py
from django.core.management.base import BaseCommand
from core.models import ParentingClass, Workshop
from datetime import datetime, date
from django.utils import timezone

class Command(BaseCommand):
    help = 'Seeds classes and workshops for frontend IDs'

    def handle(self, *args, **options):
        # Create classes
        classes = [
            {"id": 1, "title": "Parenting techniques", "class_type": "parenting_techniques", "description": "Learn effective parenting techniques", "instructor": "Dr. Smith", "schedule_date": datetime(2025, 8, 30, 10, 0), "duration": 120, "max_participants": 20, "price": 0},
            {"id": 2, "title": "Parenting techniques", "class_type": "parenting_techniques", "description": "Advanced parenting techniques", "instructor": "Dr. Jones", "schedule_date": datetime(2025, 9, 2, 10, 0), "duration": 720, "max_participants": 20, "price": 0},
            {"id": 3, "title": "Child Development", "class_type": "child_development", "description": "Understanding child milestones", "instructor": "Dr. Brown", "schedule_date": datetime(2025, 8, 28, 10, 0), "duration": 120, "max_participants": 20, "price": 0},
            {"id": 4, "title": "Discipline", "class_type": "discipline", "description": "Positive discipline methods", "instructor": "Dr. White", "schedule_date": datetime(2025, 8, 29, 10, 0), "duration": 120, "max_participants": 20, "price": 0},
        ]
        for data in classes:
            obj, created = ParentingClass.objects.update_or_create(id=data.pop("id"), defaults=data)
            self.stdout.write(f'{"Created" if created else "Updated"} class: {obj.title} (ID {obj.id})')

        # Create workshops
        workshops = [
            {"id": 101, "title": "Child care", "doctor": "James doe", "designation": "Senior Doctor", "date": date(2025, 8, 28), "time": "10.00 Am - 1.00Pm", "max_participants": 30},
            {"id": 102, "title": "First step with baby", "doctor": "Lilly Mary", "designation": "Senior Doctor", "date": date(2025, 8, 28), "time": "10.00 Am - 1.00Pm", "max_participants": 30},
            {"id": 103, "title": "The Art of Baby Handling", "doctor": "Stella Robert", "designation": "Senior Doctor", "date": date(2025, 8, 28), "time": "10.00 Am - 1.00Pm", "max_participants": 30},
        ]
        for data in workshops:
            obj, created = Workshop.objects.update_or_create(id=data.pop("id"), defaults=data)
            self.stdout.write(f'{"Created" if created else "Updated"} workshop: {obj.title} (ID {obj.id})')