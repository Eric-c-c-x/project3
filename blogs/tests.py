from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BlogPost

User = get_user_model()

PASSWORD = 'TestPass2026!'


class BlogPostModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('writer', password=PASSWORD)
        cls.post = BlogPost.objects.create(
            title='第一篇', text='正文内容', author=cls.user
        )

    def test_str_returns_title(self):
        self.assertEqual(str(self.post), '第一篇')

    def test_get_absolute_url(self):
        self.assertEqual(
            self.post.get_absolute_url(),
            reverse('blogs:post_detail', args=[self.post.pk]),
        )

    def test_date_added_is_set_automatically(self):
        self.assertIsNotNone(self.post.date_added)


class PublicBlogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user('alice', password=PASSWORD)
        cls.older = BlogPost.objects.create(
            title='较早的文章', text='较早已发布', author=cls.author
        )
        cls.newer = BlogPost.objects.create(
            title='较新的文章', text='较新已发布', author=cls.author
        )
        BlogPost.objects.filter(pk=cls.older.pk).update(
            date_added=timezone.now() - timedelta(days=2)
        )
        BlogPost.objects.filter(pk=cls.newer.pk).update(
            date_added=timezone.now() - timedelta(hours=1)
        )

    def test_home_lists_posts_newest_first(self):
        response = self.client.get(reverse('blogs:post_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '较新的文章')
        self.assertContains(response, '较早的文章')
        self.assertEqual(
            list(response.context['posts']), [self.newer, self.older]
        )

    def test_post_detail_is_public(self):
        response = self.client.get(
            reverse('blogs:post_detail', args=[self.newer.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '较新的文章')
        self.assertContains(response, 'alice')

    def test_anonymous_new_post_redirects_to_login(self):
        response = self.client.get(reverse('blogs:new_post'))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('blogs:new_post')}",
        )

    def test_anonymous_edit_post_redirects_to_login(self):
        url = reverse('blogs:edit_post', args=[self.newer.pk])
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('login')}?next={url}")

    def test_anonymous_cannot_create_post(self):
        response = self.client.post(
            reverse('blogs:new_post'),
            {'title': '不该创建', 'text': '匿名用户提交'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(BlogPost.objects.filter(title='不该创建').exists())


class AuthenticatedBlogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user('alice', password=PASSWORD)
        cls.other = User.objects.create_user('bob', password=PASSWORD)
        cls.post = BlogPost.objects.create(
            title='原文标题', text='原文正文', author=cls.author
        )

    def setUp(self):
        self.client.login(username='alice', password=PASSWORD)

    def test_new_post_form_uses_model_fields(self):
        response = self.client.get(reverse('blogs:new_post'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="title"')
        self.assertContains(response, 'name="text"')

    def test_creating_post_assigns_logged_in_user(self):
        response = self.client.post(
            reverse('blogs:new_post'),
            {'title': '新文章', 'text': '这是新文章正文'},
        )
        new_post = BlogPost.objects.get(title='新文章')
        self.assertRedirects(
            response, reverse('blogs:post_detail', args=[new_post.pk])
        )
        self.assertEqual(new_post.author, self.author)

    def test_invalid_post_is_not_created(self):
        response = self.client.post(
            reverse('blogs:new_post'),
            {'title': '', 'text': ''},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(BlogPost.objects.count(), 1)
        self.assertFalse(response.context['form'].is_valid())

    def test_owner_can_open_edit_form_with_existing_data(self):
        response = self.client.get(
            reverse('blogs:edit_post', args=[self.post.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form'].initial['title'], '原文标题')
        self.assertEqual(response.context['form'].initial['text'], '原文正文')

    def test_owner_can_edit_own_post(self):
        response = self.client.post(
            reverse('blogs:edit_post', args=[self.post.pk]),
            {'title': '修改后的标题', 'text': '修改后的正文'},
        )
        self.assertRedirects(
            response, reverse('blogs:post_detail', args=[self.post.pk])
        )
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '修改后的标题')
        self.assertEqual(self.post.text, '修改后的正文')
        self.assertEqual(self.post.author, self.author)

    def test_other_user_cannot_open_edit_form(self):
        self.client.logout()
        self.client.login(username='bob', password=PASSWORD)
        response = self.client.get(
            reverse('blogs:edit_post', args=[self.post.pk])
        )
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, '不属于你', status_code=403)

    def test_other_user_cannot_edit_even_with_valid_form_data(self):
        self.client.logout()
        self.client.login(username='bob', password=PASSWORD)
        response = self.client.post(
            reverse('blogs:edit_post', args=[self.post.pk]),
            {'title': '越权修改', 'text': '这条数据不应该写入数据库'},
        )
        self.assertEqual(response.status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '原文标题')
        self.assertEqual(self.post.text, '原文正文')

    def test_missing_post_returns_404(self):
        response = self.client.get(
            reverse('blogs:edit_post', args=[99999])
        )
        self.assertEqual(response.status_code, 404)


class AccountFlowTests(TestCase):
    def test_registration_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'new_writer',
                'password1': 'CobaltRiver!9284',
                'password2': 'CobaltRiver!9284',
            },
        )
        self.assertRedirects(response, reverse('blogs:post_list'))
        self.assertTrue(User.objects.filter(username='new_writer').exists())
        self.assertIn('_auth_user_id', self.client.session)

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'new_writer',
                'password1': 'CobaltRiver!9284',
                'password2': 'DifferentPass!9284',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='new_writer').exists())

    def test_login_and_logout(self):
        User.objects.create_user('alice', password=PASSWORD)
        response = self.client.post(
            reverse('login'),
            {'username': 'alice', 'password': PASSWORD},
        )
        self.assertRedirects(response, reverse('blogs:post_list'))

        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('blogs:post_list'))
        self.assertNotIn('_auth_user_id', self.client.session)


class AdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            'admin', 'admin@example.com', PASSWORD
        )
        cls.normal_user = User.objects.create_user('alice', password=PASSWORD)
        cls.post = BlogPost.objects.create(
            title='后台可见文章', text='正文', author=cls.normal_user
        )

    def test_superuser_can_open_admin_and_post_changelist(self):
        self.client.login(username='admin', password=PASSWORD)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 200)
        response = self.client.get('/admin/blogs/blogpost/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '后台可见文章')

    def test_normal_user_cannot_enter_admin(self):
        self.client.login(username='alice', password=PASSWORD)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 302)
