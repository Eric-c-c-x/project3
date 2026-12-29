from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BlogPostForm, RegisterForm
from .models import BlogPost


def post_list(request):
    """Public home page: all posts, newest first."""
    posts = BlogPost.objects.select_related('author').all()
    return render(request, 'blogs/index.html', {'posts': posts})


def post_detail(request, pk):
    """Public detail page for one post."""
    post = get_object_or_404(BlogPost.objects.select_related('author'), pk=pk)
    return render(request, 'blogs/detail.html', {'post': post})


@login_required
def new_post(request):
    """Create a post and attach the logged-in user as its author."""
    if request.method == 'POST':
        form = BlogPostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            messages.success(request, '文章发布成功。')
            return redirect('blogs:post_detail', pk=post.pk)
    else:
        form = BlogPostForm()
    return render(
        request,
        'blogs/post_form.html',
        {'form': form, 'page_title': '发布新文章', 'submit_text': '发布文章'},
    )


@login_required
def edit_post(request, pk):
    """Edit a post, but only after proving the current user is its owner."""
    post = get_object_or_404(BlogPost, pk=pk)

    # Ownership is checked before any form data is validated or processed.
    if post.author != request.user:
        raise PermissionDenied('你只能编辑自己发布的文章。')

    if request.method == 'POST':
        form = BlogPostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, '文章修改已保存。')
            return redirect('blogs:post_detail', pk=post.pk)
    else:
        form = BlogPostForm(instance=post)
    return render(
        request,
        'blogs/post_form.html',
        {'form': form, 'page_title': '编辑文章', 'submit_text': '保存修改', 'post': post},
    )


def register(request):
    """Create a standard user account and sign it in immediately."""
    if request.user.is_authenticated:
        return redirect('blogs:post_list')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, '注册成功，欢迎加入。')
            return redirect('blogs:post_list')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})
