import pytest
from django.contrib import admin
from django.urls import reverse
from django.utils import timezone
from pytest_django.asserts import assertContains

from blog.models import Category, Comment, Post


@pytest.fixture
def review_category(db):
    return Category.objects.create(
        title='Раздел для проверки', description='Описание',
        slug='review-section',
    )


@pytest.mark.django_db
def test_comments_available_in_admin(admin_client):
    assert admin.site.is_registered(Comment)
    response = admin_client.get(reverse('admin:blog_comment_changelist'))
    assert response.status_code == 200


@pytest.mark.django_db
def test_author_can_save_publish_and_hide_draft(
    user, user_client, client, review_category
):
    data = {
        'title': 'Проверка черновика',
        'text': 'Текст черновика',
        'category': review_category.pk,
        'pub_date': timezone.localtime().strftime('%Y-%m-%dT%H:%M'),
    }
    create_url = reverse('blog:create_post')
    assertContains(user_client.get(create_url), 'name="is_published"')
    response = user_client.post(create_url, data)
    assert response.status_code == 302
    post = Post.objects.get(title=data['title'])
    assert post.author == user
    assert post.is_published is False

    detail_url = reverse('blog:post_detail', args=[post.pk])
    profile_url = reverse('blog:profile', args=[user.username])
    edit_url = reverse('blog:edit_post', args=[post.pk])
    assertContains(user_client.get(profile_url), post.title)
    assertContains(user_client.get(detail_url), 'Пост не опубликован')
    assert client.get(detail_url).status_code == 404

    response = user_client.post(edit_url, {**data, 'is_published': 'on'})
    assert response.status_code == 302
    post.refresh_from_db()
    assert post.is_published is True
    assertContains(client.get(detail_url), post.title)

    response = user_client.post(edit_url, data)
    assert response.status_code == 302
    post.refresh_from_db()
    assert post.is_published is False
    assert client.get(detail_url).status_code == 404


@pytest.mark.django_db
def test_deleted_category_keeps_author_profile_and_post_available(
    user, user_client, client, review_category
):
    post = Post.objects.create(
        title='Запись без категории', text='Текст', author=user,
        pub_date=timezone.now(), category=review_category,
    )
    detail_url = reverse('blog:post_detail', args=[post.pk])
    profile_url = reverse('blog:profile', args=[user.username])
    category_url = reverse('blog:category_posts', args=[review_category.slug])
    for url in (detail_url, profile_url):
        assertContains(user_client.get(url), f'href="{category_url}"')

    review_category.delete()
    post.refresh_from_db()
    assert post.category_id is None

    for url in (detail_url, profile_url):
        response = user_client.get(url)
        assertContains(response, 'Без категории')
        assert 'категория снята' not in response.content.decode()
    assert client.get(detail_url).status_code == 404
