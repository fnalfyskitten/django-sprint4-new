from django.shortcuts import render, get_object_or_404, redirect
from blog.models import Post, Category, User, Comment
from django.contrib.auth.decorators import login_required
from .forms import PostCreateForm, ProfileEditForm, CommentForm
from django.contrib.auth.views import LoginView
from django.urls import reverse
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import CreateView
from django.views.generic import UpdateView, DeleteView
from django.db.models import Count
from django.utils import timezone
from django.http import Http404

POSTS_BY_PAGE = 10


def index(request):
    sorted_posts = (
        Post.objects.get_published()
        .order_by('-pub_date')[:POSTS_BY_PAGE]
        .annotate(comment_count=Count('comment'))
    )
    context = {
        'page_obj': sorted_posts
    }
    return render(request, 'blog/index.html', context)


def post_detail(request, pk):
    post = get_object_or_404(Post, pk=pk)

    is_public = (
        post.is_published
        and post.category.is_published
        and post.pub_date <= timezone.now()
    )

    if not is_public and request.user != post.author:
        raise Http404

    comments = post.comment_set.all()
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
        .order_by('-pub_date')[:POSTS_BY_PAGE]
    )
    context = {
        'category': category,
        'page_obj': posts
    }
    template_name = 'blog/category.html'
    return render(request, template_name, context)


@login_required
def create_post(request, pk=None):
    if pk is not None:
        instance = get_object_or_404(Post, pk=pk)
        if instance.author != request.user:
            return redirect('blog:post_detail', pk=pk)
    else:
        instance = None

    if request.method == 'POST':
        form = PostCreateForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            if pk is not None:
                return redirect('blog:post_detail', pk=post.pk)
            return redirect('blog:profile', username=request.user.username)
    else:
        form = PostCreateForm(instance=instance)

    return render(request, 'blog/create.html', {'form': form})


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)

    if request.user == profile_user:
        posts = (
            Post.objects.filter(author=profile_user)
            .select_related('author', 'category', 'location')
            .annotate(comment_count=Count('comment'))
            .order_by('-pub_date')
        )
    else:
        posts = (
            Post.objects.get_published()
            .filter(author=profile_user)
            .annotate(comment_count=Count('comment'))
            .order_by('-pub_date')
        )

    page_obj = posts[:POSTS_BY_PAGE]

    context = {
        'profile': profile_user,
        'page_obj': page_obj,
    }
    return render(request, 'blog/profile.html', context)


@login_required
def delete_post(request, pk):
    instance = get_object_or_404(Post, pk=pk)

    if instance.author != request.user:
        return redirect('blog:post_detail', pk=instance.pk)

    if request.method == 'POST':
        instance.delete()
        return redirect('blog:profile', username=request.user.username)

    return render(request, 'blog/create.html', {'post': instance})


@login_required
def edit_profile(request):
    user = request.user

    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            return redirect('blog:profile', username=user.username)
    else:
        form = ProfileEditForm(instance=user)

    return render(request, 'blog/profile_edit.html', {'form': form})


class CustomLoginView(LoginView):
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
        context['post'] = get_object_or_404(Post, pk=self.kwargs['pk'])
        return context

    def form_valid(self, form):
        post = get_object_or_404(Post, pk=self.kwargs['pk'])
        form.instance.post = post
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('blog:post_detail', kwargs={'pk': self.kwargs['pk']})


class CommentUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Comment
    form_class = CommentForm
    template_name = 'blog/comment.html'

    def get_object(self, queryset=None):
        return get_object_or_404(
            Comment,
            pk=self.kwargs['comment_id'],
            post_id=self.kwargs['pk'],
        )

    def test_func(self):
        return self.request.user == self.get_object().author

    def get_success_url(self):
        return reverse('blog:post_detail',
                       kwargs={'pk': self.kwargs['pk']})


class CommentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Comment
    template_name = 'blog/comment.html'

    def get_object(self, queryset=None):
        return get_object_or_404(
            Comment,
            pk=self.kwargs['comment_id'],
            post_id=self.kwargs['pk'],
        )

    def test_func(self):
        return self.request.user == self.get_object().author

    def get_success_url(self):
        return reverse('blog:post_detail',
                       kwargs={'pk': self.kwargs['pk']})


def get_publeshed(self):
    return (
        self.filter(
            is_published=True,
            category__is_published=True,
            pub_date__lte=timezone.now(),
        )
        .select_related('author', 'category', 'location')
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )
