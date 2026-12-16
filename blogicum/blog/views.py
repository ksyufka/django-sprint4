from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from core.constants import POSTS_BY_PAGE

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Post


def public_posts():
    return Q(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True,
    )


def post_queryset():
    return Post.objects.select_related('author', 'category', 'location')


def visible_post(request, post_id):
    visibility = public_posts()
    if request.user.is_authenticated:
        visibility |= Q(author=request.user)
    return get_object_or_404(post_queryset().filter(visibility), pk=post_id)


def paginated_posts(request, posts):
    posts = posts.annotate(comment_count=Count('comments')).order_by(
        '-pub_date', '-pk'
    )
    paginator = Paginator(posts, POSTS_BY_PAGE)
    return paginator.get_page(request.GET.get('page'))


def index(request):
    posts = post_queryset().filter(public_posts())
    return render(request, 'blog/index.html', {
        'page_obj': paginated_posts(request, posts),
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )
    posts = post_queryset().filter(public_posts(), category=category)
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': paginated_posts(request, posts),
    })


def profile(request, username):
    owner = get_object_or_404(get_user_model(), username=username)
    posts = post_queryset().filter(author=owner)
    if request.user != owner:
        posts = posts.filter(public_posts())
    return render(request, 'blog/profile.html', {
        'profile': owner,
        'page_obj': paginated_posts(request, posts),
    })


@login_required
@require_http_methods(['GET', 'POST', 'HEAD'])
def edit_profile(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            owner = form.save()
            return redirect('blog:profile', username=owner.username)
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'blog/user.html', {'form': form})


def render_post(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': post.comments.select_related('author').all(),
        'form': form,
    })


def post_detail(request, post_id):
    return render_post(request, visible_post(request, post_id), CommentForm())


def post_form(request, post=None):
    if request.method == 'POST':
        return PostForm(request.POST, request.FILES, instance=post)
    return PostForm(instance=post)


@login_required
@require_http_methods(['GET', 'POST', 'HEAD'])
def create_post(request):
    form = post_form(request)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST', 'HEAD'])
def edit_post(request, post_id):
    post = visible_post(request, post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)
    form = post_form(request, post)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST', 'HEAD'])
def delete_post(request, post_id):
    post = visible_post(request, post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {
        'form': PostForm(instance=post),
    })


@login_required
@require_http_methods(['GET', 'POST', 'HEAD'])
def add_comment(request, post_id):
    post = visible_post(request, post_id)
    if request.method != 'POST':
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render_post(request, post, form)


@login_required
@require_http_methods(['GET', 'POST', 'HEAD'])
def edit_comment(request, post_id, comment_id):
    post = visible_post(request, post_id)
    comment = get_object_or_404(post.comments, pk=comment_id)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        form = CommentForm(request.POST, instance=comment)
        if form.is_valid():
            form.save()
            return redirect('blog:post_detail', post_id=post_id)
    else:
        form = CommentForm(instance=comment)
    return render(request, 'blog/comment.html', {
        'form': form,
        'comment': comment,
    })


@login_required
@require_http_methods(['GET', 'POST', 'HEAD'])
def delete_comment(request, post_id, comment_id):
    post = visible_post(request, post_id)
    comment = get_object_or_404(post.comments, pk=comment_id)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
