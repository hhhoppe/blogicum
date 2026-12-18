from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, UserEditForm
from .models import Category, Comment, Post


def filtered_select_posts(posts):
    return posts.select_related('author', 'category', 'location').annotate(
        comment_count=Count('comments')
    ).filter(is_published=True, pub_date__lte=now(),
             category__is_published=True).order_by('-pub_date', '-pk')


def index(request):
    posts = filtered_select_posts(Post.objects.all())
    page_obj = Paginator(posts, POSTS_BY_PAGE).get_page(request.GET.get('page'))
    return render(request, 'blog/index.html', {'page_obj': page_obj})


def post_detail(request, post_id):
    post = get_object_or_404(Post.objects.select_related(
        'author', 'category', 'location'), pk=post_id)
    if (not post.is_published or post.pub_date > now()
            or not post.category or not post.category.is_published):
        if request.user != post.author:
            raise Http404
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': post.comments.select_related('author').all(),
        'form': CommentForm(),
    })


def category_posts(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug,
                                 is_published=True)
    posts = filtered_select_posts(category.posts.all())
    page_obj = Paginator(posts, POSTS_BY_PAGE).get_page(request.GET.get('page'))
    return render(request, 'blog/category.html', {
        'post_list': posts, 'page_obj': page_obj, 'category': category})


def profile(request, username):
    profile_user = get_object_or_404(get_user_model(), username=username)
    posts = Post.objects.filter(author=profile_user).select_related(
        'author', 'category', 'location').annotate(comment_count=Count('comments'))
    if request.user != profile_user:
        posts = posts.filter(is_published=True, pub_date__lte=now(),
                             category__is_published=True)
    posts = posts.order_by('-pub_date', '-pk')
    page_obj = Paginator(posts, POSTS_BY_PAGE).get_page(request.GET.get('page'))
    return render(request, 'blog/profile.html',
                  {'profile': profile_user, 'page_obj': page_obj})


@login_required
def edit_profile(request):
    form = UserEditForm(request.POST or None, instance=request.user)
    if form.is_valid():
        form.save()
        return redirect('blog:profile', request.user.username)
    return render(request, 'blog/user.html', {'form': form})


@login_required
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post.pk)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post.pk)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', request.user.username)
    from django.forms import modelform_factory
    form = modelform_factory(Post, fields=())(instance=post)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    form = CommentForm(request.POST or None)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
    return redirect('blog:post_detail', post_id=post.pk)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'form': form, 'comment': comment})


@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
