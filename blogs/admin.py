from django.contrib import admin

from .models import BlogPost

admin.site.site_header = 'Blog 管理后台'
admin.site.site_title = 'Blog Admin'
admin.site.index_title = '内容与用户管理'


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'date_added')
    list_filter = ('author', 'date_added')
    search_fields = ('title', 'text', 'author__username')
    date_hierarchy = 'date_added'
    ordering = ('-date_added',)
    readonly_fields = ('date_added',)
