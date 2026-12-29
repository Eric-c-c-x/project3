# Blog

深圳大学《Python 程序设计》课程小项目，对应题目 **19-1 Blog** 与 **19-5 Protected Blog**。

项目使用 Django 实现一个多用户博客：任何人都可以浏览文章，注册用户可以发布文章，但只有文章作者本人可以编辑自己的文章。

代码仓库：<https://github.com/Eric-c-c-x/project3>

## 功能概览

- 首页展示全部文章，按 `date_added` 从新到旧排列
- 文章详情页对游客公开
- 用户注册、登录、退出
- 登录用户可以发布新文章，作者字段由服务端写入当前登录用户
- 登录用户可以编辑自己的文章；进入编辑页和提交表单前都会校验作者身份
- 非作者访问编辑页返回 `403`，且不会修改数据库
- Django Admin 后台管理文章，支持按作者、日期筛选和搜索
- 演示数据命令 `seed_demo`，可重复执行

### 权限设计

| 操作 | 游客 | 已登录的非作者 | 作者本人 |
| --- | --- | --- | --- |
| 浏览首页、详情 | 允许 | 允许 | 允许 |
| 新增文章 | 跳转登录页 | 允许 | 允许 |
| 编辑文章（GET） | 跳转登录页 | 403 | 允许 |
| 编辑文章（POST） | 跳转登录页 | 403，数据不变 | 允许并保存 |
| 进入 Admin | 跳转登录页 | 无权限 | 管理员允许 |

## 技术栈

- Python 3.12
- Django 5.2.20
- SQLite（Django 默认数据库）
- Django Template + 原生 CSS

完整依赖见 [`requirements.txt`](requirements.txt)。

## 项目结构

```text
Blog/
├─ Blog/                         # 项目配置
│  ├─ settings.py               # 应用、模板、时区、登录跳转等设置
│  ├─ urls.py                   # 登录、退出、注册、Admin、应用路由
│  ├─ asgi.py
│  └─ wsgi.py
├─ blogs/                        # 博客应用
│  ├─ models.py                 # BlogPost 模型
│  ├─ forms.py                  # 文章表单、登录表单、注册表单
│  ├─ views.py                  # 首页、详情、新增、编辑、注册视图
│  ├─ urls.py                   # blogs 应用路由
│  ├─ admin.py                  # Admin 注册与列表配置
│  ├─ tests.py                  # 21 个自动化测试
│  ├─ migrations/0001_initial.py
│  ├─ management/commands/seed_demo.py
│  └─ static/blogs/style.css
├─ templates/
│  ├─ blogs/                    # 首页、详情、文章表单
│  ├─ registration/             # 登录、注册
│  ├─ 403.html
│  └─ 404.html
├─ docs/
│  └─ test_results.txt          # 测试运行记录
├─ db.sqlite3                   # 已迁移并填充演示数据的数据库
├─ manage.py
├─ requirements.txt
└─ README.md
```

## 数据模型

```python
class BlogPost(models.Model):
    title = models.CharField(max_length=200)
    text = models.TextField()
    date_added = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blog_posts',
    )
```

`title`、`text`、`date_added` 为题目 19-1 要求的字段；`author` 为 19-5 增加的用户外键，用来判断文章归属。模型默认按 `-date_added, -id` 排序，因此首页直接读取即为最新文章在前。

## 快速运行

### 1. 安装依赖

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. 初始化数据库

仓库自带已经初始化好的 `db.sqlite3`，可以直接启动。如果要从头复现：

```powershell
python manage.py migrate
python manage.py seed_demo
```

也可以单独创建超级管理员：

```powershell
python manage.py createsuperuser
```

如需重新灌入五篇示例文章：

```powershell
python manage.py seed_demo --reset-posts
```

### 3. 启动

```powershell
python manage.py runserver
```

浏览器打开 <http://127.0.0.1:8000/>。

## 演示账号与数据

| 用户名 | 密码 | 角色 |
| --- | --- | --- |
| `admin` | `BlogDemo2026!` | 超级管理员 |
| `alice` | `BlogDemo2026!` | 普通注册用户 |
| `bob` | `BlogDemo2026!` | 普通注册用户 |

> 以上账号仅用于课程演示，请勿在公网部署时保留默认密码。

`seed_demo` 会创建 3 个用户和 5 篇示例文章。文章正文由命令内置，不需要额外下载数据集；发布时间固定为 2026-12-05 至 2026-12-27，便于验证首页倒序排序。数据保存在 SQLite 文件 `db.sqlite3` 中，可删除该文件后按上面的步骤重新生成。

## 主要路由

| 方法 | 路径 | 名称 | 说明 |
| --- | --- | --- | --- |
| GET | `/` | `blogs:post_list` | 文章列表，公开 |
| GET | `/post/<id>/` | `blogs:post_detail` | 文章详情，公开 |
| GET/POST | `/post/new/` | `blogs:new_post` | 发布文章，需登录 |
| GET/POST | `/post/<id>/edit/` | `blogs:edit_post` | 编辑文章，仅作者 |
| GET/POST | `/accounts/login/` | `login` | 登录 |
| POST | `/accounts/logout/` | `logout` | 退出 |
| GET/POST | `/accounts/register/` | `register` | 注册 |
| GET | `/admin/` | — | Django Admin |

## 核心实现说明

### 发布文章

`new_post` 使用 `BlogPostForm` 校验标题和正文，先 `commit=False`，再由视图把 `request.user` 写入 `author`，因此作者不能通过伪造表单字段改变。

### 编辑文章与越权保护

`edit_post` 首先执行 `@login_required`，然后根据主键取得文章。在读取或处理 POST 表单之前即比较：

```python
if post.author != request.user:
    raise PermissionDenied('你只能编辑自己发布的文章。')
```

只有通过这一关，才会执行 `BlogPostForm(request.POST, instance=post)`。模板中“编辑文章”按钮的显隐只是交互优化，真正的权限边界在视图/数据库访问层。

### 登录与安全

- 使用 Django 内置认证系统与密码哈希
- 注册使用 `UserCreationForm`，自动带密码强度校验
- 所有写操作均使用 POST + CSRF Token
- 退出使用 POST 请求，符合 Django 5 的 `LogoutView` 行为
- 模板默认自动转义，避免直接拼接用户输入到 HTML

## 测试与验证

运行：

```powershell
python manage.py test -v 2
```

当前结果：**21 个测试全部通过**，完整输出见 [`docs/test_results.txt`](docs/test_results.txt)。

测试覆盖：

- 模型字符串、详情 URL、自动发布时间
- 首页倒序、详情对游客公开
- 游客访问新增/编辑时跳转登录
- 登录用户创建文章且作者正确写入
- 非法表单不写入数据库
- 作者可以打开并保存自己的文章
- 非作者 GET 返回 403
- 非作者携带合法表单 POST 仍返回 403，且原文章不变
- 注册、重复密码校验、登录、退出
- 超级管理员进入 Admin，普通用户被拒绝

## 已知边界与改进方向

- 当前未实现分页、全文搜索和文章标签；文章增多后首页会变长
- 当前未实现 Markdown 或富文本编辑，正文以纯文本分段显示
- 当前未实现头像、评论、点赞和图片上传
- 当前使用 SQLite 和 Django 开发服务器，适合课程演示，不适合直接公网部署
- 后续可增加分页、Markdown、评论、密码重置，并使用环境变量保存生产环境密钥
