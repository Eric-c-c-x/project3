from datetime import datetime
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from blogs.models import BlogPost

User = get_user_model()

DEMO_PASSWORD = 'BlogDemo2026!'

POSTS = [
    {
        'title': '把日子过成一篇长文',
        'author': 'admin',
        'date': (2026, 12, 27, 20, 30),
        'text': (
            '我们总以为值得写下来的，必须是某件大事。其实更多时候，生活是由很小的瞬间组成的：'
            '清晨窗边的光、下班路上忽然闻到的桂花香、朋友随口说的一句话。\n\n'
            '写下来，不是为了把每一天都变成纪念日，而是为了在匆忙之中，替自己保留一个可以停一停的地方。'
            '文字会提醒我：那些看似平常的日子，其实一直都在发生。\n\n'
            '所以我愿意慢慢写。写得不完美也没关系，重要的是，今天我曾经认真地看过自己的生活。'
        ),
    },
    {
        'title': '读《人间草木》：把目光放低一点',
        'author': 'alice',
        'date': (2026, 12, 21, 18, 10),
        'text': (
            '汪曾祺写花草、写吃食、写旧人旧事，笔下很少有惊天动地的故事。可正是这些琐碎的东西，'
            '让人读着读着就安静下来。\n\n'
            '他好像一直在提醒读者：把目光放低一点。看看路边的树，看看碗里的菜，看看身边具体的人。'
            '生活的趣味，往往藏在这些不被注意的地方。\n\n'
            '读完以后，我也开始留意那些原本会匆匆略过的细节。原来不是生活缺少意思，而是我们走得太快。'
        ),
    },
    {
        'title': '在城市里寻找一条散步路线',
        'author': 'bob',
        'date': (2026, 12, 16, 21, 5),
        'text': (
            '周末没有安排的时候，我喜欢沿着一条没走过的路慢慢走。不设目的地，也不看导航，'
            '只凭直觉转弯。\n\n'
            '这样走常常会遇到一些有趣的东西：一家旧书店、一面爬满藤蔓的墙、一家只卖两种点心的铺子。'
            '它们不在任何攻略里，却组成了我对这座城市真正的记忆。\n\n'
            '散步的意义，也许就在于把“经过”变成“看见”。'
        ),
    },
    {
        'title': '为什么我开始每天写三百字',
        'author': 'alice',
        'date': (2026, 12, 11, 22, 40),
        'text': (
            '每天三百字，听起来并不难，难的是每天都愿意坐下来。最初我给自己定了很多主题，'
            '后来发现，最有效的办法就是写当天真实发生的事。\n\n'
            '三百字很短，不足以完成一篇文章，但它像一块小小的砖，让写作变成一种可以持续的习惯。'
            '有时写着写着，原本模糊的感受就变得清楚了。\n\n'
            '如果你也想开始，不妨把目标定小一点。先写三百字，剩下的交给时间。'
        ),
    },
    {
        'title': '给未来的自己留一封信',
        'author': 'admin',
        'date': (2026, 12, 5, 19, 15),
        'text': (
            '亲爱的未来的我：\n\n'
            '不知道你现在过得怎么样。写下这封信的时候，窗外正下着雨，我在想一些还没有答案的问题。\n\n'
            '希望你仍然保有好奇心，仍然愿意花时间做那些没有立即回报的事情。也希望你记得，'
            '很多当时觉得过不去的时刻，后来都会变成轻描淡写的一页。\n\n'
            '如果有一天你感到疲惫，就回来读读这封信。'
        ),
    },
]


class Command(BaseCommand):
    help = 'Create demo users, a superuser, and sample blog posts.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset-posts',
            action='store_true',
            help='Delete existing posts before inserting the demo posts.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        admin, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin.set_password(DEMO_PASSWORD)
            admin.save()
        elif not (admin.is_staff and admin.is_superuser):
            admin.is_staff = True
            admin.is_superuser = True
            admin.save(update_fields=['is_staff', 'is_superuser'])

        for username in ('alice', 'bob'):
            user, user_created = User.objects.get_or_create(username=username)
            if user_created:
                user.set_password(DEMO_PASSWORD)
                user.save()

        if options['reset_posts']:
            deleted, _ = BlogPost.objects.all().delete()
            self.stdout.write(f'已清空 {deleted} 条旧数据。')

        created_count = 0
        for item in POSTS:
            author = User.objects.get(username=item['author'])
            post, post_created = BlogPost.objects.get_or_create(
                title=item['title'],
                defaults={'text': item['text'], 'author': author},
            )
            if post_created:
                aware_date = datetime(
                    *item['date'], tzinfo=ZoneInfo('Asia/Shanghai')
                )
                BlogPost.objects.filter(pk=post.pk).update(date_added=aware_date)
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'演示数据已准备：superuser=admin，普通用户=alice/bob，'
                f'密码统一为 {DEMO_PASSWORD}；新增 {created_count} 篇文章。'
            )
        )
