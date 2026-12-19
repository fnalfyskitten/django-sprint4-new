from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, UpdateView

from blog.constants import POSTS_BY_PAGE
from blog.forms import CommentForm, PostCreateForm, ProfileEditForm
from blog.models import Category, Comment, Post, User


def paginate(request, queryset, per_page=POSTS_BY_PAGE):
    """Возвращает объект страницы для переданного queryset."""
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get('page')
    return paginator.get_page(page_number)


def index(request):
    sorted_posts = (
        Post.objects.get_published()
        .count_comments()
        .sort_data()
    )
    page_obj = paginate(request, sorted_posts)
    context = {
        'page_obj': page_obj
    }
    return render(request, 'blog/index.html', context)


def post_detail(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    is_public = (
        post.is_published
        and post.category.is_published
        and post.pub_date <= timezone.now()
    )

    if not is_public and request.user != post.author:
        raise Http404

    comments = post.comments.all()
    context = {
        'post': post,
        'form': CommentForm(),
        'comments': comments,
    }
    return render(request, 'blog/detail.html', context)


def category_posts(request, slug):
    category = get_object_or_404(Category, slug=slug, is_published=True)
    posts = (
        Post.objects.get_published()
        .filter(category=category)
        .count_comments()
        .sort_data()
    )
    page_obj = paginate(request, posts)
    context = {
        'category': category,
        'page_obj': page_obj
    }
    template_name = 'blog/category.html'
    return render(request, template_name, context)


@login_required
def create_post(request, post_id=None):
    if post_id is not None:
        instance = get_object_or_404(Post, pk=post_id)
        if instance.author != request.user:
            return redirect('blog:post_detail', post_id=post_id)
    else:
        instance = None

    form = PostCreateForm(
        request.POST or None,
        request.FILES or None,
        instance=instance
    )
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        if post_id is not None:
            return redirect('blog:post_detail', post_id=post.pk)
        return redirect('blog:profile', username=request.user.username)

    return render(request, 'blog/create.html', {'form': form})


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)

    if request.user == profile_user:
        posts = (
            profile_user.posts.all()
            .select_related('author', 'category', 'location')
            .count_comments()
            .sort_data()
        )
    else:
        posts = (
            Post.objects.get_published()
            .filter(author=profile_user)
            .count_comments()
            .sort_data()
        )

    page_obj = paginate(request, posts)

    context = {
        'profile': profile_user,
        'page_obj': page_obj,
    }
    return render(request, 'blog/profile.html', context)


@login_required
def delete_post(request, post_id):
    instance = get_object_or_404(Post, pk=post_id)

    if instance.author != request.user:
        return redirect('blog:post_detail', post_id=instance.pk)

    if request.method == 'POST':
        instance.delete()
        return redirect('blog:profile', username=request.user.username)

    return render(
        request, 'blog/create.html',
        {'form': PostCreateForm(instance=instance)}
    )


@login_required
def edit_profile(request):
    user = request.user
    form = ProfileEditForm(request.POST or None, instance=user)
    if form.is_valid():
        form.save()
        return redirect('blog:profile', username=user.username)

    return render(request, 'blog/profile_edit.html', {'form': form})


class CommentMixin(LoginRequiredMixin, UserPassesTestMixin):
    model = Comment
    template_name = 'blog/comment.html'

    def get_object(self, queryset=None):
        return get_object_or_404(
            Comment,
            pk=self.kwargs['comment_id'],
            post_id=self.kwargs['post_id'],
        )

    def test_func(self):
        return self.request.user == self.get_object().author

    def get_success_url(self):
        return reverse(
            'blog:post_detail',
            kwargs={'post_id': self.kwargs['post_id']}
        )


class UserLoginView(LoginView):
    template_name = 'registration/login.html'

    def get_success_url(self):
        url = self.get_redirect_url()
        if url:
            return url
        return reverse('blog:profile', kwargs={
            'username': self.request.user.username})


class CommentCreateView(LoginRequiredMixin, CreateView):
    model = Comment
    form_class = CommentForm
    template_name = 'blog/detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['post'] = get_object_or_404(Post, pk=self.kwargs['post_id'])
        return context

    def form_valid(self, form):
        post = get_object_or_404(Post, pk=self.kwargs['post_id'])
        form.instance.post = post
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            'blog:post_detail',
            kwargs={'post_id': self.kwargs['post_id']}
        )


class CommentUpdateView(CommentMixin, UpdateView):
    form_class = CommentForm


class CommentDeleteView(CommentMixin, DeleteView):
    pass
