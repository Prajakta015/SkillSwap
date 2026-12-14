from django import forms
from .models import Connection, Message


class ConnectionRequestForm(forms.ModelForm):
    """Form to send a connection request."""

    class Meta:
        model = Connection
        fields = ('to_student',)
        widgets = {
            'to_student': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        self.from_student = kwargs.pop('from_student', None)
        super().__init__(*args, **kwargs)
        # Exclude self and already-connected students
        from django.contrib.auth import get_user_model
        from django.db.models import Q
        User = get_user_model()
        connected_ids = list(Connection.objects.filter(
            from_student=self.from_student
        ).values_list('to_student_id', flat=True))
        connected_ids.extend(list(Connection.objects.filter(
            to_student=self.from_student
        ).values_list('from_student_id', flat=True)))
        self.fields['to_student'].queryset = User.objects.filter(
            role='student'
        ).exclude(id=self.from_student.id).exclude(id__in=connected_ids)


class MessageForm(forms.ModelForm):
    """Form to send a message."""

    class Meta:
        model = Message
        fields = ('content',)
        widgets = {
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Type your message...'}),
        }