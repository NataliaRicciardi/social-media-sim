
from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("register", views.register, name="register"), 
    path("createPost", views.create_post, name="create_post"),
    path("posts/<str:page>", views.get_posts, name="get_posts"), 
    path("users/<str:username>", views.user_page, name="user_page"),
    path("get_info/<str:username>", views.get_user_info, name="get_user_info"),
    path("follow/<str:username>", views.follow_unfollow, name="follow_unfollow"),
    path("following", views.following, name="following"),
    path("edit_post/<int:post_id>", views.edit_post, name="edit_post"),
    path("like_unlike/<int:post_id>", views.like_unlike, name="like_unlike"),
    path("likes", views.likes, name="likes"),
    path("get_comments/<int:post_id>", views.get_post_comments, name="get_post_comments"),
    path("make_comment/<int:post_id>", views.comment_post, name="make_comment"),

    path("page_not_found", views.not_found, name="not_found")
]
