from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    """Form used for both creating and editing a post."""

    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        labels = {'title': '文章标题', 'text': '文章正文'}
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'form-input',
                    'placeholder': '请输入文章标题',
                    'maxlength': 200,
                    'autofocus': True,
                }
            ),
            'text': forms.Textarea(
                attrs={
                    'class': 'form-input form-textarea',
                    'rows': 11,
                    'placeholder': '写下你的想法……',
                }
            ),
        }


class RegisterForm(UserCreationForm):
    """Registration form with Chinese labels and interface classes."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = '用户名'
        self.fields['username'].widget.attrs.update(
            {'class': 'form-input', 'placeholder': '请输入用户名', 'autofocus': True}
        )
        self.fields['password1'].label = '密码'
        self.fields['password1'].widget.attrs.update(
            {'class': 'form-input', 'placeholder': '请输入密码'}
        )
        self.fields['password2'].label = '确认密码'
        self.fields['password2'].widget.attrs.update(
            {'class': 'form-input', 'placeholder': '请再次输入密码'}
        )


class StyledAuthenticationForm(AuthenticationForm):
    """Login form styled to match the rest of the site."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = '用户名'
        self.fields['username'].widget.attrs.update(
            {'class': 'form-input', 'placeholder': '请输入用户名', 'autofocus': True}
        )
        self.fields['password'].label = '密码'
        self.fields['password'].widget.attrs.update(
            {'class': 'form-input', 'placeholder': '请输入密码'}
        )
